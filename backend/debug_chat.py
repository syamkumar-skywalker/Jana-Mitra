import asyncio
import os
import sys

sys.path.append(os.path.dirname(__file__))

from models.request_models import ChatRequest
from agents.orchestrator import Orchestrator

async def main():
    orchestrator = Orchestrator()
    
    from models.user_profile import UserProfile
    
    req = ChatRequest(
        message="I am a farmer from Palakkad. I need help getting a tractor for my farm.",
        user_profile=UserProfile(
            phone="9876543210",
            gender="male",
            occupation="farmer",
            district="Palakkad",
            is_bpl=True
        ),
        conversation_history=[],
        language="en"
    )
    
    print("Testing orchestrator trace on Palakkad farmer query...")
    res = await orchestrator.handle_chat(req)
    print("\n\n=== RESPONSE TEXT ===")
    print(res.response_text)
    print("\n=== AGENT USED ===")
    print(res.agent_used)
    print("=== TIER USED ===")
    print(res.retrieval_tier_used)
    print("=== SCHEMES FOUND ===")
    for s in res.schemes_found:
        print(f"- {s.name_english}: {s.benefit}")
    
    # Check if memory write worked (private check)
    print("\n[V2 Internal] Checking if profile signals were likely extracted...")
    # Since we can't easily see the distiller output here without adding prints to orchestrator,
    # we just judge by the response quality and any logs from the background process.

if __name__ == "__main__":
    asyncio.run(main())
