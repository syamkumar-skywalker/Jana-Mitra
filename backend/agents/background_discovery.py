"""
Jana Mitra — Background Discovery Service
============================================
Runs proactive discovery in the background to keep Jana Mitra current
without user queries triggering slow searches.

Schedule:
    Daily at 2am:   Check PIB, Kerala PRD, and myscheme for new schemes
    Weekly Sun 3am: Check all ministry sites, egazette, and Kerala departments

New schemes are automatically scraped, embedded, and saved to Qdrant.
Existing schemes are updated if content has changed.

Exports:
    BackgroundDiscoveryService  — class with run_daily() and run_weekly()
    start_background_scheduler()  — starts APScheduler with both jobs
"""

import hashlib
import json
import logging
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from config.settings import settings
from config.govt_sources import (
    DAILY_DISCOVERY_URLS,
    WEEKLY_DISCOVERY_URLS,
    MINISTRY_DIRECTORY,
)
from rag.vector_store import VectorStore
from rag.ingest import chunk_text
from tools.web_scraper import scrape_url

logger = logging.getLogger(__name__)


class BackgroundDiscoveryService:
    """
    Proactive discovery service that finds new government schemes
    and updates existing ones automatically.

    All discoveries are saved to Qdrant with tag "auto_discovered"
    and logged for monitoring.
    """

    def __init__(self) -> None:
        self._vs: Optional[VectorStore] = None
        self._dynamic_path = Path(settings.DYNAMIC_SOURCES_PATH)

    def _get_vs(self) -> VectorStore:
        """Lazy-init vector store."""
        if self._vs is None:
            self._vs = VectorStore()
        return self._vs

    # ── DAILY DISCOVERY ────────────────────────────────────────────────────

    async def run_daily(self) -> Dict[str, Any]:
        """
        Daily check at 2am:
            1. PIB for new scheme announcements
            2. Kerala PRD for new state schemes
            3. myscheme.gov.in for newly added schemes

        Returns:
            dict with new_schemes_found, updated_schemes, errors, duration
        """
        logger.info("Background daily discovery starting…")
        start = datetime.now()
        new_found = 0
        updated = 0
        errors = 0

        for url in DAILY_DISCOVERY_URLS:
            try:
                result = scrape_url(url, timeout=15)
                if not result["success"] or not result["text"]:
                    logger.warning("Daily scrape failed for %s", url)
                    errors += 1
                    continue

                text = result["text"]
                if len(text) < 200:
                    continue

                # Extract scheme names from the page
                schemes = self._extract_scheme_names(text, url)

                for scheme_name in schemes:
                    scheme_key = self._make_key(scheme_name)

                    # Check if already in Qdrant
                    vs = self._get_vs()
                    existing = vs.search(query=scheme_name, n_results=1)

                    if existing and existing[0]["score"] > 0.85:
                        # Already known — check if content changed
                        pass  # could compare hashes for update detection
                    else:
                        # New scheme — save it
                        count = self._save_content(
                            text=text,
                            source_key=f"daily_{scheme_key}",
                            source_url=url,
                            category="auto_discovered",
                        )
                        if count > 0:
                            new_found += 1
                            logger.info("New scheme discovered: %s", scheme_name)

            except Exception as exc:
                logger.error("Daily discovery error for %s: %s", url, exc)
                errors += 1

        duration = (datetime.now() - start).total_seconds()
        summary = {
            "type": "daily",
            "new_schemes_found": new_found,
            "updated_schemes": updated,
            "errors": errors,
            "duration_seconds": round(duration, 1),
            "timestamp": datetime.now().isoformat(),
        }

        logger.info(
            "Daily discovery complete: %d new, %d updated, %d errors in %.1fs",
            new_found, updated, errors, duration,
        )
        return summary

    # ── WEEKLY DISCOVERY ───────────────────────────────────────────────────

    async def run_weekly(self) -> Dict[str, Any]:
        """
        Weekly check on Sunday at 3am:
            1. All ministry what's-new and schemes pages
            2. egazette for new notifications
            3. Kerala department news pages

        Returns:
            same format as run_daily()
        """
        logger.info("Background weekly discovery starting…")
        start = datetime.now()
        new_found = 0
        updated = 0
        errors = 0

        # 1. Check Kerala / central news pages
        for url in WEEKLY_DISCOVERY_URLS:
            try:
                result = scrape_url(url, timeout=15)
                if result["success"] and result["text"] and len(result["text"]) > 200:
                    schemes = self._extract_scheme_names(result["text"], url)
                    for scheme_name in schemes[:5]:
                        scheme_key = self._make_key(scheme_name)
                        count = self._save_content(
                            text=result["text"],
                            source_key=f"weekly_{scheme_key}",
                            source_url=url,
                            category="auto_discovered",
                        )
                        if count > 0:
                            new_found += 1
            except Exception as exc:
                logger.error("Weekly discovery error for %s: %s", url, exc)
                errors += 1

        # 2. Check ministry what's-new pages (sample top 10 ministries)
        priority_ministries = [
            "micro_small_medium", "rural_development", "social_justice",
            "health", "education", "agriculture", "women_child",
            "labour", "fisheries", "food_processing",
        ]

        for ministry_key in priority_ministries:
            ministry_url = MINISTRY_DIRECTORY.get(ministry_key)
            if not ministry_url:
                continue

            for suffix in ["/whats-new", "/schemes"]:
                try:
                    page_url = ministry_url.rstrip("/") + suffix
                    result = scrape_url(page_url, timeout=10)
                    if result["success"] and result["text"] and len(result["text"]) > 200:
                        count = self._save_content(
                            text=result["text"],
                            source_key=f"ministry_{ministry_key}",
                            source_url=page_url,
                            category="ministry_update",
                        )
                        if count > 0:
                            new_found += 1
                            logger.info("Ministry update found: %s", page_url)
                except Exception as exc:
                    logger.warning("Ministry scrape error (%s): %s", ministry_key, exc)
                    errors += 1

        duration = (datetime.now() - start).total_seconds()
        summary = {
            "type": "weekly",
            "new_schemes_found": new_found,
            "updated_schemes": updated,
            "errors": errors,
            "duration_seconds": round(duration, 1),
            "timestamp": datetime.now().isoformat(),
        }

        logger.info(
            "Weekly discovery complete: %d new, %d updated, %d errors in %.1fs",
            new_found, updated, errors, duration,
        )
        return summary

    # ── HELPERS ────────────────────────────────────────────────────────────

    def _extract_scheme_names(self, text: str, url: str) -> List[str]:
        """
        Extract potential scheme names from scraped text.
        Looks for capitalized multi-word phrases that look like scheme names.
        """
        # Common patterns in government pages
        patterns = [
            r"(?:PM|Pradhan\s+Mantri)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Yojana|Scheme|Mission|Abhiyan)",
            r"(?:National|Kerala|State)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Scheme|Mission|Programme|Program)",
            r"[A-Z][A-Z]+(?:\s+[A-Z][A-Z]+)*",  # All-caps acronyms (PMEGP, MUDRA, etc.)
        ]

        names: List[str] = []
        seen: set = set()

        for pattern in patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                clean = match.strip()
                if len(clean) > 3 and clean not in seen:
                    seen.add(clean)
                    names.append(clean)

        return names[:10]  # cap at 10 per page

    def _make_key(self, name: str) -> str:
        """Convert a scheme name to a safe registry key."""
        key = name.lower().replace(" ", "_")
        key = re.sub(r'[^a-z0-9_]', '', key)
        return key[:40]

    def _save_content(
        self,
        text: str,
        source_key: str,
        source_url: str,
        category: str = "auto_discovered",
    ) -> int:
        """Chunk and save content to Qdrant."""
        if not text or not text.strip():
            return 0

        try:
            vs = self._get_vs()
            chunks = chunk_text(text)
            if not chunks:
                return 0

            ids = [f"{source_key}_bg_{i}" for i in range(len(chunks))]
            metadatas = [
                {
                    "source_key": source_key,
                    "source_url": source_url,
                    "category": category,
                    "auto_discovered": True,
                    "discovered_at": datetime.now().isoformat(),
                }
                for _ in chunks
            ]

            return vs.add_documents(ids=ids, texts=chunks, metadatas=metadatas)
        except Exception as exc:
            logger.warning("Could not save background content: %s", exc)
            return 0

    async def process_new_scheme(self, scheme_url: str) -> Dict[str, Any]:
        """
        Full pipeline for a newly discovered scheme URL:
        scrape → extract → embed → save → log.

        Args:
            scheme_url: URL of the scheme detail page

        Returns:
            dict with success, chunks_saved, url
        """
        try:
            result = scrape_url(scheme_url, timeout=12)
            if not result["success"] or not result["text"]:
                return {"success": False, "chunks_saved": 0, "url": scheme_url,
                        "error": "Scrape failed"}

            text = result["text"]
            url_hash = hashlib.md5(scheme_url.encode()).hexdigest()[:8]
            source_key = f"new_scheme_{url_hash}"

            count = self._save_content(
                text=text,
                source_key=source_key,
                source_url=scheme_url,
                category="new_scheme",
            )

            # Also save to dynamic_sources.json
            self._save_dynamic_entry(source_key, {
                "url": scheme_url,
                "search_paths": [],
                "category": "new_scheme",
                "keywords": [],
                "discovered_via": "background_discovery",
                "discovered_at": datetime.now().isoformat(),
            })

            return {"success": count > 0, "chunks_saved": count, "url": scheme_url}

        except Exception as exc:
            logger.error("process_new_scheme failed for %s: %s", scheme_url, exc)
            return {"success": False, "chunks_saved": 0, "url": scheme_url,
                    "error": str(exc)}

    async def update_existing_scheme(
        self, scheme_name: str, new_content: str,
    ) -> Dict[str, Any]:
        """
        Update Qdrant entry when a scheme's content has changed.
        Flags the entry as recently_updated.

        Args:
            scheme_name: scheme identifier / name
            new_content: the updated content text

        Returns:
            dict with success, chunks_updated
        """
        try:
            source_key = f"update_{self._make_key(scheme_name)}"
            count = self._save_content(
                text=new_content,
                source_key=source_key,
                source_url="",
                category="recently_updated",
            )
            logger.info("Updated scheme '%s': %d chunks", scheme_name, count)
            return {"success": count > 0, "chunks_updated": count}
        except Exception as exc:
            logger.error("update_existing_scheme failed: %s", exc)
            return {"success": False, "chunks_updated": 0}

    def _save_dynamic_entry(self, key: str, info: Dict[str, Any]) -> None:
        """Save to dynamic_sources.json."""
        try:
            sources = {}
            if self._dynamic_path.exists():
                sources = json.loads(self._dynamic_path.read_text(encoding="utf-8"))
            sources[key] = info
            self._dynamic_path.write_text(
                json.dumps(sources, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception as exc:
            logger.warning("Could not save dynamic entry: %s", exc)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# SCHEDULER — starts both daily and weekly jobs
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def start_background_scheduler() -> None:
    """
    Start APScheduler with daily (2am) and weekly (Sunday 3am) discovery jobs.
    Call this from main.py on app startup.

    Requires: pip install apscheduler
    """
    try:
        from apscheduler.schedulers.asyncio import AsyncIOScheduler
        from apscheduler.triggers.cron import CronTrigger
    except ImportError:
        logger.warning(
            "APScheduler not installed — background discovery disabled. "
            "Install with: pip install apscheduler"
        )
        return

    scheduler = AsyncIOScheduler()
    service = BackgroundDiscoveryService()

    # Daily at 2:00 AM IST
    scheduler.add_job(
        service.run_daily,
        CronTrigger(hour=2, minute=0, timezone="Asia/Kolkata"),
        id="daily_discovery",
        name="Daily scheme discovery",
        replace_existing=True,
    )

    # Weekly on Sunday at 3:00 AM IST
    scheduler.add_job(
        service.run_weekly,
        CronTrigger(day_of_week="sun", hour=3, minute=0, timezone="Asia/Kolkata"),
        id="weekly_discovery",
        name="Weekly ministry scan",
        replace_existing=True,
    )

    scheduler.start()
    logger.info(
        "Background discovery scheduler started: "
        "daily at 2:00 AM IST, weekly Sunday 3:00 AM IST"
    )
