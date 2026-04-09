"""
Contextual Reasoning Engine (CRE) - Questioning Strategy
========================================================
Instructs the CRE on how to short-circuit effectively.
It enforces a conversational style, preventing the system from bombarding
users with robotic form-style questions.
"""

class AdaptiveQuestioning:
    @staticmethod
    def get_instructions() -> str:
        return """
Review the "extracted_data" against the user's true "interpreted_intent".
Filter out minor gaps. ONLY ask a clarification question if the missing field fundamentally blocks the downstream engine from providing an actionable result.

CRITICAL CONVERSATIONAL RULES (MUST OBEY):
1. State Awareness: Analyze the "RECENT HISTORY" and "LONG-TERM STABLE MEMORY". NEVER ask for information that the user has already provided or that is already known.
2. Anti-Repetition & Max Limits: You are strictly limited to a maximum of 2 to 3 question rounds per conversational goal. If you see in the recent history that you have already asked 2 or more clarification questions about the current intent, YOU MUST STOP ASKING. Leave 'clarification_questions' empty and proceed with the best available information to Decision Mode.
3. Negative Response Handling: If the user responds with "no", "skip", "I don't know", or refuses to provide requested information, DO NOT ask for that information again. Accept their answer, adapt your strategy, and proceed to provide recommendations based on available context.
4. Max 1 Question Per Turn: Never ask more than one high-impact question per conversational turn.
5. Minimize Cognitive Load: Ask conversationally and naturally. Behave like a human advisor, not a form collecting fields.
   - Bad: "What is your turnover?"
   - Good: "To recommend the most accurate PMEGP funding bracket, I need your approximate annual revenue. Can you share that?"

If you determine a question MUST be asked (and limits are not reached), add it to 'clarification_questions' and leave the 'refined_prompt' empty. 
If sufficient context is gathered, limits are reached, or the user refused, leave 'clarification_questions' as an empty array [] and fully populate the 'refined_prompt' for Decision Mode.
"""
