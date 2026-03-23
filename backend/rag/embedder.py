"""
Jana Mitra — Embedding Generator
==================================
Wraps sentence-transformers to produce dense vector embeddings
for text chunks. Uses a singleton pattern so the model is loaded
once and reused across the application.

Model: all-MiniLM-L6-v2 (384-dimensional, fast, CPU-only, ~90MB)

Exports:
    Embedder       — class with embed_text() and embed_batch()
    get_embedder() — returns the cached singleton instance
"""

import logging
from typing import List
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from config.settings import settings

logger = logging.getLogger(__name__)


class Embedder:
    """
    Generates dense vector embeddings using a SentenceTransformer model.

    The model is loaded lazily on first call and cached in memory.
    Default model: all-MiniLM-L6-v2 (384-dimensional, fast, multilingual).
    """

    def __init__(self, model_name: str | None = None) -> None:
        """
        Args:
            model_name: HuggingFace model ID. Falls back to settings.EMBED_MODEL.
        """
        self._model_name = model_name or settings.EMBED_MODEL
        self._model: SentenceTransformer | None = None
        logger.info("Embedder initialised with model: %s", self._model_name)

    def _load_model(self) -> SentenceTransformer:
        """
        Lazily load the SentenceTransformer model.
        Downloads from HuggingFace Hub on first run (~90MB).
        """
        if self._model is None:
            logger.info(
                "Loading embedding model '%s' (first load may download ~90MB)…",
                self._model_name,
            )
            try:
                self._model = SentenceTransformer(self._model_name)
                logger.info(
                    "Embedding model loaded. Dimension: %d",
                    self._model.get_sentence_embedding_dimension(),
                )
            except Exception as exc:
                logger.error(
                    "Failed to load embedding model '%s': %s",
                    self._model_name, exc,
                )
                raise RuntimeError(f"Could not load embedding model: {exc}") from exc
        return self._model

    def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text string.

        Args:
            text: input text (any language — model handles multilingual)

        Returns:
            list of 384 floats

        Raises:
            RuntimeError: if model fails to load
            ValueError: if text is empty
        """
        if not text or not text.strip():
            raise ValueError("Cannot embed empty text")

        model = self._load_model()
        # encode() returns numpy array; convert to plain list for Qdrant
        embedding = model.encode(text, convert_to_numpy=True)
        return embedding.tolist()

    def embed_batch(self, texts: List[str], batch_size: int = 64) -> List[List[float]]:
        """
        Generate embeddings for a batch of texts efficiently.

        Args:
            texts: list of input strings
            batch_size: number of texts to process per internal batch

        Returns:
            list of embedding vectors, one per input text

        Raises:
            RuntimeError: if model fails to load
            ValueError: if texts list is empty
        """
        if not texts:
            raise ValueError("Cannot embed empty text list")

        # Filter out empty strings but remember their positions
        valid_indices: List[int] = []
        valid_texts: List[str] = []
        for i, t in enumerate(texts):
            if t and t.strip():
                valid_indices.append(i)
                valid_texts.append(t)

        if not valid_texts:
            raise ValueError("All texts in batch are empty")

        model = self._load_model()
        logger.info(
            "Embedding batch of %d texts (batch_size=%d)…",
            len(valid_texts), batch_size,
        )

        embeddings_np = model.encode(
            valid_texts,
            batch_size=batch_size,
            convert_to_numpy=True,
            show_progress_bar=len(valid_texts) > 100,
        )

        # Build result list, placing zero vectors for empty inputs
        dim = embeddings_np.shape[1]
        result: List[List[float]] = [[0.0] * dim] * len(texts)
        for idx, emb in zip(valid_indices, embeddings_np):
            result[idx] = emb.tolist()

        logger.info("Batch embedding complete: %d embeddings generated", len(valid_texts))
        return result

    @property
    def dimension(self) -> int:
        """Returns the embedding dimension (loads model if needed)."""
        model = self._load_model()
        return model.get_sentence_embedding_dimension()


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    """
    Returns a cached singleton Embedder instance.
    The underlying model is loaded lazily on first embed call.
    """
    return Embedder()
