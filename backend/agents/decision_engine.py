"""
Jana Mitra — Decision Engine
===============================
MANDATORY first-pass classifier. Before ANY agent answers, the Decision Engine
determines whether the query requires real-time web tool usage or can be
answered from model knowledge.

Classification Categories:
    REALTIME  — requires web browsing / tool calls BEFORE responding
    GENERAL   — can be answered from model knowledge alone
    UNCERTAIN — ambiguous → defaults to REALTIME (safe fallback)

The engine uses a two-phase approach:
    Phase 1: Fast keyword matching (< 1ms) — catches ~70% of queries
    Phase 2: LLM classification (only for ambiguous queries)

Exports:
    DecisionEngine  — classify(query) → DecisionVerdict
    DecisionVerdict  — dataclass with classification + reasoning
"""

import logging
import re
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class QueryCategory(str, Enum):
    REALTIME = "REALTIME"
    GENERAL = "GENERAL"
    UNCERTAIN = "UNCERTAIN"


@dataclass
class DecisionVerdict:
    """The routing decision for a query."""
    category: QueryCategory = QueryCategory.UNCERTAIN
    requires_web_tools: bool = True
    confidence: float = 0.0
    reasoning: str = ""
    forced_tool_actions: list = field(default_factory=list)
    # e.g. ["search_schemes", "scrape_portal", "check_eligibility"]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# KEYWORD RULES (Phase 1 — Fast Path)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Keywords that ALWAYS indicate REALTIME (web tools mandatory)
REALTIME_KEYWORDS_EN = [
    # Action-oriented
    "find", "search", "apply", "register", "check status", "download",
    "track", "locate", "get form", "fill form", "submit",
    # Information that changes
    "latest", "current", "recent", "updated", "new scheme", "deadline",
    "last date", "notification", "circular", "order",
    # Government-specific
    "scheme", "subsidy", "grant", "pension", "loan", "benefit",
    "eligibility", "documents needed", "how to apply", "application",
    "portal", "website", "gov.in", "government",
    # Location-specific
    "near me", "nearest", "office address", "contact number", "helpline",
    "district office", "panchayat", "block office",
    # Specific portals
    "myscheme", "udyam", "mudra", "pmegp", "ksfe", "sevana",
    "e-district", "akshaya", "rti", "cpgrams",
]

REALTIME_KEYWORDS_ML = [
    # Malayalam action words
    "കണ്ടെത്തുക", "തിരയുക", "അപേക്ഷിക്കുക", "രജിസ്റ്റർ",
    "സ്റ്റാറ്റസ്", "ഡൗൺലോഡ്", "ഫോം", "സമർപ്പിക്കുക",
    # Malayalam scheme/benefit words
    "പദ്ധതി", "സ്കീം", "സബ്‌സിഡി", "ഗ്രാന്റ്", "പെൻഷൻ",
    "വായ്പ", "ആനുകൂല്യം", "യോഗ്യത", "രേഖകൾ",
    "അപേക്ഷ", "അപേക്ഷിക്കാൻ", "ബെനഫിറ്റ്",
    # Malayalam location
    "അടുത്ത", "ഓഫീസ്", "പഞ്ചായത്ത്", "ഹെൽപ്‌ലൈൻ",
    # Malayalam government
    "സർക്കാർ", "ഗവൺമെന്റ്", "വെബ്‌സൈറ്റ്",
    # Latest/new
    "പുതിയ", "ഏറ്റവും", "അവസാന", "തീയതി",
]

# Keywords that indicate GENERAL (no web tools needed)
GENERAL_KEYWORDS_EN = [
    "hello", "hi", "thanks", "thank you", "good morning", "good evening",
    "who are you", "what is jana mitra", "what can you do",
    "explain", "define", "meaning of", "what is", "tell me about",
    "how does", "why is",
]

GENERAL_KEYWORDS_ML = [
    "നമസ്കാരം", "ഹലോ", "നന്ദി", "സുപ്രഭാതം",
    "ആരാണ്", "എന്താണ്", "വിശദീകരിക്കുക",
]


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DECISION ENGINE
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class DecisionEngine:
    """
    Mandatory first-pass query classifier.
    
    Two-phase approach:
        Phase 1: Keyword matching — fast, catches obvious cases
        Phase 2: LLM classification — only for ambiguous queries
    
    Default behavior: if uncertain, classify as REALTIME (safe fallback).
    """

    def classify(self, query: str, intent: Optional[str] = None) -> DecisionVerdict:
        """
        Classify a query into REALTIME / GENERAL / UNCERTAIN.

        Args:
            query: the user's raw query text
            intent: optional pre-classified intent from IntentDistiller

        Returns:
            DecisionVerdict with classification and tool requirements
        """
        query_lower = query.lower().strip()

        # ── Phase 1: Fast keyword matching ────────────────────────────────
        verdict = self._keyword_classify(query_lower)
        if verdict.confidence >= 0.80:
            logger.info(
                "Decision Engine [FAST]: %s (conf=%.2f) — %s",
                verdict.category.value, verdict.confidence, verdict.reasoning,
            )
            return verdict

        # ── Phase 1B: Intent-based override ───────────────────────────────
        if intent:
            intent_verdict = self._intent_classify(intent)
            if intent_verdict.confidence >= 0.80:
                logger.info(
                    "Decision Engine [INTENT]: %s (conf=%.2f) — %s",
                    intent_verdict.category.value, intent_verdict.confidence,
                    intent_verdict.reasoning,
                )
                return intent_verdict

        # ── Phase 2: LLM classification (for ambiguous queries) ───────────
        llm_verdict = self._llm_classify(query)
        if llm_verdict.confidence >= 0.60:
            logger.info(
                "Decision Engine [LLM]: %s (conf=%.2f) — %s",
                llm_verdict.category.value, llm_verdict.confidence,
                llm_verdict.reasoning,
            )
            return llm_verdict

        # ── Default: UNCERTAIN → treat as REALTIME ────────────────────────
        logger.info("Decision Engine [DEFAULT]: UNCERTAIN → REALTIME for query: '%s'", query[:60])
        return DecisionVerdict(
            category=QueryCategory.UNCERTAIN,
            requires_web_tools=True,
            confidence=0.50,
            reasoning="Ambiguous query — defaulting to REALTIME for safety",
            forced_tool_actions=["web_search"],
        )

    def _keyword_classify(self, query_lower: str) -> DecisionVerdict:
        """Phase 1: Fast keyword matching."""
        realtime_hits = 0
        general_hits = 0
        matched_realtime = []
        matched_general = []

        # Check REALTIME keywords
        for kw in REALTIME_KEYWORDS_EN + REALTIME_KEYWORDS_ML:
            if kw.lower() in query_lower:
                realtime_hits += 1
                matched_realtime.append(kw)

        # Check GENERAL keywords
        for kw in GENERAL_KEYWORDS_EN + GENERAL_KEYWORDS_ML:
            if kw.lower() in query_lower:
                general_hits += 1
                matched_general.append(kw)

        # Decision logic
        if realtime_hits > 0 and general_hits == 0:
            # Pure REALTIME
            tool_actions = self._determine_tool_actions(query_lower, matched_realtime)
            return DecisionVerdict(
                category=QueryCategory.REALTIME,
                requires_web_tools=True,
                confidence=min(0.80 + realtime_hits * 0.05, 0.99),
                reasoning=f"Matched REALTIME keywords: {matched_realtime[:3]}",
                forced_tool_actions=tool_actions,
            )

        if general_hits > 0 and realtime_hits == 0:
            # Pure GENERAL
            return DecisionVerdict(
                category=QueryCategory.GENERAL,
                requires_web_tools=False,
                confidence=min(0.80 + general_hits * 0.05, 0.95),
                reasoning=f"Matched GENERAL keywords: {matched_general[:3]}",
            )

        if realtime_hits > 0 and general_hits > 0:
            # Mixed — lean towards REALTIME if more hits
            if realtime_hits >= general_hits:
                return DecisionVerdict(
                    category=QueryCategory.REALTIME,
                    requires_web_tools=True,
                    confidence=0.75,
                    reasoning=f"Mixed keywords but REALTIME dominant ({realtime_hits} vs {general_hits})",
                    forced_tool_actions=["web_search"],
                )

        # No keywords matched — low confidence
        return DecisionVerdict(
            category=QueryCategory.UNCERTAIN,
            requires_web_tools=True,
            confidence=0.30,
            reasoning="No strong keyword signals detected",
        )

    def _intent_classify(self, intent: str) -> DecisionVerdict:
        """Phase 1B: Classify based on IntentDistiller output."""
        REALTIME_INTENTS = {
            "scheme_discovery", "application_status", "document_help",
            "sme_guidance", "grievance_filing", "navigation",
        }

        if intent in REALTIME_INTENTS:
            return DecisionVerdict(
                category=QueryCategory.REALTIME,
                requires_web_tools=True,
                confidence=0.90,
                reasoning=f"Intent '{intent}' always requires real-time data",
                forced_tool_actions=["web_search", "portal_lookup"],
            )

        return DecisionVerdict(
            category=QueryCategory.GENERAL,
            requires_web_tools=False,
            confidence=0.70,
            reasoning=f"Intent '{intent}' does not require web tools",
        )

    def _llm_classify(self, query: str) -> DecisionVerdict:
        """Phase 2: LLM-based classification for ambiguous queries."""
        try:
            from agents.scheme_agent import _call_llm

            prompt = f"""Classify this user query into exactly one category.

Query: {query}

Categories:
- REALTIME: Needs live/current data from websites. Examples: finding government schemes, checking eligibility, application processes, latest notifications, specific portal info, local office details.
- GENERAL: Can be answered from general knowledge. Examples: greetings, definitions, explaining concepts, general how-to questions not tied to specific current data.

Return ONLY one word: REALTIME or GENERAL"""

            result = _call_llm(prompt).strip().upper()

            if "REALTIME" in result:
                return DecisionVerdict(
                    category=QueryCategory.REALTIME,
                    requires_web_tools=True,
                    confidence=0.85,
                    reasoning="LLM classified as REALTIME",
                    forced_tool_actions=["web_search"],
                )
            elif "GENERAL" in result:
                return DecisionVerdict(
                    category=QueryCategory.GENERAL,
                    requires_web_tools=False,
                    confidence=0.80,
                    reasoning="LLM classified as GENERAL",
                )

        except Exception as exc:
            logger.warning("LLM classification failed: %s — defaulting to REALTIME", exc)

        # LLM failed — return low confidence
        return DecisionVerdict(
            category=QueryCategory.UNCERTAIN,
            requires_web_tools=True,
            confidence=0.40,
            reasoning="LLM classification failed — defaulting to REALTIME",
        )

    def _determine_tool_actions(self, query_lower: str, matched_keywords: list) -> list:
        """Determine which specific tool actions are required."""
        actions = []

        # Scheme-related → search schemes
        scheme_words = {"scheme", "subsidy", "grant", "pension", "loan", "benefit",
                        "പദ്ധതി", "സ്കീം", "സബ്‌സിഡി", "പെൻഷൻ", "വായ്പ", "ആനുകൂല്യം"}
        if any(w in query_lower for w in scheme_words):
            actions.append("search_schemes")

        # Portal-specific → scrape portal
        portal_words = {"portal", "website", "gov.in", "myscheme", "udyam", "mudra",
                        "വെബ്‌സൈറ്റ്"}
        if any(w in query_lower for w in portal_words):
            actions.append("scrape_portal")

        # Eligibility → check eligibility
        elig_words = {"eligibility", "eligible", "qualify", "documents", "യോഗ്യത", "രേഖകൾ"}
        if any(w in query_lower for w in elig_words):
            actions.append("check_eligibility")

        # Application → find application process
        apply_words = {"apply", "application", "register", "form", "അപേക്ഷ", "രജിസ്റ്റർ", "ഫോം"}
        if any(w in query_lower for w in apply_words):
            actions.append("find_application_process")

        # Location → find local office
        location_words = {"near me", "nearest", "office", "address", "helpline",
                          "അടുത്ത", "ഓഫീസ്", "ഹെൽപ്‌ലൈൻ"}
        if any(w in query_lower for w in location_words):
            actions.append("find_local_office")

        # Default if nothing specific matched
        if not actions:
            actions.append("web_search")

        return actions
