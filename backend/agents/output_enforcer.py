"""
Jana Mitra — Output Enforcer
================================
Post-processing validator that runs on EVERY agent response before
returning to the user. Ensures response quality meets strict standards.

Checks:
    1. Direct Answer — response contains actual answer, not just redirects
    2. Extracted Info — if web tools were used, response cites specific data
    3. Actionable Steps — response includes concrete next step
    4. Forbidden Phrases — strips lazy/vague language

Forbidden Patterns:
    - "You can visit..." → should extract info FROM that site
    - "I recommend checking..." → should CHECK and present findings
    - Vague suggestions without execution details
    - Empty apologies without actionable content

Exports:
    OutputEnforcer  — enforce(response, verdict, retrieval) → EnforcedResponse
"""

import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# DATA TYPES
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


@dataclass
class QualityReport:
    """Quality assessment of a response."""
    has_direct_answer: bool = False
    has_extracted_info: bool = False
    has_actionable_steps: bool = False
    has_forbidden_phrases: bool = False
    forbidden_phrases_found: List[str] = field(default_factory=list)
    quality_score: float = 0.0  # 0.0 to 1.0
    issues: List[str] = field(default_factory=list)


@dataclass
class EnforcedResponse:
    """The output after enforcement processing."""
    text: str = ""
    was_modified: bool = False
    quality_report: Optional[QualityReport] = None
    modifications_made: List[str] = field(default_factory=list)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# FORBIDDEN PHRASE PATTERNS
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# Patterns that indicate the agent is being lazy (not extracting information)
FORBIDDEN_PATTERNS_EN = [
    r"(?i)you\s+(can|should|may)\s+visit",
    r"(?i)i\s+recommend\s+(you\s+)?(check|visit|go\s+to|look\s+at)",
    r"(?i)please\s+(check|visit|go\s+to|refer\s+to)",
    r"(?i)for\s+more\s+(information|details),?\s+(please\s+)?(visit|check|refer|see)",
    r"(?i)you\s+might\s+want\s+to\s+(check|visit|look)",
    r"(?i)try\s+visiting",
    r"(?i)i\s+suggest\s+(you\s+)?(visit|check|go)",
]

FORBIDDEN_PATTERNS_ML = [
    r"സന്ദർശിക്കുക\s*$",  # Just "visit" at end without context
    r"(?i)ദയവായി\s+.*?സന്ദർശിക്കുക\s*$",  # "Please visit X" as final answer
    r"പരിശോധിക്കുക\s*$",  # Just "check" at end
]

# Minimum response length thresholds (characters)
MIN_RESPONSE_LENGTH = 100
MIN_ACTIONABLE_LENGTH = 50


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# OUTPUT ENFORCER
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━


class OutputEnforcer:
    """
    Post-processing validator for ALL agent responses.
    
    Enforces quality standards:
        1. Direct answers (not redirects)
        2. Extracted information (when web tools used)
        3. Actionable next steps
        4. No forbidden lazy phrases
    """

    def enforce(
        self,
        response_text: str,
        was_realtime: bool = False,
        retrieval_context: str = "",
        sources: Optional[List[Dict[str, str]]] = None,
        language: str = "ml",
        agent_category: str = "scheme",
    ) -> EnforcedResponse:
        """
        Validate and optionally fix a response.

        Args:
            response_text: the raw agent response
            was_realtime: True if Decision Engine classified as REALTIME
            retrieval_context: the raw retrieved text (for injection if needed)
            sources: list of source citations
            language: "ml" or "en"
            agent_category: "scheme" | "sme" | "grievance"

        Returns:
            EnforcedResponse with potentially modified text
        """
        if not response_text or not response_text.strip():
            logger.warning("Output Enforcer received EMPTY response — generating emergency fallback")
            return self._emergency_fallback(language, agent_category)

        # ── Quality Assessment ────────────────────────────────────────────
        report = self._assess_quality(response_text, was_realtime, retrieval_context)
        modifications = []
        modified_text = response_text

        # ── Fix 1: Strip forbidden phrases ────────────────────────────────
        if report.has_forbidden_phrases:
            modified_text, stripped = self._strip_forbidden_phrases(modified_text)
            if stripped:
                modifications.append(f"Stripped {len(stripped)} forbidden phrases")

        # ── Fix 2: Ensure minimum length / substance ─────────────────────
        if len(modified_text.strip()) < MIN_RESPONSE_LENGTH:
            modified_text = self._enhance_thin_response(
                modified_text, retrieval_context, language, agent_category,
            )
            modifications.append("Enhanced thin response with additional context")

        # ── Fix 3: Append actionable steps if missing ─────────────────────
        if not report.has_actionable_steps:
            action_block = self._generate_action_steps(language, agent_category, sources)
            if action_block:
                modified_text = modified_text.rstrip() + "\n\n" + action_block
                modifications.append("Appended actionable next steps")

        # ── Fix 4: Re-prompt if REALTIME but no extracted info ────────────
        if was_realtime and not report.has_extracted_info and retrieval_context:
            injection = self._inject_extracted_data(
                modified_text, retrieval_context, language
            )
            if injection:
                modified_text = injection
                modifications.append("Re-composed with extracted web data")

        return EnforcedResponse(
            text=modified_text,
            was_modified=bool(modifications),
            quality_report=report,
            modifications_made=modifications,
        )

    def _assess_quality(
        self,
        response_text: str,
        was_realtime: bool,
        retrieval_context: str,
    ) -> QualityReport:
        """Assess response quality across all dimensions."""
        issues = []
        score = 0.0

        # 1. Direct Answer check
        has_direct = len(response_text.strip()) >= MIN_RESPONSE_LENGTH
        if has_direct:
            score += 0.25
        else:
            issues.append("Response too short / lacks substance")

        # 2. Extracted Info check (only relevant for REALTIME)
        has_extracted = True
        if was_realtime:
            # Check if response contains specific data indicators
            has_numbers = bool(re.search(r'₹[\d,]+|[\d,]+\s*(രൂപ|rupees)', response_text))
            has_urls = bool(re.search(r'https?://[^\s]+', response_text))
            has_specifics = bool(re.search(r'\d{4}|\d+\s*%|phase|tier|category', response_text, re.I))

            has_extracted = has_numbers or has_urls or has_specifics
            if has_extracted:
                score += 0.25
            else:
                issues.append("REALTIME response lacks extracted specifics (numbers, URLs, data)")

        # 3. Actionable Steps check
        action_markers = [
            "ഘട്ടം", "step", "ആദ്യം", "first", "അടുത്ത", "next",
            "ചെയ്യുക", "do", "ബന്ധപ്പെടുക", "contact",
            "1.", "2.", "①", "②", "•",
        ]
        has_actionable = any(m.lower() in response_text.lower() for m in action_markers)
        if has_actionable:
            score += 0.25
        else:
            issues.append("Response lacks actionable steps")

        # 4. Forbidden Phrases check
        forbidden_found = []
        all_patterns = FORBIDDEN_PATTERNS_EN + FORBIDDEN_PATTERNS_ML

        # Only flag as forbidden if the ENTIRE response is just a redirect
        # Not if a redirect appears alongside real content
        response_lines = [l.strip() for l in response_text.split("\n") if l.strip()]
        total_substantive_lines = sum(1 for l in response_lines if len(l) > 30)

        if total_substantive_lines <= 3:
            # Short response → check strictly for forbidden patterns
            for pattern in all_patterns:
                matches = re.findall(pattern, response_text)
                if matches:
                    forbidden_found.extend(matches)

        has_forbidden = bool(forbidden_found)
        if not has_forbidden:
            score += 0.25
        else:
            issues.append(f"Contains forbidden redirect phrases: {forbidden_found[:3]}")

        return QualityReport(
            has_direct_answer=has_direct,
            has_extracted_info=has_extracted,
            has_actionable_steps=has_actionable,
            has_forbidden_phrases=has_forbidden,
            forbidden_phrases_found=forbidden_found,
            quality_score=score,
            issues=issues,
        )

    def _strip_forbidden_phrases(self, text: str) -> tuple:
        """Remove forbidden lazy phrases from the response."""
        stripped = []
        all_patterns = FORBIDDEN_PATTERNS_EN + FORBIDDEN_PATTERNS_ML

        for pattern in all_patterns:
            matches = re.findall(pattern, text)
            if matches:
                stripped.extend(matches)
                # Replace the pattern with nothing, but only if the line is mostly a redirect
                lines = text.split("\n")
                cleaned_lines = []
                for line in lines:
                    if re.search(pattern, line) and len(line.strip()) < 100:
                        # Short redirect line — remove it
                        continue
                    cleaned_lines.append(line)
                text = "\n".join(cleaned_lines)

        return text.strip(), stripped

    def _enhance_thin_response(
        self,
        text: str,
        retrieval_context: str,
        language: str,
        agent_category: str,
    ) -> str:
        """Enhance a response that's too thin/short to be useful."""
        if not retrieval_context:
            return text

        try:
            from agents.scheme_agent import _call_llm

            lang_inst = "in conversational Malayalam" if language == "ml" else "in clear English"

            prompt = f"""The following response is too brief to be helpful. Enhance it {lang_inst} using the provided context.

Current response: {text}

Available context from government sources:
{retrieval_context[:3000]}

Requirements:
1. Keep the original meaning but add more specific details from the context
2. Include specific numbers, eligibility criteria, or benefits if found
3. Add at least one concrete action step
4. Do NOT add information not supported by the context
5. Respond {lang_inst}
"""
            enhanced = _call_llm(prompt)
            if enhanced and len(enhanced) > len(text):
                logger.info("Enhanced thin response: %d → %d chars", len(text), len(enhanced))
                return enhanced
        except Exception as exc:
            logger.warning("Response enhancement failed: %s", exc)

        return text

    def _generate_action_steps(
        self,
        language: str,
        agent_category: str,
        sources: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """Generate actionable next steps block."""
        if language == "ml":
            header = "🎯 **ഇപ്പോൾ ചെയ്യേണ്ടത്:**"
            if agent_category == "scheme":
                steps = [
                    "1. നിങ്ങളുടെ പഞ്ചായത്ത്/മുനിസിപ്പാലിറ്റി ഓഫീസ് സന്ദർശിക്കുക",
                    "2. ആധാർ, റേഷൻ കാർഡ്, ബാങ്ക് പാസ്ബുക്ക് കൈയിൽ കരുതുക",
                    "3. അക്ഷയ കേന്ദ്രത്തിൽ അപേക്ഷ സഹായം ലഭിക്കും",
                ]
            elif agent_category == "sme":
                steps = [
                    "1. udyamregistration.gov.in-ൽ MSME രജിസ്ട്രേഷൻ ചെയ്യുക",
                    "2. നിങ്ങളുടെ ജില്ലാ DIC ഓഫീസ് സന്ദർശിക്കുക",
                    "3. ബിസിനസ് പ്ലാൻ, ആധാർ, PAN കാർഡ് കരുതുക",
                ]
            else:  # grievance
                steps = [
                    "1. rtionline.gov.in-ൽ RTI ഫയൽ ചെയ്യുക (₹10 ഫീസ്)",
                    "2. ജില്ലാ കളക്ടറേറ്റിൽ പരാതി അറിയിക്കുക",
                    "3. CM ഹെൽപ്‌ലൈൻ: 0471-2333188 വിളിക്കുക",
                ]
        else:
            header = "🎯 **What to do right now:**"
            if agent_category == "scheme":
                steps = [
                    "1. Visit your Panchayat/Municipality office",
                    "2. Keep Aadhaar, Ration Card, Bank Passbook ready",
                    "3. Akshaya Centre can help with applications",
                ]
            elif agent_category == "sme":
                steps = [
                    "1. Register at udyamregistration.gov.in",
                    "2. Visit your District Industries Centre (DIC)",
                    "3. Keep business plan, Aadhaar, PAN Card ready",
                ]
            else:
                steps = [
                    "1. File RTI at rtionline.gov.in (Fee: ₹10)",
                    "2. Report to District Collectorate",
                    "3. Call CM Helpline: 0471-2333188",
                ]

        return header + "\n" + "\n".join(steps)

    def _inject_extracted_data(
        self,
        response_text: str,
        retrieval_context: str,
        language: str,
    ) -> Optional[str]:
        """Re-compose response to include extracted data from web tools."""
        if not retrieval_context or len(retrieval_context) < 50:
            return None

        try:
            from agents.scheme_agent import _call_llm

            lang_inst = "in conversational Malayalam" if language == "ml" else "in clear English"

            prompt = f"""Rewrite this response to include SPECIFIC data extracted from the government source.

Current response (too vague): {response_text[:2000]}

Extracted government source data:
{retrieval_context[:3000]}

Requirements:
1. Replace vague statements with SPECIFIC data from the source
2. Include exact numbers (amounts, percentages, dates) if found
3. Include eligibility criteria if found
4. Include step-by-step process if found
5. Keep the helpful, empathetic tone
6. Respond {lang_inst}
7. Do NOT add information not in the source data
"""
            rewritten = _call_llm(prompt)
            if rewritten and len(rewritten) > 50:
                return rewritten
        except Exception as exc:
            logger.warning("Data injection failed: %s", exc)

        return None

    def _emergency_fallback(self, language: str, agent_category: str) -> EnforcedResponse:
        """Generate emergency response when agent returned completely empty."""
        from agents.error_recovery import FALLBACK_CONTACTS

        fallback_map = FALLBACK_CONTACTS.get(agent_category, FALLBACK_CONTACTS["scheme"])
        text = fallback_map.get(language, fallback_map["ml"])

        if language == "ml":
            text = "ക്ഷമിക്കണം, ഒരു സാങ്കേതിക പിശക് സംഭവിച്ചു. എന്നാൽ ഇനി പറയുന്ന വഴികളിലൂടെ നിങ്ങൾക്ക് സഹായം ലഭിക്കും:\n\n" + text
        else:
            text = "A technical issue occurred, but here are the ways you can get help:\n\n" + text

        return EnforcedResponse(
            text=text,
            was_modified=True,
            quality_report=QualityReport(quality_score=0.0, issues=["Empty response — emergency fallback used"]),
            modifications_made=["Emergency fallback generated for empty response"],
        )
