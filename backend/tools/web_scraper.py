"""
Jana Mitra — Web Scraper Tool
===============================
Fetches and extracts text content from official government websites.
Used by agents for live retrieval when local ChromaDB results are
insufficient (confidence < 0.7).

Features:
    - Rate limiting between requests
    - Custom user-agent to avoid bot blocks
    - Timeout handling
    - HTML cleaning via BeautifulSoup (strips nav, footer, scripts)
    - Returns clean text with source metadata

Exports:
    scrape_url(url)                        — fetch one URL, return cleaned text
    fetch_govt_website(source_key, query)   — look up source in registry, scrape relevant pages
"""

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from config.settings import settings
from config.govt_sources import get_source_by_key, get_sources_by_keyword

logger = logging.getLogger(__name__)

# ── Module-level rate limiter ──────────────────────────────────────────────
_last_request_time: float = 0.0


def _rate_limit() -> None:
    """Enforce minimum delay between requests to be a good citizen."""
    global _last_request_time
    elapsed = time.time() - _last_request_time
    if elapsed < settings.SCRAPER_RATE_LIMIT_DELAY:
        sleep_time = settings.SCRAPER_RATE_LIMIT_DELAY - elapsed
        time.sleep(sleep_time)
    _last_request_time = time.time()


def _clean_html(html: str) -> str:
    """
    Parse HTML and extract meaningful text content.
    Strips navigation, footers, scripts, styles, and boilerplate.

    Args:
        html: raw HTML string

    Returns:
        cleaned text content with whitespace normalised
    """
    soup = BeautifulSoup(html, "lxml")

    # Remove non-content elements
    for tag_name in ["script", "style", "nav", "footer", "header", "aside",
                     "form", "noscript", "iframe", "svg"]:
        for element in soup.find_all(tag_name):
            element.decompose()

    # Remove elements by common boilerplate class/id patterns
    boilerplate_patterns = [
        "sidebar", "menu", "breadcrumb", "pagination",
        "cookie", "popup", "modal", "advertisement", "ad-",
    ]
    for pattern in boilerplate_patterns:
        for element in soup.find_all(
            attrs={"class": lambda c: c and pattern in str(c).lower()}
        ):
            element.decompose()
        for element in soup.find_all(
            attrs={"id": lambda i: i and pattern in str(i).lower()}
        ):
            element.decompose()

    # Get text, collapse whitespace
    text = soup.get_text(separator="\n", strip=True)

    # Collapse multiple blank lines into single blank line
    lines = [line.strip() for line in text.splitlines()]
    cleaned_lines: List[str] = []
    prev_empty = False
    for line in lines:
        if not line:
            if not prev_empty:
                cleaned_lines.append("")
            prev_empty = True
        else:
            cleaned_lines.append(line)
            prev_empty = False

    return "\n".join(cleaned_lines).strip()


def scrape_url(url: str, timeout: int | None = None) -> Dict[str, Any]:
    """
    Fetch a single URL and extract its text content.

    Args:
        url: full URL to scrape
        timeout: request timeout in seconds (default: settings.SCRAPER_TIMEOUT)

    Returns:
        dict with keys:
            - url: the URL that was scraped
            - text: cleaned text content
            - title: page title (if found)
            - success: True if scrape succeeded
            - error: error message if failed (None on success)
            - char_count: length of extracted text
    """
    timeout = timeout or settings.SCRAPER_TIMEOUT

    try:
        _rate_limit()

        # Use httpx for sync HTTP requests with custom headers
        with httpx.Client(
            timeout=timeout,
            follow_redirects=True,
            verify=False,  # some govt sites have cert issues
        ) as client:
            response = client.get(
                url,
                headers={
                    "User-Agent": settings.SCRAPER_USER_AGENT,
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9,ml;q=0.8",
                },
            )
            response.raise_for_status()

        # Extract text
        text = _clean_html(response.text)

        # Extract title
        soup = BeautifulSoup(response.text, "lxml")
        title_tag = soup.find("title")
        title = title_tag.get_text(strip=True) if title_tag else ""

        logger.info("Scraped %s — %d chars extracted", url, len(text))

        return {
            "url": url,
            "text": text,
            "title": title,
            "success": True,
            "error": None,
            "char_count": len(text),
        }

    except httpx.TimeoutException:
        logger.warning("Timeout scraping %s after %ds", url, timeout)
        return {
            "url": url,
            "text": "",
            "title": "",
            "success": False,
            "error": f"Timeout after {timeout}s",
            "char_count": 0,
        }
    except httpx.HTTPStatusError as exc:
        logger.warning("HTTP %d for %s", exc.response.status_code, url)
        return {
            "url": url,
            "text": "",
            "title": "",
            "success": False,
            "error": f"HTTP {exc.response.status_code}",
            "char_count": 0,
        }
    except Exception as exc:
        logger.error("Scrape failed for %s: %s", url, exc)
        return {
            "url": url,
            "text": "",
            "title": "",
            "success": False,
            "error": str(exc),
            "char_count": 0,
        }


def fetch_govt_website(source_key: str, query: str = "") -> Dict[str, Any]:
    """
    Look up a government source by key, scrape all its registered paths,
    and return the combined text content.

    This is the primary tool called by agents when they need live data
    from a specific government website.

    Args:
        source_key: registry key (e.g. "pm_awas_yojana", "gst", "pli")
        query: optional query text for context logging

    Returns:
        dict with keys:
            - source_key: the key that was looked up
            - source_url: base URL of the source
            - pages_scraped: number of pages successfully scraped
            - total_chars: total characters extracted
            - combined_text: all scraped text concatenated
            - page_results: list of individual page scrape results
            - success: True if at least one page was scraped
    """
    source = get_source_by_key(source_key)
    if source is None:
        logger.warning("Unknown source key: '%s'", source_key)
        return {
            "source_key": source_key,
            "source_url": "",
            "pages_scraped": 0,
            "total_chars": 0,
            "combined_text": "",
            "page_results": [],
            "success": False,
        }

    base_url: str = source["url"]
    search_paths: List[str] = source.get("search_paths", ["/"])

    logger.info(
        "Fetching govt source '%s' (%s) — %d paths, query='%s'",
        source_key, base_url, len(search_paths), query[:60],
    )

    page_results: List[Dict[str, Any]] = []
    combined_texts: List[str] = []
    pages_scraped = 0

    # Scrape each registered path (capped at SCRAPER_MAX_PAGES)
    for path in search_paths[: settings.SCRAPER_MAX_PAGES]:
        full_url = urljoin(base_url, path)
        result = scrape_url(full_url)
        page_results.append(result)

        if result["success"] and result["text"]:
            combined_texts.append(
                f"--- Source: {full_url} ---\n{result['text']}"
            )
            pages_scraped += 1

    combined_text = "\n\n".join(combined_texts)

    logger.info(
        "Govt source '%s': scraped %d/%d pages, %d chars total",
        source_key, pages_scraped, len(search_paths), len(combined_text),
    )

    return {
        "source_key": source_key,
        "source_url": base_url,
        "pages_scraped": pages_scraped,
        "total_chars": len(combined_text),
        "combined_text": combined_text,
        "page_results": page_results,
        "success": pages_scraped > 0,
    }


def fetch_sources_by_keyword(keyword: str) -> List[Dict[str, Any]]:
    """
    Find and scrape all government sources matching a keyword.
    Used when the agent doesn't know the exact source_key to use.

    Args:
        keyword: search term (e.g. "pension", "export", "gst")

    Returns:
        list of fetch results, one per matching source
    """
    matching_sources = get_sources_by_keyword(keyword)

    if not matching_sources:
        logger.info("No sources found for keyword '%s'", keyword)
        return []

    logger.info(
        "Found %d sources for keyword '%s': %s",
        len(matching_sources), keyword, list(matching_sources.keys()),
    )

    results: List[Dict[str, Any]] = []
    # Cap at 3 sources to avoid excessive scraping
    for source_key in list(matching_sources.keys())[:3]:
        result = fetch_govt_website(source_key, query=keyword)
        results.append(result)

    return results
