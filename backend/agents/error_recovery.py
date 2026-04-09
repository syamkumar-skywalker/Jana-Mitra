"""
Jana Mitra — Error Recovery Loop
====================================
Ensures agents NEVER crash or give up on first failure.
Implements a mandatory 3-step recovery loop:

    Step 1: Retry with MODIFIED query (broaden/narrow terms)
    Step 2: Try ALTERNATIVE source (different tier, different keywords)
    Step 3: If still failing → produce GRACEFUL FALLBACK (never empty)

Hard Constraints:
    - Never stop execution on first failure
    - Never apologize without retrying
    - Never return empty results
    - ALWAYS produce a useful answer with actionable steps

Exports:
    ErrorRecoveryLoop  — recover(query, failed_tier, agent_name) → RecoveryResult
"""

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@dataclass
class RecoveryResult:
    """Result of the error recovery process."""
    recovered: bool = False
    text: str = ""
    sources: List[Dict[str, str]] = field(default_factory=list)
    tier_used: str = ""
    confidence: float = 0.0
    recovery_method: str = ""  # "refined_query" | "alternative_source" | "graceful_fallback"
    attempts: int = 0


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# QUERY REFINEMENT STRATEGIES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


def _refine_query_broader(original_query: str) -> str:
    """
    Make the query broader/simpler to increase chances of matching.
    Strips specifics and focuses on the core topic.
    """
    try:
        from agents.scheme_agent import _call_llm

        prompt = f"""Simplify this search query to be BROADER and more general.
Remove specific details, keep only the core topic.

Original query: {original_query}

Return ONLY the simplified query string, nothing else.
Example: "IGNOAPS pension scheme for BPL women above 60 in Thrissur" → "old age pension scheme India"
"""
        result = _call_llm(prompt)
        refined = result.strip().strip('"').strip("'")
        if refined and len(refined) > 3:
            logger.info("Refined query (broader): '%s' → '%s'", original_query[:40], refined[:40])
            return refined
    except Exception as exc:
        logger.warning("Query broadening failed: %s", exc)

    # Fallback: take first few words
    words = original_query.split()
    return " ".join(words[:min(5, len(words))])


def _refine_query_alternate(original_query: str) -> str:
    """
    Rephrase the query with different terminology to match different sources.
    """
    try:
        from agents.scheme_agent import _call_llm

        prompt = f"""Rephrase this government scheme query using completely DIFFERENT words and synonyms.
Use alternative terminology that might match different government databases.

Original: {original_query}

Return ONLY the rephrased query, nothing else.
"""
        result = _call_llm(prompt)
        refined = result.strip().strip('"').strip("'")
        if refined and len(refined) > 3:
            logger.info("Refined query (alternate): '%s' → '%s'", original_query[:40], refined[:40])
            return refined
    except Exception as exc:
        logger.warning("Query alternation failed: %s", exc)

    return original_query


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# GRACEFUL FALLBACK GENERATOR
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


# Pre-built fallback content organized by topic category
FALLBACK_CONTACTS = {
    "scheme": {
        "ml": (
            "ഈ പദ്ധതിയെക്കുറിച്ചുള്ള ഏറ്റവും പുതിയ വിവരങ്ങൾക്ക്:\n\n"
            "📞 **ബന്ധപ്പെടേണ്ട നമ്പറുകൾ:**\n"
            "• ടോൾ ഫ്രീ: **1800-425-1550** (സർക്കാർ പദ്ധതി ഹെൽപ്‌ലൈൻ)\n"
            "• CM ഹെൽപ്‌ലൈൻ: **0471-2333188**\n"
            "• ജില്ലാ കളക്ടറേറ്റ്: നിങ്ങളുടെ ജില്ലയിലെ കളക്ടറേറ്റിൽ ബന്ധപ്പെടുക\n\n"
            "🌐 **ഓൺലൈൻ:**\n"
            "• myscheme.gov.in — എല്ലാ കേന്ദ്ര പദ്ധതികളും\n"
            "• kerala.gov.in/schemes-programs — കേരള സ്‌കീമുകൾ\n"
            "• pension.lsgkerala.gov.in — പെൻഷൻ വിവരങ്ങൾ\n\n"
            "🏢 **നേരിട്ട് സന്ദർശിക്കാം:**\n"
            "• നിങ്ങളുടെ പഞ്ചായത്ത് / മുനിസിപ്പാലിറ്റി ഓഫീസ്\n"
            "• അക്ഷയ കേന്ദ്രം (അപേക്ഷ സഹായം ലഭിക്കും)\n"
        ),
        "en": (
            "For the latest information about this scheme:\n\n"
            "📞 **Contact Numbers:**\n"
            "• Toll Free: **1800-425-1550** (Government Scheme Helpline)\n"
            "• CM Helpline: **0471-2333188**\n"
            "• District Collectorate: Contact your local collectorate\n\n"
            "🌐 **Online:**\n"
            "• myscheme.gov.in — All central schemes\n"
            "• kerala.gov.in/schemes-programs — Kerala schemes\n"
            "• pension.lsgkerala.gov.in — Pension information\n\n"
            "🏢 **Visit in Person:**\n"
            "• Your Panchayat / Municipality office\n"
            "• Akshaya Centre (they can help with applications)\n"
        ),
    },
    "sme": {
        "ml": (
            "ബിസിനസ് / MSME സംബന്ധമായ വിവരങ്ങൾക്ക്:\n\n"
            "📞 **ബന്ധപ്പെടേണ്ട നമ്പറുകൾ:**\n"
            "• MSME Helpline: **1800-11-1955** (ടോൾ ഫ്രീ)\n"
            "• DIC (District Industries Centre): നിങ്ങളുടെ ജില്ലാ DIC ഓഫീസ്\n"
            "• KSWIFT Helpline: **0471-2318922**\n\n"
            "🌐 **ഓൺലൈൻ:**\n"
            "• udyamregistration.gov.in — MSME രജിസ്ട്രേഷൻ\n"
            "• mudra.org.in — MUDRA ലോൺ\n"
            "• k-swift.kerala.gov.in — Kerala Single Window\n"
        ),
        "en": (
            "For business/MSME information:\n\n"
            "📞 **Contact:**\n"
            "• MSME Helpline: **1800-11-1955** (Toll Free)\n"
            "• DIC (District Industries Centre): Your district DIC office\n"
            "• KSWIFT Helpline: **0471-2318922**\n\n"
            "🌐 **Online:**\n"
            "• udyamregistration.gov.in — MSME Registration\n"
            "• mudra.org.in — MUDRA Loan\n"
            "• k-swift.kerala.gov.in — Kerala Single Window\n"
        ),
    },
    "grievance": {
        "ml": (
            "നിങ്ങളുടെ പരാതി/RTI സംബന്ധമായ വിവരങ്ങൾക്ക്:\n\n"
            "📞 **ബന്ധപ്പെടേണ്ട നമ്പറുകൾ:**\n"
            "• CM ഹെൽപ്‌ലൈൻ: **0471-2333188**\n"
            "• Anti-Corruption Bureau: **1800-425-2398**\n"
            "• Consumer Helpline: **1800-11-4000**\n\n"
            "🌐 **ഓൺലൈൻ:**\n"
            "• rtionline.gov.in — RTI ഫയൽ ചെയ്യാൻ (ഫീസ്: ₹10)\n"
            "• pgportal.gov.in (CPGRAMS) — കേന്ദ്ര പരാതി\n"
            "• keralacitizengrievance.in — കേരള പരാതി\n\n"
            "📝 **RTI ഫയൽ ചെയ്യാനുള്ള ഘട്ടങ്ങൾ:**\n"
            "1. rtionline.gov.in-ൽ ലോഗിൻ ചെയ്യുക\n"
            "2. ₹10 ഫീസ് അടയ്ക്കുക\n"
            "3. 30 ദിവസത്തിനുള്ളിൽ മറുപടി ലഭിക്കും\n"
        ),
        "en": (
            "For grievance/RTI information:\n\n"
            "📞 **Contact:**\n"
            "• CM Helpline: **0471-2333188**\n"
            "• Anti-Corruption Bureau: **1800-425-2398**\n"
            "• Consumer Helpline: **1800-11-4000**\n\n"
            "🌐 **Online:**\n"
            "• rtionline.gov.in — File RTI (Fee: ₹10)\n"
            "• pgportal.gov.in (CPGRAMS) — Central grievance\n"
            "• keralacitizengrievance.in — Kerala grievance\n\n"
            "📝 **Steps to file RTI:**\n"
            "1. Log in at rtionline.gov.in\n"
            "2. Pay ₹10 fee\n"
            "3. Response within 30 days\n"
        ),
    },
}


def _generate_graceful_fallback(
    query: str,
    agent_category: str = "scheme",
    language: str = "ml",
) -> RecoveryResult:
    """
    Generate an actionable fallback response when all retrieval tiers fail.
    NEVER returns empty — always provides contact info + next steps.
    """
    # Try LLM-generated contextual fallback first
    try:
        from agents.scheme_agent import _call_llm

        lang_instruction = "in simple conversational Malayalam" if language == "ml" else "in clear English"

        prompt = f"""The user asked: "{query}"

I could not find specific information about this topic from government websites.
Generate a helpful response {lang_instruction} that:
1. Acknowledges what they're looking for
2. Provides the MOST LIKELY relevant government office/portal they should contact
3. Gives a specific first step they can take RIGHT NOW
4. Includes at least one phone number and one website

DO NOT say "I couldn't find information" — instead, provide the best guidance you can from your knowledge.
DO NOT make up specific scheme details you're not sure about.
DO include real, verified helpline numbers and portal URLs.
"""
        llm_fallback = _call_llm(prompt)
        if llm_fallback and len(llm_fallback) > 50:
            return RecoveryResult(
                recovered=True,
                text=llm_fallback,
                sources=[{"document": "General Knowledge", "url": "myscheme.gov.in", "section": "Fallback advisory"}],
                tier_used="llm_fallback",
                confidence=0.25,
                recovery_method="graceful_fallback",
                attempts=3,
            )
    except Exception as exc:
        logger.warning("LLM fallback generation failed: %s", exc)

    # Ultimate fallback: pre-built contact info
    fallback_map = FALLBACK_CONTACTS.get(agent_category, FALLBACK_CONTACTS["scheme"])
    fallback_text = fallback_map.get(language, fallback_map["ml"])

    return RecoveryResult(
        recovered=True,
        text=fallback_text,
        sources=[
            {"document": "Emergency Contacts", "url": "myscheme.gov.in", "section": "Helpline"},
        ],
        tier_used="static_fallback",
        confidence=0.10,
        recovery_method="graceful_fallback",
        attempts=3,
    )


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# ERROR RECOVERY LOOP
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class ErrorRecoveryLoop:
    """
    3-step error recovery that agents invoke when retrieval fails.
    
    HARD CONSTRAINTS:
        - Never stop execution on first failure
        - Never apologize without retrying
        - Never return empty results
        - ALWAYS produce a useful answer
    """

    def recover(
        self,
        query: str,
        agent_category: str = "scheme",
        language: str = "ml",
        profile_filters: Optional[Dict[str, Any]] = None,
    ) -> RecoveryResult:
        """
        Run the 3-step recovery loop.

        Args:
            query: the original query that failed
            agent_category: "scheme" | "sme" | "grievance"
            language: "ml" or "en"
            profile_filters: optional profile-based filters

        Returns:
            RecoveryResult — ALWAYS contains useful content, never empty
        """
        start_time = time.time()
        logger.info("Error Recovery activated for query: '%s'", query[:60])

        # ── STEP 1: Retry with BROADER query ──────────────────────────────
        try:
            broader_query = _refine_query_broader(query)
            if broader_query and broader_query != query:
                from tools.smart_retrieval import smart_retrieve
                result = smart_retrieve(broader_query, category=agent_category, profile_filters=profile_filters)

                if result.get("success") and result.get("text") and len(result["text"]) > 100:
                    logger.info(
                        "Recovery Step 1 succeeded with broader query in %.1fs",
                        time.time() - start_time,
                    )
                    return RecoveryResult(
                        recovered=True,
                        text=result["text"],
                        sources=result.get("sources", []),
                        tier_used=result.get("tier_used", "recovery"),
                        confidence=result.get("confidence", 0.3),
                        recovery_method="refined_query",
                        attempts=1,
                    )
        except Exception as exc:
            logger.warning("Recovery Step 1 failed: %s", exc)

        # ── STEP 2: Retry with ALTERNATE phrasing ─────────────────────────
        try:
            alt_query = _refine_query_alternate(query)
            if alt_query and alt_query != query:
                from tools.smart_retrieval import smart_retrieve
                result = smart_retrieve(alt_query, category=agent_category, profile_filters=profile_filters)

                if result.get("success") and result.get("text") and len(result["text"]) > 100:
                    logger.info(
                        "Recovery Step 2 succeeded with alternate query in %.1fs",
                        time.time() - start_time,
                    )
                    return RecoveryResult(
                        recovered=True,
                        text=result["text"],
                        sources=result.get("sources", []),
                        tier_used=result.get("tier_used", "recovery"),
                        confidence=result.get("confidence", 0.25),
                        recovery_method="alternative_source",
                        attempts=2,
                    )
        except Exception as exc:
            logger.warning("Recovery Step 2 failed: %s", exc)

        # ── STEP 3: Graceful fallback — NEVER empty ──────────────────────
        logger.info(
            "Recovery Steps 1-2 failed — generating graceful fallback (%.1fs)",
            time.time() - start_time,
        )
        return _generate_graceful_fallback(query, agent_category, language)
