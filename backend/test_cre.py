import asyncio
import os
import sys

# Add current dir to path to find config and agents
sys.path.append(os.path.dirname(__file__))

from agents.prompt_intelligence.reasoning_engine import ReasoningEngine

async def test():
    engine = ReasoningEngine()
    
    # Test 1: Simulating an already exhausted conversation history
    payload_exhausted = {
        "current_input": "I don't know my exact revenue.",
        "short_term_context": "System: What is your exact revenue?\nUser: I'm not sure.\nSystem: To proceed, I must know your exact revenue or bracket. Please provide an estimate.\nUser: I don't know my exact revenue.",
        "long_term_context": ""
    }
    
    print("Testing exhausted conversation...")
    res1 = engine.analyze_user_input(payload_exhausted, "en")
    if res1:
        print(f"Questions asked: {len(res1.clarification_questions)}")
        print(f"Refined Prompt Generated: {res1.refined_prompt[:100]}...")
    
    # Test 2: Simulating negative response
    payload_negative = {
        "current_input": "No, I don't want to provide my phone number.",
        "short_term_context": "System: Can you share your phone number so I can contact you?\nUser: No, I don't want to provide my phone number.",
        "long_term_context": ""
    }
    
    print("\nTesting negative response...")
    res2 = engine.analyze_user_input(payload_negative, "en")
    if res2:
        print(f"Questions asked: {len(res2.clarification_questions)}")
        print(f"Refined Prompt Generated: {res2.refined_prompt[:100]}...")

if __name__ == "__main__":
    asyncio.run(test())
