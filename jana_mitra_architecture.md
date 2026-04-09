# Jana Mitra — System Architecture & Internals

This document provides a deep, comprehensive overview of the **Jana Mitra** backend architecture. It outlines how the system processes natural language (and voice), conducts cognitive reasoning, manages memory, dynamically retrieves official data, and delegates tasks to specialized agents.

---

## 1. High-Level Flow
When a user interacts with Jana Mitra (via text or voice), the payload follows this execution path:
1. **API Gateway (`main.py`)**: Receives the request via FastAPI.
2. **Audio Processing (`voice/stt.py`)**: If the payload contains audio, it is instantly transcribed using Sarvam AI's Speech-to-Text.
3. **Intent Distillation (`intent_distiller.py`)**: The user's query and active memory are processed in a single high-speed pass to extract **profile signals** (BPL, occupation, etc.), primary intent, and optimized knowledge probe queries.
4. **Knowledge Probe / Hybrid RAG (`smart_retrieval.py`)**: The system executes a semantic search combined with **Hard/Soft profile filtering** (e.g., rejecting APL schemes for BPL users) and confidence-weighted retrieval.
5. **Counselor Generation**: The designated specialist agent (Scheme, SME, or Grievance) synthesizes the context and retrieval data to generate an empathetic, actionable response.
6. **Memory Write-Back**: The agent appends a `<memory_write>` JSON block that is intercepted by the Orchestrator to update the user's short-term and episodic memory layers dynamically.
7. **Audio Synthesis (`voice/tts.py`)**: The final response is converted back to voice via Sarvam AI.

---

## 2. Core Modules & Components

### 2.1 The Orchestrator (`agents/orchestrator.py`)
The Orchestrator acts as the "Central Nervous System." It does not directly answer questions. Instead, it coordinates the pipeline: calling STT, querying the Memory Manager, hitting the Reasoning Engine, and then strictly passing the baton to down-level Specialist Agents.

### 2.2 Intent Distiller (`agents/prompt_intelligence/intent_distiller.py`)
The Intent Distiller replaces the legacy CRE. It is an extremely fast, signal-extraction layer designed to "understand the citizen's life" before any knowledge is retrieved. 
It extracts a structured JSON payload containing:
*   **Profile Signals**: Occupation (farmer, artisan, student), eligibility status (BPL/APL), gender, age, and geography.
*   **Primary Intent**: `scheme_discovery`, `grievance_filing`, `sme_guidance`, `navigation`, or `application_status`.
*   **Knowledge Probe Query**: An optimized, English-expanded semantic query specifically designed for vector lookup.

### 2.3 Knowledge Probe (Hybrid RAG) (`tools/smart_retrieval.py`)
The retrieval system is no longer just a vector search. It is a **context-aware probe** that applies metadata-driven logic to the results:
*   **Hard Filtering**: Schemes that explicitly require BPL status are hidden if the user is identified as APL.
*   **Soft Scoring**: Schemes for women or specific castes are boosted in the result list if they match the user's profile.
*   **Confidence Weights**: Tier 1 results are penalized based on `last_verified` metadata, triggering Tier 2 (Registry Scrape) for fresher data if needed.

### 2.3 Specialist Agents (The Counselors)
These agents generate the final output the user sees. They are explicitly prompted to act as elite, empathetic human advisors rather than rigid form-filling bots.
*   **`SchemeAgent`**: Advises citizens on complex welfare state + central overlaps. Gracefully handles missing eligibility data without interrogating the user.
*   **`SMEAgent`**: An elite business advisor for Kerala entrepreneurs. It natively understands UDYAM, GST thresholds, MUDRA loans, and dynamically branches its advice based on scale.
*   **`GrievanceAgent`**: Formulates formal complaints and extracts structured fields for Right to Information (RTI) document generation.

### 2.4 Four-Tier Smart Retrieval System (`tools/smart_retrieval.py`)
The RAG (Retrieval-Augmented Generation) system ensures the LLM never hallucinates schemes. If tier 1 fails, it escalates to tier 2, all the way to tier 4.
*   **Tier 1 (Qdrant Local)**: Checks the local standalone Qdrant vector database (`all-MiniLM-L6-v2`) for previously scraped knowledge.
*   **Tier 2 (Registry Scrape)**: Looks up hardcoded keywords in the government registry (`govt_sources.py`) and scrapes the targeted URLs live.
*   **Tier 3 (Web Intelligence)**: Asks the LLM to guess the scheme's official name, searches `myscheme.gov.in`, applies Kerala fallbacks (`kerala.gov.in`), and executes a targeted `.gov.in` DuckDuckGo web search.
*   **Tier 4 (Autonomous Discovery)**: A ReAct (Reason+Act) Loop that spawns a sub-agent to iteratively surf the web (PIB, Ministry releases) for 10-30 seconds to hunt down the answer.

*(Note: Data retrieved in Tiers 2-4 is automatically permanently embedded back into Qdrant for immediate Tier 1 access in the future).*

### 2.5 Cognitive Memory System (`memory/memory_manager.py`)
*   **Short-Term Memory (STM)**: Sliding window of recent turns.
*   **Long-Term Memory (LTM)**: Core user profile anchors (e.g., "User is a 60-year-old BPL widow").
*   **Episodic Memory**: Every conversation summary is vectorized into Qdrant. Before predicting the next turn, the system vectors-searches past conversations to detect patterns (e.g., "User already tried applying for MUDRA 3 weeks ago and was rejected for lack of GST").

### 2.6 Background Discovery Scheduler (`agents/background_discovery.py`)
Pulls the latest government schemes asynchronously using APScheduler (running daily/weekly tasks) to scrape ministries and `myscheme.gov.in`, ensuring the vectorized `jana_mitra` memory index is never stale.

---

## 3. Technology Stack
*   **Framework**: FastAPI (Async Python)
*   **Framework**: FastAPI (Async Python)
*   **LLM Providers**: Groq (Llama-3.3-70b/8b) + Google Gemini (`gemini-2.0-flash`)
*   **Vector Database**: Qdrant (Local Python bindings)
*   **Embeddings**: `sentence-transformers` (`all-MiniLM-L6-v2`)
*   **Voice STT/TTS**: Sarvam AI
*   **Web Scraping**: `httpx`, `BeautifulSoup`
