"""
Contextual Reasoning Engine (CRE) - Dynamic Schema Generator
============================================================
Provides constraints and instructions for the CRE to abandon fixed mapping fields
and construct arbitrary structural dicts that perfectly align with immediate intent.
"""

class DynamicSchemaGenerator:
    @staticmethod
    def get_instructions() -> str:
        return """
Instead of relying on a hardcoded schema (like blindly asking for "business_type" when a user asks about a generic driver's license), 
you must generate a dynamic JSON structural layout perfectly tailored to the user's implicit intent.

For example, if the user asks about expanding an MSME:
"dynamic_schema": { "business": {"sector": "string", "vintage": "string"}, "financials": {"revenue": "string"} }

If the user asks about filing a complaint against an officer:
"dynamic_schema": { "grievance": {"type": "string", "target_authority": "string"}, "incident_context": {"urgency": "string"} }

Once you have defined the "dynamic_schema", you must instantly map any explicitly stated or implicitly inferred 
context variables into the corresponding "extracted_data" payload reflecting the exact hierarchy you just invented.
DO NOT invent empty fields in your schema just to force a clarification question. If data is unknown, omit it from the schema entirely.
"""
