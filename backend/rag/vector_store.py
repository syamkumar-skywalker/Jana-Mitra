"""
Jana Mitra — Qdrant Vector Store
===================================
Manages all interactions with the Qdrant local vector database.
Uses Qdrant in local on-disk mode — pure Python, NO Docker, NO C++ compiler.

All operations wrapped in try-except (coding rule #4) — if Qdrant fails,
callers should fall back to live web retrieval.

Exports:
    VectorStore — class with add_documents(), search(), delete(), get_stats()
"""

import logging
from typing import Any, Dict, List, Optional

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    VectorParams,
    PointStruct,
    Filter,
    FieldCondition,
    MatchValue,
)

from config.settings import settings
from rag.embedder import get_embedder

logger = logging.getLogger(__name__)


class VectorStore:
    """
    Persistent Qdrant vector store for Jana Mitra documents.

    Uses local on-disk storage — data survives restarts automatically.
    No server process needed. No Docker needed.

    Usage:
        vs = VectorStore()
        vs.add_documents(["id1"], ["text chunk"], [{"category": "citizen"}])
        results = vs.search("widow pension Kerala", n_results=5)
    """

    def __init__(
        self,
        collection_name: str | None = None,
        persist_path: str | None = None,
    ) -> None:
        """
        Initialise the Qdrant client and ensure the collection exists.

        Args:
            collection_name: name of the Qdrant collection
            persist_path: path to Qdrant on-disk storage folder
        """
        self._collection_name = collection_name or settings.COLLECTION_NAME
        self._persist_path = persist_path or str(settings.qdrant_path)
        self._embedder = get_embedder()
        self._next_id = 0  # auto-incrementing point ID counter

        try:
            # Create local on-disk Qdrant client — pure Python, no server
            self._client = QdrantClient(path=self._persist_path)

            # Check if collection already exists
            collections = self._client.get_collections().collections
            collection_names = [c.name for c in collections]

            if self._collection_name not in collection_names:
                # Create new collection with cosine distance
                self._client.create_collection(
                    collection_name=self._collection_name,
                    vectors_config=VectorParams(
                        size=settings.VECTOR_SIZE,
                        distance=Distance.COSINE,
                    ),
                )
                logger.info(
                    "Created Qdrant collection '%s' at '%s'",
                    self._collection_name, self._persist_path,
                )
            else:
                logger.info(
                    "Qdrant collection '%s' already exists (%d points)",
                    self._collection_name,
                    self._client.count(self._collection_name).count,
                )

            # Set next_id to current max + 1 so we don't overwrite existing points
            count = self._client.count(self._collection_name).count
            self._next_id = count

        except Exception as exc:
            logger.error("Failed to initialise Qdrant: %s", exc)
            raise RuntimeError(f"Qdrant initialisation failed: {exc}") from exc

    def _get_next_ids(self, count: int) -> List[int]:
        """Generate a batch of unique integer IDs for new points."""
        ids = list(range(self._next_id, self._next_id + count))
        self._next_id += count
        return ids

    def add_documents(
        self,
        ids: List[str],
        texts: List[str],
        metadatas: Optional[List[Dict[str, Any]]] = None,
    ) -> int:
        """
        Upsert documents into the Qdrant vector store with embeddings.

        Args:
            ids: unique string IDs for each document (stored in payload for dedup)
            texts: raw text content of each document chunk
            metadatas: optional metadata dicts (source_url, category, etc.)

        Returns:
            number of documents successfully added

        Raises:
            ValueError: if ids and texts lengths don't match
        """
        if len(ids) != len(texts):
            raise ValueError(
                f"ids ({len(ids)}) and texts ({len(texts)}) must have same length"
            )

        if not ids:
            logger.warning("add_documents called with empty lists, skipping")
            return 0

        try:
            # Generate embeddings for all texts
            embeddings = self._embedder.embed_batch(texts)

            # Fill missing metadatas with empty dicts
            if metadatas is None:
                metadatas = [{}] * len(ids)
            elif len(metadatas) != len(ids):
                raise ValueError(
                    f"metadatas ({len(metadatas)}) must match ids ({len(ids)})"
                )

            # Get integer IDs for Qdrant points
            point_ids = self._get_next_ids(len(ids))

            # Build PointStruct list in batches of 500
            batch_size = 500
            total_added = 0

            for start in range(0, len(ids), batch_size):
                end = min(start + batch_size, len(ids))
                points = []

                for i in range(start, end):
                    # Store the string ID and text in the payload alongside metadata
                    payload = {
                        "doc_id": ids[i],
                        "text": texts[i],
                    }
                    # Merge in user-provided metadata
                    payload.update(metadatas[i])

                    points.append(
                        PointStruct(
                            id=point_ids[i],
                            vector=embeddings[i],
                            payload=payload,
                        )
                    )

                self._client.upsert(
                    collection_name=self._collection_name,
                    points=points,
                )
                total_added += len(points)
                logger.debug(
                    "Upserted batch %d–%d (%d points)", start, end, total_added,
                )

            logger.info(
                "Successfully upserted %d documents into '%s'",
                total_added, self._collection_name,
            )
            return total_added

        except Exception as exc:
            logger.error("Failed to add documents to Qdrant: %s", exc)
            raise

    def search(
        self,
        query: str,
        n_results: int = 5,
        category: Optional[str] = None,
        score_threshold: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """
        Semantic similarity search in the Qdrant vector store.

        Args:
            query: search query text (any language)
            n_results: how many results to return (default: 5)
            category: optional category filter (e.g. "housing", "taxation")
            score_threshold: minimum cosine similarity score (0–1, default: 0)

        Returns:
            list of result dicts, each containing:
                - id: string document ID
                - text: document content
                - metadata: associated metadata (all payload fields except doc_id/text)
                - score: cosine similarity (0–1, higher = more similar)
        """
        try:
            # Generate query embedding
            query_embedding = self._embedder.embed_text(query)

            # Build optional category filter
            query_filter = None
            if category:
                query_filter = Filter(
                    must=[
                        FieldCondition(
                            key="category",
                            match=MatchValue(value=category),
                        )
                    ]
                )

            # Execute search
            results = self._client.search(
                collection_name=self._collection_name,
                query_vector=query_embedding,
                query_filter=query_filter,
                limit=n_results,
                score_threshold=score_threshold if score_threshold > 0 else None,
            )

            # Transform Qdrant ScoredPoint objects into plain dicts
            formatted: List[Dict[str, Any]] = []
            for hit in results:
                payload = hit.payload or {}
                # Separate doc_id and text from the rest of metadata
                doc_id = payload.get("doc_id", str(hit.id))
                text = payload.get("text", "")
                metadata = {
                    k: v for k, v in payload.items()
                    if k not in ("doc_id", "text")
                }

                formatted.append({
                    "id": doc_id,
                    "text": text,
                    "metadata": metadata,
                    "score": hit.score,
                })

            logger.info(
                "Search for '%s' returned %d results (top score: %.3f)",
                query[:60],
                len(formatted),
                formatted[0]["score"] if formatted else 0.0,
            )
            return formatted

        except Exception as exc:
            logger.error("Qdrant search failed for query '%s': %s", query[:60], exc)
            # Return empty — caller should fall back to live web (rule #4)
            return []

    def delete_by_doc_id(self, doc_id: str) -> bool:
        """
        Delete all points with a specific doc_id in their payload.

        Args:
            doc_id: the string document ID to remove

        Returns:
            True if deletion was attempted successfully
        """
        try:
            self._client.delete(
                collection_name=self._collection_name,
                points_selector=Filter(
                    must=[
                        FieldCondition(
                            key="doc_id",
                            match=MatchValue(value=doc_id),
                        )
                    ]
                ),
            )
            logger.info("Deleted points with doc_id='%s'", doc_id)
            return True
        except Exception as exc:
            logger.error("Failed to delete doc_id='%s': %s", doc_id, exc)
            return False

    def get_stats(self) -> Dict[str, Any]:
        """
        Get health / stats info about the collection.

        Returns:
            dict with count, collection_name, persist_path, status
        """
        try:
            count = self._client.count(self._collection_name).count
            return {
                "collection_name": self._collection_name,
                "document_count": count,
                "persist_path": self._persist_path,
                "status": "healthy",
            }
        except Exception as exc:
            logger.error("Failed to get collection stats: %s", exc)
            return {
                "collection_name": self._collection_name,
                "document_count": -1,
                "persist_path": self._persist_path,
                "status": f"error: {exc}",
            }

    def reset_collection(self) -> bool:
        """
        Delete and re-create the collection (destructive!).
        Use only for development / re-ingestion.
        """
        try:
            self._client.delete_collection(self._collection_name)
            self._client.create_collection(
                collection_name=self._collection_name,
                vectors_config=VectorParams(
                    size=settings.VECTOR_SIZE,
                    distance=Distance.COSINE,
                ),
            )
            self._next_id = 0
            logger.warning("Collection '%s' has been reset", self._collection_name)
            return True
        except Exception as exc:
            logger.error("Failed to reset collection: %s", exc)
            return False
