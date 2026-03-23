"""
Jana Mitra — Four-Tier Smart Retrieval System
=================================================
The primary retrieval interface used by ALL agents. Implements
a four-tier fallback strategy so we NEVER say "I don't know"
before exhausting every option.

TIER 1 — QDRANT LOCAL SEARCH
    Search Qdrant with cosine similarity. Expand Malayalam query
    to English using Gemini before searching. Confidence ≥ 0.75 → done.

TIER 2 — REGISTRY SOURCE SCRAPING
    Match keywords against govt_sources registry (100+ sources).
    If found, scrape the URL live, save to Qdrant, return answer.

TIER 3 — SMART WEB INTELLIGENCE
    3A: Ask Gemini to identify the scheme name and likely URL
    3B: Try myscheme.gov.in (GOI portal with 3000+ schemes)
    3C: Try Kerala-specific fallback URLs
    3D: DuckDuckGo .gov.in search (no API key needed)

TIER 4 — AUTONOMOUS DISCOVERY AGENT
    6-iteration ReAct loop: identify → search PIB/ministry →
    verify across sources → check recent changes →
    find application process → compose Malayalam answer.
    Slow (10-30s) but finds things no registry could.

Every new source discovered by any tier is saved to Qdrant
and dynamic_sources.json so the system gets smarter.

Exports:
    smart_retrieve(query, category)  — the ONE function agents call
"""

import asyncio
import hashlib
import json
import logging
import re
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import google.generativeai as genai
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import settings
from config.govt_sources import get_sources_by_keyword, get_source_by_key
from rag.vector_store import VectorStore
from rag.ingest import chunk_text
from tools.web_scraper import scrape_url, fetch_govt_website

logger = logging.getLogger(__name__)

# ── Module-level singletons ────────────────────────────────────────────────
_vector_store: Optional[VectorStore] = None
_dynamic_sources_path = Path(settings.DYNAMIC_SOURCES_PATH)


def _get_vector_store() -> VectorStore:
    """Get or create the module-level VectorStore singleton."""
    global _vector_store
    if _vector_store is None:
        try:
            _vector_store = VectorStore()
        except Exception as exc:
            logger.error("Could not initialise VectorStore: %s", exc)
            raise
    return _vector_store


# ── Dynamic Sources Registry ──────────────────────────────────────────────


def _load_dynamic_sources() -> Dict[str, Dict[str, Any]]:
    """Load the dynamic sources JSON file (auto-grows with Tier 3 discoveries)."""
    if _dynamic_sources_path.exists():
        try:
            return json.loads(_dynamic_sources_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Could not load dynamic_sources.json: %s", exc)
    return {}


def _save_dynamic_source(key: str, source_info: Dict[str, Any]) -> None:
    """Save a newly discovered source to dynamic_sources.json."""
    try:
        sources = _load_dynamic_sources()
        sources[key] = source_info
        _dynamic_sources_path.write_text(
            json.dumps(sources, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        logger.info("Saved dynamic source: %s → %s", key, source_info.get("url", ""))
    except Exception as exc:
        logger.warning("Could not save dynamic source '%s': %s", key, exc)


# ── Gemini Helper ──────────────────────────────────────────────────────────


def _call_gemini(prompt: str) -> str:
    """
    Call Gemini with retry logic and Groq fallback (coding rule #5).
    Returns the text response.
    """
    # Try Gemini first
    if settings.GEMINI_API_KEY:
        try:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt)
            return response.text
        except Exception as exc:
            logger.warning("Gemini call failed: %s — trying Groq", exc)

    # Fallback to Groq
    if settings.GROQ_API_KEY:
        try:
            from groq import Groq
            client = Groq(api_key=settings.GROQ_API_KEY)
            response = client.chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                max_tokens=settings.GROQ_MAX_TOKENS,
                temperature=settings.GROQ_TEMPERATURE,
            )
            return response.choices[0].message.content
        except Exception as exc:
            logger.error("Groq fallback also failed: %s", exc)

    return ""


def _expand_query_to_english(malayalam_query: str) -> List[str]:
    """
    Use Gemini to expand a Malayalam query into English search terms.
    This bridges the language gap for Qdrant embedding search.

    Example: "വൃദ്ധ പെൻഷൻ" → ["old age pension", "NSAP", "IGNOAPS",
                                   "senior citizen scheme", "Kerala State Pension"]
    """
    prompt = f"""You are a search query expander for Indian government schemes.
Given this query (possibly in Malayalam), generate 5 English search terms
that would find relevant government schemes or policies.

Query: {malayalam_query}

Return ONLY a JSON array of 5 strings, nothing else.
Example: ["old age pension", "NSAP pension scheme", "IGNOAPS", "senior citizen benefit", "Kerala pension"]"""

    try:
        result = _call_gemini(prompt)
        # Parse the JSON array from the response
        # Handle cases where Gemini wraps in markdown code blocks
        result = result.strip()
        if result.startswith("```"):
            result = result.split("\n", 1)[-1]  # remove first line
            result = result.rsplit("```", 1)[0]  # remove last ```
        result = result.strip()

        terms = json.loads(result)
        if isinstance(terms, list):
            logger.info("Expanded query to: %s", terms)
            return terms
    except Exception as exc:
        logger.warning("Query expansion failed: %s", exc)

    # Fallback: return the original query as-is
    return [malayalam_query]


# ── Store scraped content in Qdrant ────────────────────────────────────────


def _store_scraped_text(
    text: str,
    source_key: str,
    source_url: str,
    category: str = "web_scrape",
) -> int:
    """Chunk and store scraped text in Qdrant for future queries."""
    if not text or not text.strip():
        return 0

    try:
        vs = _get_vector_store()
        chunks = chunk_text(text)
        if not chunks:
            return 0

        ids = [f"{source_key}_live_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "source_key": source_key,
                "source_url": source_url,
                "category": category,
                "description": f"Live scraped from {source_url}",
            }
            for _ in chunks
        ]

        added = vs.add_documents(ids=ids, texts=chunks, metadatas=metadatas)
        logger.info("Stored %d live-scraped chunks from %s", added, source_url)
        return added
    except Exception as exc:
        logger.warning("Could not store scraped text: %s", exc)
        return 0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TIER 1 — QDRANT LOCAL SEARCH
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _tier1_local_search(
    query: str,
    expanded_terms: List[str],
    category: Optional[str] = None,
    n_results: int = 5,
) -> Dict[str, Any]:
    """
    Search Qdrant locally with original + expanded query terms.
    Returns best results across all searches.
    """
    try:
        vs = _get_vector_store()
        all_results: List[Dict[str, Any]] = []
        seen_ids: set = set()

        # Search with each expanded term
        all_queries = [query] + expanded_terms
        for search_query in all_queries:
            results = vs.search(
                query=search_query,
                n_results=n_results,
                category=category,
            )
            for r in results:
                if r["id"] not in seen_ids:
                    seen_ids.add(r["id"])
                    all_results.append(r)

        # Sort by score descending, take top n_results
        all_results.sort(key=lambda x: x["score"], reverse=True)
        top_results = all_results[:n_results]

        top_score = top_results[0]["score"] if top_results else 0.0
        sufficient = top_score >= settings.RETRIEVAL_CONFIDENCE_THRESHOLD

        return {
            "results": top_results,
            "top_score": top_score,
            "sufficient": sufficient,
            "tier": "local",
        }

    except Exception as exc:
        logger.error("Tier 1 local search failed: %s", exc)
        return {"results": [], "top_score": 0.0, "sufficient": False, "tier": "local"}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TIER 2 — REGISTRY SOURCE SCRAPING
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _tier2_registry_scrape(
    query: str,
    expanded_terms: List[str],
    category: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Find matching sources in the govt registry and scrape them live.
    Saves the scraped content to Qdrant for future queries.
    """
    scraped_texts: List[str] = []
    sources_used: List[Dict[str, str]] = []

    # Check both static registry and dynamic sources
    all_keywords = [query] + expanded_terms
    scraped_keys: set = set()

    for keyword in all_keywords[:5]:  # cap keyword searches
        matching = get_sources_by_keyword(keyword)

        # Also check dynamic sources
        dynamic = _load_dynamic_sources()
        for dkey, dinfo in dynamic.items():
            dkeywords = dinfo.get("keywords", [])
            if any(keyword.lower() in kw.lower() for kw in dkeywords):
                matching[dkey] = dinfo

        for source_key in list(matching.keys())[:2]:  # max 2 per keyword
            if source_key in scraped_keys:
                continue
            scraped_keys.add(source_key)

            source_info = matching[source_key]
            result = fetch_govt_website(source_key, query)

            if result["success"] and result["combined_text"]:
                scraped_texts.append(result["combined_text"])
                sources_used.append({
                    "document": source_key,
                    "url": source_info.get("url", ""),
                    "section": "Live registry scrape",
                })

                # Store in Qdrant for future use
                _store_scraped_text(
                    result["combined_text"],
                    source_key=source_key,
                    source_url=source_info.get("url", ""),
                    category=source_info.get("category", "scraped"),
                )

    combined_text = "\n\n---\n\n".join(scraped_texts)

    return {
        "text": combined_text,
        "sources": sources_used,
        "success": bool(scraped_texts),
        "tier": "registry",
    }


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# TIER 3 — SMART WEB INTELLIGENCE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _tier3a_identify_scheme(query: str) -> Dict[str, str]:
    """
    Step 3A: Use Gemini to identify the scheme name and likely URL.
    """
    prompt = f"""You are an expert on Indian government schemes.
Given this query, identify the most relevant government scheme.

Query: {query}

Return ONLY a JSON object with these fields:
{{
  "official_name": "scheme name in English",
  "ministry": "which ministry or department runs it",
  "likely_url": "most likely .gov.in URL",
  "scheme_type": "central or state",
  "state": "which state if state scheme, otherwise India"
}}"""

    try:
        result = _call_gemini(prompt)
        result = result.strip()
        if result.startswith("```"):
            result = result.split("\n", 1)[-1]
            result = result.rsplit("```", 1)[0]
        result = result.strip()

        info = json.loads(result)
        if isinstance(info, dict):
            logger.info("Tier 3A identified: %s", info.get("official_name", ""))
            return info
    except Exception as exc:
        logger.warning("Tier 3A scheme identification failed: %s", exc)

    return {}


def _tier3b_myscheme_search(scheme_name: str) -> Dict[str, Any]:
    """
    Step 3B: Search myscheme.gov.in — GOI's official portal with 3000+ schemes.
    Handles ~80% of unknown scheme queries.
    """
    search_url = f"https://www.myscheme.gov.in/search/{scheme_name.replace(' ', '-')}"

    result = scrape_url(search_url)
    if result["success"] and result["text"] and len(result["text"]) > 200:
        logger.info("Tier 3B found content on myscheme.gov.in (%d chars)", len(result["text"]))

        # Store for future use
        source_key = f"myscheme_{scheme_name.lower().replace(' ', '_')[:30]}"
        _store_scraped_text(
            result["text"], source_key=source_key,
            source_url=search_url, category="myscheme",
        )
        _save_dynamic_source(source_key, {
            "url": search_url,
            "search_paths": [],
            "category": "myscheme",
            "keywords": scheme_name.lower().split(),
            "discovered_via": "tier3b",
        })

        return {
            "text": result["text"], "url": search_url,
            "success": True, "source": "myscheme.gov.in",
        }

    return {"text": "", "url": "", "success": False, "source": "myscheme.gov.in"}


def _tier3c_kerala_fallbacks(query: str) -> Dict[str, Any]:
    """
    Step 3C: Try Kerala-specific government websites in order.
    """
    kerala_urls = [
        ("kerala_gov_schemes", "https://kerala.gov.in/schemes-programs"),
        ("sjd_kerala", "https://sjd.kerala.gov.in/schemes.php"),
        ("lsg_kerala_schemes", "https://lsgkerala.gov.in/en/schemes"),
        ("industry_kerala", "https://industry.kerala.gov.in/schemes.php"),
    ]

    for source_key, url in kerala_urls:
        result = scrape_url(url)
        if result["success"] and result["text"] and len(result["text"]) > 200:
            logger.info("Tier 3C found content on %s (%d chars)", url, len(result["text"]))

            _store_scraped_text(
                result["text"], source_key=source_key,
                source_url=url, category="kerala_state",
            )

            return {
                "text": result["text"], "url": url,
                "success": True, "source": url,
            }

    return {"text": "", "url": "", "success": False, "source": "kerala_fallback"}


def _tier3d_duckduckgo_search(scheme_name: str) -> Dict[str, Any]:
    """
    Step 3D: DuckDuckGo .gov.in search — no API key needed.
    Scrape DuckDuckGo HTML, filter to .gov.in results, scrape top 3.
    """
    search_query = f"{scheme_name} site:gov.in eligibility benefits"
    ddg_url = f"https://html.duckduckgo.com/html/?q={search_query.replace(' ', '+')}"

    try:
        result = scrape_url(ddg_url, timeout=10)
        if not result["success"]:
            return {"text": "", "url": "", "success": False, "source": "duckduckgo"}

        # Parse DuckDuckGo HTML for .gov.in links
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(result["text"], "lxml")

        # DDG HTML version has links in result__url class or plain text
        # Extract any .gov.in URLs from the text
        import re
        gov_urls = re.findall(
            r'https?://[a-zA-Z0-9.-]+\.gov\.in[^\s"\'<>]*',
            result["text"] if result.get("text") else "",
        )

        # Deduplicate and limit
        seen = set()
        unique_urls: List[str] = []
        for u in gov_urls:
            # Clean up the URL
            u = u.rstrip(".,;:)")
            if u not in seen and "duckduckgo" not in u:
                seen.add(u)
                unique_urls.append(u)
                if len(unique_urls) >= 3:
                    break

        # Scrape top gov.in results
        for gov_url in unique_urls:
            page_result = scrape_url(gov_url)
            if page_result["success"] and page_result["text"] and len(page_result["text"]) > 200:
                logger.info("Tier 3D found content on %s (%d chars)", gov_url, len(page_result["text"]))

                source_key = f"ddg_{hashlib.md5(gov_url.encode()).hexdigest()[:8]}"
                _store_scraped_text(
                    page_result["text"], source_key=source_key,
                    source_url=gov_url, category="web_discovery",
                )
                _save_dynamic_source(source_key, {
                    "url": gov_url,
                    "search_paths": [],
                    "category": "web_discovery",
                    "keywords": scheme_name.lower().split(),
                    "discovered_via": "tier3d_duckduckgo",
                })

                return {
                    "text": page_result["text"], "url": gov_url,
                    "success": True, "source": gov_url,
                }

    except Exception as exc:
        logger.warning("Tier 3D DuckDuckGo search failed: %s", exc)

    return {"text": "", "url": "", "success": False, "source": "duckduckgo"}



# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# MAIN ENTRY POINT — THE ONE FUNCTION AGENTS CALL
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def smart_retrieve(
    query: str,
    category: Optional[str] = None,
    n_results: int = 5,
) -> Dict[str, Any]:
    """
    THE primary retrieval function for all agents.
    Runs three tiers of fallback before ever saying "I don't know".

    Args:
        query: user's query (Malayalam or English)
        category: optional filter ("citizen", "sme", "legal", etc.)
        n_results: max results from local search

    Returns:
        dict with:
            - text: combined retrieved text for LLM context
            - sources: list of source citations [{document, url, section}]
            - tier_used: which tier provided the answer ("local", "registry", "web")
            - confidence: top similarity score (Tier 1 only)
            - success: whether any useful content was found
    """
    start_time = time.time()
    logger.info("Smart retrieve: query='%s', category=%s", query[:80], category)

    # ── Step 0: Expand Malayalam query to English search terms ──────────────
    expanded_terms = _expand_query_to_english(query)

    # ── TIER 1: Qdrant Local Search ────────────────────────────────────────
    tier1 = _tier1_local_search(query, expanded_terms, category, n_results)

    if tier1["sufficient"]:
        logger.info(
            "Tier 1 sufficient (score=%.3f) in %.1fs",
            tier1["top_score"], time.time() - start_time,
        )

        # Build sources list from results
        sources = []
        combined_parts = []
        for r in tier1["results"]:
            combined_parts.append(r["text"])
            meta = r.get("metadata", {})
            sources.append({
                "document": meta.get("source_key", "local"),
                "url": meta.get("source_url", ""),
                "section": meta.get("description", ""),
            })

        return {
            "text": "\n\n---\n\n".join(combined_parts),
            "sources": sources,
            "tier_used": "local",
            "confidence": tier1["top_score"],
            "success": True,
        }

    logger.info(
        "Tier 1 insufficient (score=%.3f < %.3f) — trying Tier 2",
        tier1["top_score"], settings.RETRIEVAL_CONFIDENCE_THRESHOLD,
    )

    # ── TIER 2: Registry Source Scraping ───────────────────────────────────
    tier2 = _tier2_registry_scrape(query, expanded_terms, category)

    if tier2["success"]:
        logger.info("Tier 2 found content in %.1fs", time.time() - start_time)

        # Combine Tier 1 partial results with Tier 2 scraped text
        combined_parts = [r["text"] for r in tier1["results"]] if tier1["results"] else []
        combined_parts.append(tier2["text"])

        sources = tier2["sources"]
        # Add Tier 1 sources too
        for r in tier1["results"]:
            meta = r.get("metadata", {})
            sources.append({
                "document": meta.get("source_key", "local"),
                "url": meta.get("source_url", ""),
                "section": meta.get("description", ""),
            })

        return {
            "text": "\n\n---\n\n".join(combined_parts),
            "sources": sources,
            "tier_used": "registry",
            "confidence": tier1["top_score"],
            "success": True,
        }

    logger.info("Tier 2 found nothing — trying Tier 3 (smart web)")

    # ── TIER 3: Smart Web Intelligence ─────────────────────────────────────

    # 3A: Identify the scheme via Gemini
    scheme_info = _tier3a_identify_scheme(query)
    scheme_name = scheme_info.get("official_name", query)

    # 3B: Try myscheme.gov.in first
    tier3b = _tier3b_myscheme_search(scheme_name)
    if tier3b["success"]:
        logger.info("Tier 3B (myscheme.gov.in) found content in %.1fs", time.time() - start_time)
        return {
            "text": tier3b["text"],
            "sources": [{"document": "myscheme.gov.in", "url": tier3b["url"], "section": ""}],
            "tier_used": "web",
            "confidence": 0.5,
            "success": True,
        }

    # 3C: Kerala-specific fallbacks
    tier3c = _tier3c_kerala_fallbacks(query)
    if tier3c["success"]:
        logger.info("Tier 3C (Kerala fallback) found content in %.1fs", time.time() - start_time)
        return {
            "text": tier3c["text"],
            "sources": [{"document": tier3c["source"], "url": tier3c["url"], "section": ""}],
            "tier_used": "web",
            "confidence": 0.4,
            "success": True,
        }

    # 3D: DuckDuckGo .gov.in search
    tier3d = _tier3d_duckduckgo_search(scheme_name)
    if tier3d["success"]:
        logger.info("Tier 3D (DuckDuckGo) found content in %.1fs", time.time() - start_time)
        return {
            "text": tier3d["text"],
            "sources": [{"document": "web_search", "url": tier3d["url"], "section": ""}],
            "tier_used": "web",
            "confidence": 0.3,
            "success": True,
        }

    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    # TIER 4: AUTONOMOUS DISCOVERY AGENT (10-30 seconds, deep research)
    # ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

    logger.info("Tiers 1-3 exhausted — activating Autonomous Discovery Agent")

    try:
        from agents.discovery_agent import AutonomousDiscoveryAgent

        agent = AutonomousDiscoveryAgent()

        # Run the async discover method from sync context
        loop = asyncio.new_event_loop()
        try:
            discovery_result = loop.run_until_complete(agent.discover(query))
        finally:
            loop.close()

        if discovery_result.success and discovery_result.confidence >= 0.60:
            logger.info(
                "Tier 4 (Discovery Agent) found answer in %.1fs (conf=%.2f, %d iterations)",
                time.time() - start_time,
                discovery_result.confidence,
                discovery_result.iterations_used,
            )
            return {
                "text": discovery_result.text,
                "sources": discovery_result.sources,
                "tier_used": "discovery",
                "confidence": discovery_result.confidence,
                "success": True,
                "status_messages": discovery_result.status_messages,
            }
        else:
            logger.info(
                "Tier 4 completed but low confidence (%.2f)",
                discovery_result.confidence,
            )
            # If discovery found SOMETHING, return it with low confidence
            if discovery_result.text and discovery_result.confidence > 0.3:
                return {
                    "text": discovery_result.text,
                    "sources": discovery_result.sources,
                    "tier_used": "discovery",
                    "confidence": discovery_result.confidence,
                    "success": True,
                    "status_messages": discovery_result.status_messages,
                }

    except Exception as exc:
        logger.error("Tier 4 Discovery Agent failed: %s", exc)

    # ── ALL 4 TIERS EXHAUSTED — honest failure ─────────────────────────────
    logger.warning(
        "All 4 tiers exhausted for query '%s' in %.1fs",
        query[:60], time.time() - start_time,
    )

    failure_text = (
        "ഈ പദ്ധതിയെ കുറിച്ച് എനിക്ക് ഇപ്പോൾ കൃത്യമായ വിവരം ലഭ്യമല്ല.\n"
        "ദയവായി ഇവിടെ ബന്ധപ്പെടുക:\n"
        "- myscheme.gov.in\n"
        "- kerala.gov.in/schemes-programs\n"
        "- ടോൾ ഫ്രീ: 1800-425-1550\n"
        "- കേരള CM ഹെൽപ്‌ലൈൻ: 0471-2333188"
    )

    return {
        "text": failure_text,
        "sources": [],
        "tier_used": "none",
        "confidence": 0.0,
        "success": False,
    }
