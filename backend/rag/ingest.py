"""
Jana Mitra — Ingestion Pipeline
=================================
Orchestrates: scrape government sources → chunk text → embed → store in Qdrant.
Supports single-source, batch, and PDF ingestion.

Uses Qdrant (pure Python) for vector storage.

Exports:
    chunk_text(text, chunk_size, overlap)
    ingest_source(source_key)
    ingest_pdf(pdf_path, source_key)
    ingest_all(source_keys)
"""

import hashlib
import logging
import time
from typing import Any, Dict, List, Optional

from config.settings import settings
from config.govt_sources import get_all_sources, get_source_by_key
from rag.vector_store import VectorStore
from tools.web_scraper import fetch_govt_website
from tools.pdf_fetcher import extract_pdf_text

logger = logging.getLogger(__name__)


def chunk_text(
    text: str,
    chunk_size: int | None = None,
    overlap: int | None = None,
) -> List[str]:
    """
    Split text into overlapping chunks using a sliding window.
    Tries to break at paragraph or sentence boundaries.

    Args:
        text: input text to chunk
        chunk_size: max characters per chunk (default: 500)
        overlap: overlap between consecutive chunks (default: 100)

    Returns:
        list of text chunks; empty list if input is empty
    """
    chunk_size = chunk_size or settings.CHUNK_SIZE
    overlap = overlap or settings.CHUNK_OVERLAP

    if not text or not text.strip():
        return []

    # Ensure overlap < chunk_size to make forward progress
    if overlap >= chunk_size:
        overlap = chunk_size // 4

    chunks: List[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = start + chunk_size

        # If near the end, take the rest
        if end >= text_len:
            chunk = text[start:].strip()
            if chunk:
                chunks.append(chunk)
            break

        # Try to break at a paragraph or sentence boundary
        chunk_raw = text[start:end]

        # Look for last paragraph break (\n\n) in the chunk
        last_para = chunk_raw.rfind("\n\n")
        if last_para > chunk_size // 2:
            end = start + last_para + 2

        else:
            # Look for last sentence-ending period
            last_period = chunk_raw.rfind(". ")
            if last_period > chunk_size // 2:
                end = start + last_period + 2

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        # Advance with overlap
        start = max(start + 1, end - overlap)

    logger.debug(
        "Chunked %d chars into %d chunks (size=%d, overlap=%d)",
        text_len, len(chunks), chunk_size, overlap,
    )
    return chunks


def _generate_chunk_id(source_key: str, chunk_index: int, text: str) -> str:
    """Generate a deterministic ID for a chunk (for dedup on re-ingestion)."""
    content_hash = hashlib.md5(text.encode("utf-8")).hexdigest()[:8]
    return f"{source_key}_chunk{chunk_index}_{content_hash}"


def ingest_source(
    source_key: str,
    vector_store: Optional[VectorStore] = None,
) -> Dict[str, Any]:
    """
    Scrape one government source, chunk its content, embed, and store in Qdrant.

    Args:
        source_key: registry key (e.g. "pm_awas_yojana", "gst")
        vector_store: optional pre-initialised VectorStore

    Returns:
        dict with source_key, chunks_created, chars_ingested, success, error, duration
    """
    start_time = time.time()

    source_info = get_source_by_key(source_key)
    if source_info is None:
        return {
            "source_key": source_key, "chunks_created": 0,
            "chars_ingested": 0, "success": False,
            "error": f"Unknown source key: {source_key}",
            "duration_seconds": 0,
        }

    try:
        logger.info("Ingesting source: %s (%s)", source_key, source_info["url"])

        # Step 1: Scrape the source
        scrape_result = fetch_govt_website(source_key)
        if not scrape_result["success"] or not scrape_result["combined_text"]:
            return {
                "source_key": source_key, "chunks_created": 0,
                "chars_ingested": 0, "success": False,
                "error": "Scraping returned no content",
                "duration_seconds": round(time.time() - start_time, 2),
            }

        text = scrape_result["combined_text"]

        # Step 2: Chunk the text
        chunks = chunk_text(text)
        if not chunks:
            return {
                "source_key": source_key, "chunks_created": 0,
                "chars_ingested": 0, "success": False,
                "error": "Chunking produced no chunks",
                "duration_seconds": round(time.time() - start_time, 2),
            }

        # Step 3: Prepare IDs and metadata
        ids: List[str] = []
        metadatas: List[Dict[str, Any]] = []
        for i, chunk in enumerate(chunks):
            ids.append(_generate_chunk_id(source_key, i, chunk))
            metadatas.append({
                "source_key": source_key,
                "source_url": source_info["url"],
                "category": source_info.get("category", ""),
                "description": source_info.get("description", ""),
                "chunk_index": i,
                "total_chunks": len(chunks),
            })

        # Step 4: Store in Qdrant
        vs = vector_store or VectorStore()
        added = vs.add_documents(ids=ids, texts=chunks, metadatas=metadatas)

        duration = round(time.time() - start_time, 2)
        logger.info(
            "Ingested '%s': %d chunks, %d chars in %.1fs",
            source_key, added, len(text), duration,
        )

        return {
            "source_key": source_key, "chunks_created": added,
            "chars_ingested": len(text), "success": True,
            "error": None, "duration_seconds": duration,
        }

    except Exception as exc:
        logger.error("Ingestion failed for '%s': %s", source_key, exc)
        return {
            "source_key": source_key, "chunks_created": 0,
            "chars_ingested": 0, "success": False,
            "error": str(exc),
            "duration_seconds": round(time.time() - start_time, 2),
        }


def ingest_pdf(
    pdf_path: str,
    source_key: str = "manual_pdf",
    metadata_overrides: Optional[Dict[str, Any]] = None,
    vector_store: Optional[VectorStore] = None,
) -> Dict[str, Any]:
    """
    Ingest a local PDF file into Qdrant.

    Args:
        pdf_path: path to the PDF file
        source_key: identifier for this PDF source
        metadata_overrides: extra metadata to attach to each chunk
        vector_store: optional pre-initialised VectorStore

    Returns:
        same format as ingest_source()
    """
    start_time = time.time()

    try:
        # Step 1: Extract text
        extract_result = extract_pdf_text(pdf_path)
        if not extract_result["success"] or not extract_result["text"]:
            return {
                "source_key": source_key, "chunks_created": 0,
                "chars_ingested": 0, "success": False,
                "error": f"PDF extraction failed: {extract_result.get('error', 'no text')}",
                "duration_seconds": round(time.time() - start_time, 2),
            }

        text = extract_result["text"]

        # Step 2: Chunk
        chunks = chunk_text(text)
        if not chunks:
            return {
                "source_key": source_key, "chunks_created": 0,
                "chars_ingested": 0, "success": False,
                "error": "Chunking produced no chunks from PDF",
                "duration_seconds": round(time.time() - start_time, 2),
            }

        # Step 3: Prepare IDs and metadata
        base_metadata: Dict[str, Any] = {
            "source_key": source_key,
            "source_url": f"file://{pdf_path}",
            "category": "pdf_document",
            "page_count": extract_result["page_count"],
        }
        if metadata_overrides:
            base_metadata.update(metadata_overrides)

        ids: List[str] = []
        metadatas: List[Dict[str, Any]] = []
        for i, chunk in enumerate(chunks):
            ids.append(_generate_chunk_id(source_key, i, chunk))
            chunk_meta = dict(base_metadata)
            chunk_meta["chunk_index"] = i
            chunk_meta["total_chunks"] = len(chunks)
            metadatas.append(chunk_meta)

        # Step 4: Store in Qdrant
        vs = vector_store or VectorStore()
        added = vs.add_documents(ids=ids, texts=chunks, metadatas=metadatas)

        duration = round(time.time() - start_time, 2)
        logger.info(
            "Ingested PDF '%s': %d chunks, %d chars in %.1fs",
            pdf_path, added, len(text), duration,
        )

        return {
            "source_key": source_key, "chunks_created": added,
            "chars_ingested": len(text), "success": True,
            "error": None, "duration_seconds": duration,
        }

    except Exception as exc:
        logger.error("PDF ingestion failed for '%s': %s", pdf_path, exc)
        return {
            "source_key": source_key, "chunks_created": 0,
            "chars_ingested": 0, "success": False,
            "error": str(exc),
            "duration_seconds": round(time.time() - start_time, 2),
        }


def ingest_all(
    source_keys: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    Run the full ingestion pipeline for all (or specified) government sources.

    Args:
        source_keys: specific source keys to ingest, or None for all

    Returns:
        dict with total_sources, successful, failed, total_chunks, results, duration
    """
    start_time = time.time()

    all_sources = get_all_sources()
    keys_to_ingest = (
        [k for k in source_keys if k in all_sources]
        if source_keys
        else list(all_sources.keys())
    )

    logger.info("Starting batch ingestion of %d sources", len(keys_to_ingest))

    # Single VectorStore instance reused across all sources
    vs = VectorStore()

    results: List[Dict[str, Any]] = []
    successful = 0
    failed = 0
    total_chunks = 0
    total_chars = 0

    for i, source_key in enumerate(keys_to_ingest, 1):
        logger.info("Ingesting [%d/%d]: %s", i, len(keys_to_ingest), source_key)
        result = ingest_source(source_key, vector_store=vs)
        results.append(result)

        if result["success"]:
            successful += 1
            total_chunks += result["chunks_created"]
            total_chars += result["chars_ingested"]
        else:
            failed += 1
            logger.warning("Source '%s' failed: %s", source_key, result.get("error"))

    duration = round(time.time() - start_time, 2)
    logger.info(
        "Batch complete: %d/%d succeeded, %d chunks, %d chars in %.1fs",
        successful, len(keys_to_ingest), total_chunks, total_chars, duration,
    )

    return {
        "total_sources": len(keys_to_ingest),
        "successful": successful,
        "failed": failed,
        "total_chunks": total_chunks,
        "total_chars": total_chars,
        "results": results,
        "duration_seconds": duration,
    }
