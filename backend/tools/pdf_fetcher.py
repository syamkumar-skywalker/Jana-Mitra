"""
Jana Mitra — PDF Fetcher Tool
===============================
Downloads PDF files from government websites and extracts text
using PyMuPDF (fitz). Handles corrupt PDFs, timeouts, and large files.

Uses PyMuPDF (pre-compiled wheel) instead of pdfplumber.
NO C++ compiler needed — pip install pymupdf just works.

Exports:
    download_pdf(url, save_path)
    extract_pdf_text(path)
    fetch_and_parse(url)
"""

import hashlib
import logging
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
import fitz  # PyMuPDF — imported as fitz

from config.settings import settings

logger = logging.getLogger(__name__)


def download_pdf(
    url: str,
    save_path: Optional[str] = None,
    timeout: int | None = None,
) -> Dict[str, Any]:
    """
    Download a PDF file from a URL and save it to the documents/ directory.

    Args:
        url: URL of the PDF to download
        save_path: optional full path to save; auto-generates if None
        timeout: request timeout in seconds

    Returns:
        dict with url, path, size_mb, success, error
    """
    timeout = timeout or settings.SCRAPER_TIMEOUT

    # Auto-generate save path if not provided
    if save_path is None:
        url_hash = hashlib.md5(url.encode()).hexdigest()[:12]
        url_name = url.rstrip("/").split("/")[-1]
        if not url_name.lower().endswith(".pdf"):
            url_name = f"{url_name}.pdf"
        filename = f"{url_hash}_{url_name}"
        save_dir = settings.documents_path
        save_path = str(save_dir / filename)

    try:
        logger.info("Downloading PDF from %s", url)

        with httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            verify=False,  # some govt sites have expired certs
        ) as client:
            response = client.get(
                url,
                headers={
                    "User-Agent": settings.SCRAPER_USER_AGENT,
                    "Accept": "application/pdf,*/*",
                },
            )
            response.raise_for_status()

        content = response.content
        size_mb = len(content) / (1024 * 1024)

        # Check size limit
        if size_mb > settings.PDF_MAX_SIZE_MB:
            logger.warning(
                "PDF from %s is %.1fMB (max %dMB), skipping",
                url, size_mb, settings.PDF_MAX_SIZE_MB,
            )
            return {
                "url": url, "path": "", "size_mb": size_mb,
                "success": False,
                "error": f"File too large: {size_mb:.1f}MB (max {settings.PDF_MAX_SIZE_MB}MB)",
            }

        # Save to disk
        save_file = Path(save_path)
        save_file.parent.mkdir(parents=True, exist_ok=True)
        save_file.write_bytes(content)

        logger.info("PDF saved to %s (%.1fMB)", save_path, size_mb)

        return {
            "url": url, "path": str(save_file.resolve()),
            "size_mb": round(size_mb, 2), "success": True, "error": None,
        }

    except httpx.TimeoutException:
        logger.warning("Timeout downloading PDF from %s", url)
        return {"url": url, "path": "", "size_mb": 0, "success": False,
                "error": f"Timeout after {timeout}s"}
    except httpx.HTTPStatusError as exc:
        logger.warning("HTTP %d downloading PDF from %s", exc.response.status_code, url)
        return {"url": url, "path": "", "size_mb": 0, "success": False,
                "error": f"HTTP {exc.response.status_code}"}
    except Exception as exc:
        logger.error("Failed to download PDF from %s: %s", url, exc)
        return {"url": url, "path": "", "size_mb": 0, "success": False,
                "error": str(exc)}


def extract_pdf_text(path: str) -> Dict[str, Any]:
    """
    Extract text content from a local PDF file using PyMuPDF.

    PyMuPDF (fitz) is faster and more reliable than pdfplumber
    and comes as a pre-compiled wheel — no C++ build tools needed.

    Args:
        path: path to the PDF file

    Returns:
        dict with path, text, page_count, char_count, success, error
    """
    pdf_path = Path(path)

    if not pdf_path.exists():
        logger.error("PDF file not found: %s", path)
        return {
            "path": path, "text": "", "page_count": 0,
            "char_count": 0, "success": False,
            "error": f"File not found: {path}",
        }

    try:
        logger.info("Extracting text from PDF: %s", path)

        pages_text: list[str] = []
        page_count = 0

        # Open PDF with PyMuPDF
        doc = fitz.open(str(pdf_path))
        page_count = len(doc)

        for i, page in enumerate(doc):
            try:
                text = page.get_text("text")  # extract plain text
                if text and text.strip():
                    pages_text.append(text.strip())
            except Exception as page_exc:
                logger.warning(
                    "Failed to extract page %d of %s: %s",
                    i + 1, path, page_exc,
                )
                continue

        doc.close()

        full_text = "\n\n".join(pages_text)

        logger.info(
            "Extracted %d chars from %d pages of %s",
            len(full_text), page_count, path,
        )

        return {
            "path": str(pdf_path.resolve()), "text": full_text,
            "page_count": page_count, "char_count": len(full_text),
            "success": True, "error": None,
        }

    except Exception as exc:
        logger.error("Failed to extract text from PDF %s: %s", path, exc)
        return {
            "path": path, "text": "", "page_count": 0,
            "char_count": 0, "success": False, "error": str(exc),
        }


def fetch_and_parse(url: str, save_path: Optional[str] = None) -> Dict[str, Any]:
    """
    Download a PDF from a URL and extract its text in one call.

    Args:
        url: URL of the PDF
        save_path: optional path to save the file

    Returns:
        dict with url, path, text, page_count, char_count, size_mb, success, error
    """
    # Step 1: Download
    download_result = download_pdf(url, save_path=save_path)
    if not download_result["success"]:
        return {
            "url": url, "path": "", "text": "", "page_count": 0,
            "char_count": 0, "size_mb": 0, "success": False,
            "error": f"Download failed: {download_result['error']}",
        }

    # Step 2: Extract text
    extract_result = extract_pdf_text(download_result["path"])

    return {
        "url": url,
        "path": download_result["path"],
        "text": extract_result["text"],
        "page_count": extract_result["page_count"],
        "char_count": extract_result["char_count"],
        "size_mb": download_result["size_mb"],
        "success": extract_result["success"],
        "error": extract_result["error"],
    }
