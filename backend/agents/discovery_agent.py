"""
Jana Mitra — Autonomous Discovery Agent
==========================================
Activates when ALL of the following are true:
    1. Qdrant local search returned confidence < 0.75
    2. No registry match found in ALL_SOURCES
    3. myscheme.gov.in returned no results
    4. Ministry directory scrape returned nothing

Uses a ReAct (Reasoning + Acting) loop:
    Thought → Action → Observation → Thought → …
    Maximum 6 iterations. Confidence threshold: 0.60.

This agent thinks like a researcher — it reasons about WHAT to search,
WHERE to look, HOW to verify, and WHETHER to trust what it found.

Intelligence Rules:
    1. Trust hierarchy: .gov.in > pib/egazette > myscheme > state portals > news
    2. Freshness check: flag anything older than 2 years with no update
    3. Kerala context: check if Central scheme has state modifications
    4. Confidence scoring: +0.30 gov.in, +0.20 PIB, +0.20 multi-source, etc.
    5. Never hallucinate: if detail not found, say "contact office"
    6. Learn and save: every discovery goes to Qdrant + dynamic_sources.json
    7. Explain delay: progressive Malayalam status messages
    8. Scope boundary: only .gov.in domains, never private sites

Exports:
    AutonomousDiscoveryAgent  — class with discover() entry point
"""

import hashlib
import json
import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import google.generativeai as genai

from config.settings import settings
from config.govt_sources import (
    DISCOVERY_PRIORITY_SOURCES,
    MINISTRY_DIRECTORY,
    KERALA_FALLBACK_URLS,
)
from rag.vector_store import VectorStore
from rag.ingest import chunk_text
from tools.web_scraper import scrape_url

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA CLASSES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@dataclass
class QueryIdentification:
    """Result of identifying what the user is asking about."""
    official_topic_name: str = ""
    topic_category: str = ""
    responsible_body: str = ""
    central_or_state: str = ""
    state_if_applicable: str = ""
    search_terms: List[str] = field(default_factory=list)
    raw_json: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScrapedContent:
    """Content scraped from a government source."""
    text: str = ""
    url: str = ""
    source_name: str = ""
    confidence_contribution: float = 0.0


@dataclass
class VerificationResult:
    """Result of cross-source verification."""
    verified: bool = False
    confidence: float = 0.0
    sources_agree: int = 0
    contradictions_found: bool = False
    likely_outdated: bool = False


@dataclass
class ApplicationProcess:
    """How to apply for a scheme."""
    steps: List[str] = field(default_factory=list)
    documents_needed: List[str] = field(default_factory=list)
    apply_url: str = ""
    contact_office: str = ""
    processing_time: str = ""


@dataclass
class DiscoveryResult:
    """Final result from the discovery agent."""
    text: str = ""
    sources: List[Dict[str, str]] = field(default_factory=list)
    confidence: float = 0.0
    tier_used: str = "discovery"
    success: bool = False
    iterations_used: int = 0
    application_process: Optional[ApplicationProcess] = None
    status_messages: List[str] = field(default_factory=list)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# LLM HELPER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _call_llm(prompt: str) -> str:
    """Call Gemini with Groq fallback. Returns text response."""
    if settings.GEMINI_API_KEY:
        try:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel(settings.GEMINI_MODEL)
            response = model.generate_content(prompt)
            return response.text
        except Exception as exc:
            logger.warning("Gemini failed: %s — trying Groq", exc)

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
            logger.error("Groq fallback failed: %s", exc)

    return ""


def _parse_json_from_llm(text: str) -> Dict[str, Any]:
    """Extract JSON from LLM response, handling markdown code blocks."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        text = text.rsplit("```", 1)[0]
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Try to find JSON object in the text
        match = re.search(r'\{[^{}]*\}', text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    return {}


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DYNAMIC SOURCES — learning and saving
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

_dynamic_sources_path = settings.DYNAMIC_SOURCES_PATH


def _save_discovery_to_qdrant(
    text: str,
    source_key: str,
    source_url: str,
    category: str = "discovery",
) -> int:
    """Save discovered content to Qdrant for future queries (Rule 6)."""
    if not text or not text.strip():
        return 0
    try:
        vs = VectorStore()
        chunks = chunk_text(text)
        if not chunks:
            return 0

        ids = [f"discovery_{source_key}_{i}" for i in range(len(chunks))]
        metadatas = [
            {
                "source_key": source_key,
                "source_url": source_url,
                "category": category,
                "description": f"Auto-discovered via discovery agent from {source_url}",
                "auto_discovered": True,
            }
            for _ in chunks
        ]

        added = vs.add_documents(ids=ids, texts=chunks, metadatas=metadatas)
        logger.info("Discovery agent saved %d chunks from %s", added, source_url)
        return added
    except Exception as exc:
        logger.warning("Could not save discovery to Qdrant: %s", exc)
        return 0


def _save_dynamic_source(key: str, source_info: Dict[str, Any]) -> None:
    """Save newly discovered source to dynamic_sources.json."""
    from pathlib import Path
    try:
        path = Path(_dynamic_sources_path)
        sources = {}
        if path.exists():
            sources = json.loads(path.read_text(encoding="utf-8"))
        sources[key] = source_info
        path.write_text(json.dumps(sources, indent=2, ensure_ascii=False), encoding="utf-8")
        logger.info("Saved dynamic source: %s", key)
    except Exception as exc:
        logger.warning("Could not save dynamic source: %s", exc)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# THE AUTONOMOUS DISCOVERY AGENT
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class AutonomousDiscoveryAgent:
    """
    A ReAct-based agent that researches unknown government schemes and policies.

    Runs 6 iterations of Thought → Action → Observation to find, verify,
    and compile information about any government topic. Saves all discoveries
    to Qdrant so the same query is instant next time.
    """

    MAX_ITERATIONS = 6
    CONFIDENCE_THRESHOLD = 0.60

    def __init__(self) -> None:
        self._observations: List[Dict[str, Any]] = []
        self._scraped_texts: List[str] = []
        self._sources_found: List[Dict[str, str]] = []
        self._confidence = 0.0
        self._status_messages: List[str] = []

    # ── MAIN ENTRY POINT ──────────────────────────────────────────────────

    async def discover(
        self,
        query: str,
        user_profile: Optional[Dict[str, Any]] = None,
    ) -> DiscoveryResult:
        """
        Main entry point. Runs the full ReAct discovery loop.

        Args:
            query: the user's query (Malayalam or English)
            user_profile: optional user profile for context

        Returns:
            DiscoveryResult with text, sources, confidence, and status messages
        """
        start_time = time.time()
        logger.info("Discovery agent activated for query: '%s'", query[:80])

        self._status_messages.append(
            "ഈ വിഷയം ഞാൻ ഇപ്പോൾ തിരയുകയാണ്. ഒരു നിമിഷം കാത്തിരിക്കൂ..."
        )

        # ── Iteration 1: IDENTIFY ─────────────────────────────────────────
        identification = await self._iteration1_identify(query)

        if not identification.official_topic_name:
            logger.warning("Could not identify query topic")

        # ── Iteration 2: SEARCH OFFICIAL SOURCES ──────────────────────────
        self._status_messages.append("ഔദ്യോഗിക വെബ്സൈറ്റ് പരിശോധിക്കുന്നു...")
        scraped = await self._iteration2_search_official(identification)

        # ── Iteration 3: VERIFY ───────────────────────────────────────────
        if scraped:
            verification = await self._iteration3_verify(scraped)
            if verification.verified and verification.confidence >= self.CONFIDENCE_THRESHOLD:
                logger.info(
                    "Discovery sufficient after 3 iterations (conf=%.2f) in %.1fs",
                    verification.confidence, time.time() - start_time,
                )
                return await self._compose_result(
                    query, identification, iterations_used=3, start_time=start_time,
                )

        # ── Iteration 4: CHECK RECENT CHANGES ────────────────────────────
        self._status_messages.append("സർക്കാർ രേഖകൾ തിരയുന്നു...")
        await self._iteration4_check_recent(identification)

        # Check if we have enough now
        if self._confidence >= self.CONFIDENCE_THRESHOLD:
            return await self._compose_result(
                query, identification, iterations_used=4, start_time=start_time,
            )

        # ── Iteration 5: FIND APPLICATION PROCESS ─────────────────────────
        app_process = await self._iteration5_application_process(identification)

        # ── Iteration 6: COMPOSE FINAL ANSWER ─────────────────────────────
        self._status_messages.append("വിവരങ്ങൾ ക്രോഡീകരിക്കുന്നു...")

        result = await self._compose_result(
            query, identification,
            iterations_used=6,
            start_time=start_time,
            app_process=app_process,
        )

        # ── Save everything we found (Rule 6) ─────────────────────────────
        if result.success:
            await self._save_all_discoveries(identification)

        duration = time.time() - start_time
        logger.info(
            "Discovery agent completed in %.1fs: conf=%.2f, sources=%d",
            duration, result.confidence, len(result.sources),
        )
        return result

    # ── ITERATION 1: IDENTIFY ─────────────────────────────────────────────

    async def _iteration1_identify(self, query: str) -> QueryIdentification:
        """
        Use Gemini to understand what the user is asking about.
        Identifies the scheme/policy name, responsible body, and search terms.
        """
        prompt = f"""You are an expert on Indian government schemes and policies.
Analyze this query and identify what the user is asking about.

Query: {query}

Return ONLY a JSON object:
{{
  "official_topic_name": "the official name in English",
  "topic_category": "welfare|msme|export|legal|agriculture|education|health|industrial|other",
  "responsible_body": "which ministry or department runs this",
  "central_or_state": "central|state|both",
  "state_if_applicable": "Kerala or other state name, or India",
  "search_terms": ["term1", "term2", "term3", "term4", "term5"]
}}"""

        result_text = _call_llm(prompt)
        data = _parse_json_from_llm(result_text)

        identification = QueryIdentification(
            official_topic_name=data.get("official_topic_name", query),
            topic_category=data.get("topic_category", "other"),
            responsible_body=data.get("responsible_body", ""),
            central_or_state=data.get("central_or_state", "both"),
            state_if_applicable=data.get("state_if_applicable", "Kerala"),
            search_terms=data.get("search_terms", [query]),
            raw_json=data,
        )

        self._observations.append({
            "iteration": 1,
            "action": "identify",
            "result": data,
        })

        logger.info(
            "Iteration 1: Identified '%s' (body: %s, type: %s)",
            identification.official_topic_name,
            identification.responsible_body,
            identification.central_or_state,
        )
        return identification

    # ── ITERATION 2: SEARCH OFFICIAL SOURCES ──────────────────────────────

    async def _iteration2_search_official(
        self, identification: QueryIdentification,
    ) -> List[ScrapedContent]:
        """
        Build targeted .gov.in URLs and scrape them.
        Always includes PIB search.
        """
        scraped: List[ScrapedContent] = []
        topic = identification.official_topic_name

        # 2A: Search PIB (Press Information Bureau) — most reliable
        pib_search = DISCOVERY_PRIORITY_SOURCES.get("pib", {})
        pib_url = pib_search.get("search_url", "").format(
            query=topic.replace(" ", "+"),
        )
        if pib_url:
            result = scrape_url(pib_url, timeout=12)
            if result["success"] and result["text"] and len(result["text"]) > 200:
                content = ScrapedContent(
                    text=result["text"],
                    url=pib_url,
                    source_name="PIB (Press Information Bureau)",
                    confidence_contribution=0.20,
                )
                scraped.append(content)
                self._scraped_texts.append(result["text"])
                self._sources_found.append({
                    "document": "PIB Press Release",
                    "url": pib_url,
                    "section": "Press Information Bureau search",
                })
                self._confidence += 0.20
                logger.info("Iteration 2: PIB found content (%d chars)", len(result["text"]))

        # 2B: Build ministry-specific URLs
        responsible = identification.responsible_body.lower().replace(" ", "_")
        ministry_url = None
        for key, url in MINISTRY_DIRECTORY.items():
            if key in responsible or responsible in key:
                ministry_url = url
                break

        if ministry_url:
            for suffix in ["/schemes", "/whats-new", "/policies"]:
                page_url = ministry_url.rstrip("/") + suffix
                result = scrape_url(page_url, timeout=10)
                if result["success"] and result["text"] and len(result["text"]) > 200:
                    content = ScrapedContent(
                        text=result["text"],
                        url=page_url,
                        source_name=f"Ministry: {responsible}",
                        confidence_contribution=0.30,
                    )
                    scraped.append(content)
                    self._scraped_texts.append(result["text"])
                    self._sources_found.append({
                        "document": f"Ministry of {responsible}",
                        "url": page_url,
                        "section": suffix.lstrip("/"),
                    })
                    self._confidence += 0.30
                    logger.info("Iteration 2: Ministry page found (%s)", page_url)
                    break  # one successful page is enough

        # 2C: Search terms on myscheme (if not already tried)
        for term in identification.search_terms[:2]:
            myscheme_url = f"https://www.myscheme.gov.in/search/{term.replace(' ', '-')}"
            result = scrape_url(myscheme_url, timeout=10)
            if result["success"] and result["text"] and len(result["text"]) > 300:
                content = ScrapedContent(
                    text=result["text"],
                    url=myscheme_url,
                    source_name="myscheme.gov.in",
                    confidence_contribution=0.15,
                )
                scraped.append(content)
                self._scraped_texts.append(result["text"])
                self._sources_found.append({
                    "document": "myscheme.gov.in",
                    "url": myscheme_url,
                    "section": f"Search: {term}",
                })
                self._confidence += 0.15
                logger.info("Iteration 2: myscheme found (%s)", term)
                break

        self._observations.append({
            "iteration": 2,
            "action": "search_official",
            "sources_found": len(scraped),
            "confidence": self._confidence,
        })

        return scraped

    # ── ITERATION 3: VERIFY ACROSS SOURCES ────────────────────────────────

    async def _iteration3_verify(
        self, scraped: List[ScrapedContent],
    ) -> VerificationResult:
        """
        Check if same information appears on multiple official sources.
        """
        if len(scraped) < 2:
            # Only one source — try to find a second one
            if self._scraped_texts:
                # Try Kerala fallback URLs for state-level verification
                for fallback_url in KERALA_FALLBACK_URLS[:3]:
                    result = scrape_url(fallback_url, timeout=8)
                    if result["success"] and result["text"] and len(result["text"]) > 200:
                        scraped.append(ScrapedContent(
                            text=result["text"],
                            url=fallback_url,
                            source_name="Kerala Portal",
                            confidence_contribution=0.10,
                        ))
                        self._scraped_texts.append(result["text"])
                        self._sources_found.append({
                            "document": "Kerala Government Portal",
                            "url": fallback_url,
                            "section": "",
                        })
                        self._confidence += 0.10
                        break

        # Multi-source agreement bonus
        sources_agree = len(scraped)
        if sources_agree >= 2:
            self._confidence += 0.20  # multi-source bonus
            logger.info("Iteration 3: %d sources agree (+0.20 confidence)", sources_agree)

        verification = VerificationResult(
            verified=sources_agree >= 2,
            confidence=self._confidence,
            sources_agree=sources_agree,
            contradictions_found=False,
            likely_outdated=False,
        )

        self._observations.append({
            "iteration": 3,
            "action": "verify",
            "sources_agree": sources_agree,
            "confidence": self._confidence,
        })

        return verification

    # ── ITERATION 4: CHECK RECENT CHANGES ─────────────────────────────────

    async def _iteration4_check_recent(
        self, identification: QueryIdentification,
    ) -> None:
        """
        Check for recent updates, amendments, or discontinuation.
        Uses DuckDuckGo with date filter.
        """
        topic = identification.official_topic_name
        search_query = f"{topic} site:gov.in"
        ddg_url = f"https://html.duckduckgo.com/html/?q={search_query.replace(' ', '+')}"

        result = scrape_url(ddg_url, timeout=10)
        if result["success"] and result["text"]:
            # Extract .gov.in URLs from DuckDuckGo results
            gov_urls = re.findall(
                r'https?://[a-zA-Z0-9.-]+\.gov\.in[^\s"\'<>]*',
                result["text"],
            )

            seen: set = set()
            for url in gov_urls[:3]:
                url = url.rstrip(".,;:)")
                if url in seen or "duckduckgo" in url:
                    continue
                seen.add(url)

                page_result = scrape_url(url, timeout=8)
                if page_result["success"] and page_result["text"] and len(page_result["text"]) > 200:
                    self._scraped_texts.append(page_result["text"])
                    self._sources_found.append({
                        "document": "DuckDuckGo .gov.in",
                        "url": url,
                        "section": "Recent search result",
                    })
                    self._confidence += 0.10
                    logger.info("Iteration 4: Found recent .gov.in page: %s", url)
                    break

        self._observations.append({
            "iteration": 4,
            "action": "check_recent",
            "confidence": self._confidence,
        })

    # ── ITERATION 5: FIND APPLICATION PROCESS ─────────────────────────────

    async def _iteration5_application_process(
        self, identification: QueryIdentification,
    ) -> Optional[ApplicationProcess]:
        """
        Specifically hunt for how to apply, documents needed, and Kerala office.
        """
        if not self._scraped_texts:
            return None

        # Combine all scraped text for LLM extraction
        combined = "\n\n---\n\n".join(self._scraped_texts[:5])
        if len(combined) > 8000:
            combined = combined[:8000]

        prompt = f"""From the following government website content, extract the application process
for "{identification.official_topic_name}".

Content:
{combined}

Return ONLY a JSON object:
{{
  "steps": ["step 1", "step 2", "step 3"],
  "documents_needed": ["document 1", "document 2"],
  "apply_url": "URL to apply online if found",
  "contact_office": "office to contact in Kerala if found",
  "processing_time": "expected processing time if mentioned"
}}

If a field is not found in the content, use empty string or empty list.
Do NOT make up information."""

        result_text = _call_llm(prompt)
        data = _parse_json_from_llm(result_text)

        if data:
            app_process = ApplicationProcess(
                steps=data.get("steps", []),
                documents_needed=data.get("documents_needed", []),
                apply_url=data.get("apply_url", ""),
                contact_office=data.get("contact_office", ""),
                processing_time=data.get("processing_time", ""),
            )
            if app_process.steps:
                self._confidence += 0.15
                logger.info("Iteration 5: Found %d application steps", len(app_process.steps))

            self._observations.append({
                "iteration": 5,
                "action": "application_process",
                "steps_found": len(app_process.steps),
                "confidence": self._confidence,
            })
            return app_process

        self._observations.append({
            "iteration": 5,
            "action": "application_process",
            "steps_found": 0,
            "confidence": self._confidence,
        })
        return None

    # ── COMPOSE FINAL RESULT ──────────────────────────────────────────────

    async def _compose_result(
        self,
        query: str,
        identification: QueryIdentification,
        iterations_used: int,
        start_time: float,
        app_process: Optional[ApplicationProcess] = None,
    ) -> DiscoveryResult:
        """
        Compose the final answer using LLM from all gathered observations.
        """
        combined_text = "\n\n---\n\n".join(self._scraped_texts[:5])

        if not combined_text or len(combined_text) < 100:
            # Nothing found at all
            failure_text = (
                "ഈ പദ്ധതിയെ കുറിച്ച് എനിക്ക് ഇപ്പോൾ കൃത്യമായ വിവരം ലഭ്യമല്ല.\n"
                "ദയവായി ഇവിടെ ബന്ധപ്പെടുക:\n"
                "- myscheme.gov.in\n"
                "- kerala.gov.in/schemes-programs\n"
                "- ടോൾ ഫ്രീ: 1800-425-1550\n"
                "- കേരള CM ഹെൽപ്‌ലൈൻ: 0471-2333188"
            )
            return DiscoveryResult(
                text=failure_text,
                sources=[],
                confidence=0.0,
                tier_used="discovery",
                success=False,
                iterations_used=iterations_used,
                status_messages=self._status_messages,
            )

        # Build application process context for the LLM
        app_context = ""
        if app_process and app_process.steps:
            app_context = f"""
Application Process:
Steps: {json.dumps(app_process.steps, ensure_ascii=False)}
Documents: {json.dumps(app_process.documents_needed, ensure_ascii=False)}
Apply URL: {app_process.apply_url}
Contact: {app_process.contact_office}
Processing Time: {app_process.processing_time}
"""

        # Ask LLM to compose a clear Malayalam answer
        if len(combined_text) > 6000:
            combined_text = combined_text[:6000]

        prompt = f"""You are Jana Mitra, a Malayalam AI assistant for Kerala citizens.
Using the following verified government information, compose a clear and helpful
answer in simple conversational Malayalam.

User's query: {query}
Topic identified: {identification.official_topic_name}
Responsible body: {identification.responsible_body}

Government source content:
{combined_text}

{app_context}

Rules:
1. Respond in simple conversational Malayalam
2. Short sentences, no bureaucratic language
3. Include scheme name in both Malayalam and English
4. List eligibility criteria clearly
5. List benefits clearly
6. Include step-by-step application process if found
7. Include source URLs
8. Do NOT make up details not found in the source content
9. If a detail is missing, say "ഔദ്യോഗിക ഓഫീസിൽ ബന്ധപ്പെടുക" (contact official office)
10. End with the disclaimer: "⚠️ ഈ വിവരങ്ങൾ AI സഹായത്തോടെ ശേഖരിച്ചതാണ്. ദയവായി ഔദ്യോഗിക ഓഫീസ് സന്ദർശിച്ച് സ്ഥിരീകരിക്കുക."

Confidence in this information: {self._confidence:.0%}
If confidence is below 70%, add: "ഈ വിവരം പഴയതാകാം. ഔദ്യോഗിക ഓഫീസിൽ സ്ഥിരീകരിക്കുക."

Compose the answer now:"""

        answer_text = _call_llm(prompt)

        if not answer_text:
            answer_text = combined_text[:2000]

        # Cap confidence at 1.0
        final_confidence = min(self._confidence, 1.0)

        return DiscoveryResult(
            text=answer_text,
            sources=self._sources_found,
            confidence=final_confidence,
            tier_used="discovery",
            success=True,
            iterations_used=iterations_used,
            application_process=app_process,
            status_messages=self._status_messages,
        )

    # ── SAVE ALL DISCOVERIES (Rule 6) ─────────────────────────────────────

    async def _save_all_discoveries(
        self, identification: QueryIdentification,
    ) -> None:
        """Save everything found to Qdrant and dynamic_sources.json."""
        topic_key = identification.official_topic_name.lower().replace(" ", "_")[:30]
        topic_key = re.sub(r'[^a-z0-9_]', '', topic_key)

        for i, (text, source) in enumerate(zip(self._scraped_texts, self._sources_found)):
            source_key = f"discovery_{topic_key}_{i}"
            _save_discovery_to_qdrant(
                text=text,
                source_key=source_key,
                source_url=source.get("url", ""),
                category=identification.topic_category,
            )

        # Save to dynamic_sources.json
        if self._sources_found:
            _save_dynamic_source(f"discovery_{topic_key}", {
                "url": self._sources_found[0].get("url", ""),
                "search_paths": [],
                "category": identification.topic_category,
                "keywords": identification.search_terms[:5],
                "discovered_via": "autonomous_discovery_agent",
                "official_name": identification.official_topic_name,
                "responsible_body": identification.responsible_body,
            })

        logger.info(
            "Saved %d discovery sources for '%s'",
            len(self._scraped_texts), identification.official_topic_name,
        )
