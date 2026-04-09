# Jana Mitra - Comprehensive System Architecture & Deep Dive

This document provides an exhaustive, in-depth look at the architecture, design patterns, and internal workflows of the **Jana Mitra** AI ecosystem. It covers the frontend application, the backend FastAPI server, the 4-tier RAG (Retrieval-Augmented Generation) pipeline, the intelligent orchestration layer, and the background discovery mechanisms.

---

## 1. System Overview

**Jana Mitra** is a highly specialized, bilingual (Malayalam and English) AI assistant designed specifically for citizens and entrepreneurs in Kerala. Its primary mission is to bridge the digital divide by providing accurate, actionable information regarding government schemes, MSME compliance, and grievance redressal mechanisms (like RTI).

### Core Philosophies
1. **Zero "I don't know" Policy**: The system employs a cascading 4-tier retrieval mechanism. Before the AI admits ignorance, it actively scrapes the live internet and deploys autonomous research agents to find the answer.
2. **On-Premise / Local-First Dependency**: The vector database (Qdrant) and embedding models (`all-MiniLM-L6-v2`) run entirely locally without requiring massive Docker deployments or C++ compilers.
3. **Accessibility-First UI**: The frontend features dual Apple-grade aesthetic themes, but strictly incorporates deep accessibility features (High Contrast, Large Targets, Reduced Motion) for elderly users.
4. **Bilingual Proactivity**: Answers are primarily generated in conversational Malayalam, but adapt to English on the fly. The AI is instructed to always provide *actionable next steps* rather than theoretical summaries.

---

## 2. Frontend Architecture (Next.js & React)

The frontend is a modern Next.js application designed to feel like a native mobile app.

### 2.1 State & Theme Management
The visual core is controlled by the `ThemeContext` API, which manages global preferences:
- `appLanguage`: Toggles the AI's response language between `ml` (Malayalam) and `en` (English).
- `theme`: Dual aesthetic engine. Defaults to `kerala` (a blend of Apple's glassmorphism and Kerala's cultural colors), but can switch to `betelgeuse` (pure monochrome Apple design).
- `mode`: Light/Dark mode.
- `fontScale`: Real-time CSS scaling for elderly users.
- `highContrast`, `reducedMotion`, `largeTargets`: Accessibility toggles mapped dynamically to CSS variables.

### 2.2 Core Components
- **`ChatApp (page.js)`**: The main application interface. It handles message state, UI rendering (Welcome Screen vs. Chat History), and triggers the backend API.
- **`SettingsDrawer.js`**: A highly interactive slide-out pane where users manipulate the `ThemeContext`. Actions here instantly rerender the main CSS variables.
- **`ChatInput.js`**: Handles both text input and Voice input. Voice utilizes the native browser `MediaRecorder` API to capture audio, encode it in Base64 `wav` format, and send it directly to the backend payload.
- **`MessageBubble.js`**: Renders Markdown AI responses and displays citations. It maps the `tier_used` to visual indicators (e.g., showing if a response combined Tier 2 Scraped data).

---

## 3. Backend Architecture (FastAPI)

The backend is built in Python using FastAPI, leveraging asynchronous programming to handle intense web-scraping and LLM generation concurrently.

### 3.1 Orchestration Layer (`orchestrator.py`)
The Orchestrator is the central brain of the backend. Every POST request to `/api/chat` passes through here.

**Workflow Workflow:**
1. **Audio Interception (STT)**: If the payload contains `audio_base64`, the orchestrator immediately sends it to **Sarvam AI** for Speech-to-Text conversion.
2. **Intent Distillation**: The orchestrator calls the `IntentDistiller` to extract **profile signals** (BPL, occupation, district) and an optimized **Knowledge Probe query** in one pass.
3. **Agent Dispatch**: Based on distilled signals, the query, profile, and history are dispatched to the respective Agent (`SchemeAgent`, `SMEAgent`, or `GrievanceAgent`).
4. **Knowledge Probe (Hybrid RAG)**: The agent calls `smart_retrieve()`, which uses distilled profile signals to apply **hard filters** (e.g., eligibility) and **soft boosts** (e.g., gender/caste targeting) to retrieval results.
5. **Memory Write-Back**: Once the agent generates a response, the orchestrator parses the `<memory_write>` JSON block to update user state dynamically.
6. **Voice Generation (TTS)**: The final text is synthesized back into lifelike audio via Sarvam AI.

### 3.2 The Agent Pipeline
Agents are specialized wrappers around the LLM (`gemini-2.0-flash` or Groq `llama-3.3-70b-versatile` fallback).

- **`SchemeAgent`**: An expert counselor that helps citizens stack State and Central schemes for maximum benefit.
- **`SMEAgent`**: A pragmatic business mentor for Kerala entrepreneurs, natively handling MUDRA, PMEGP, and exact industrial compliance.
- **`GrievanceAgent`**: Formulates formal complaints and extracts fields for RTI document generation.

**Dynamic Prompting:** Each agent intercepts the `language` parameter. If English is selected, the agent executes `string.replace()` on its core system prompt, fundamentally rewriting the model's constraints just before generation to force the output language gracefully.

---

## 4. The 4-Tier Smart Retrieval System (RAG)

This is the crown jewel of Jana Mitra (`tools/smart_retrieval.py`). It implements a cascading fallback to guarantee an answer.

### Tier 1: Qdrant Local Vector Search (The Knowledge Probe)
1. **Expansion**: The Intent Distiller generates a robust English-expanded query specifically for the Knowledge Probe.
2. **Embedding**: The text is embedded using `all-MiniLM-L6-v2` running natively on CPU.
3. **Hybrid Filtering**: Qdrant performs a similarity search, but results are dynamically gated:
    - **Hard Filters**: Metadata such as `bpl_required` or `district` must match the user's distilled profile.
    - **Soft Scoring**: Similarity scores are boosted based on `gender` or `caste` metadata to prioritize targeted benefits.
4. **Confidence Check**: If the similarity score (post-boosts) is `≥ 0.75`, the system returns the chunked text and stops immediately. Tier 1 also implements **Confidence Decay** based on the `last_verified` metadata field.

### Tier 2: Registry Source Scraping
If Tier 1 fails, the system cross-references the expanded keywords against `config/govt_sources.py` (a curated registry of 100+ government portals).
1. If a keyword matches (e.g., "MSME loan" -> `mudra.org.in`), the system spins up `tools/web_scraper.py`.
2. Utilizing BeautifulSoup and HTTPX with rotating stealth headers, the backend scrapes the live website right then and there.
3. **Self-Healing**: The newly scraped text is instantly chunked, embedded, and saved directly into the Qdrant database so that subsequent users asking the same question will trigger a Tier 1 hit (Latency: ~4s - 10s).

### Tier 3: Smart Web Intelligence
If the registry has no matches, the system attempts targeted surgical scrapes:
- **3A**: Gemini deduces the "official name" and "likely URL" of the scheme based on context clues.
- **3B**: The system scrapes `myscheme.gov.in/search/{deduced-name}`.
- **3C**: The system falls back to Kerala-specific portals (`lsgkerala.gov.in`, `sjd.kerala.gov.in`).
- **3D**: The system performs a live DuckDuckGo HTML search for `{scheme_name} site:gov.in`, parsing the DOM to extract up to 3 official `.gov.in` URLs, and scraping them dynamically.

### Tier 4: Autonomous Discovery Agent
If the internet yields nothing obvious, the `AutonomousDiscoveryAgent` is unleashed.
1. Implements a ReAct (Reason + Act) loop pattern.
2. The agent independently reasons: "I couldn't find this scheme. I should search PIB press releases from December 2023."
3. It tools a web search, parses the result, evaluates if it found the answer, and recursively tries new queries up to 6 times.
4. Extremely slow (10-30s), but highly effective for obscure or hyper-recent government announcements.

---

## 5. Background Jobs (APscheduler)

To ensure the knowledge base never goes stale, `main.py` initializes an `APScheduler` loop running in the background.

- **Daily Scraper (`2:00 AM IST`)**: Re-crawls the top 10 most dynamically updated government portals (e.g., `myscheme.gov.in`, `kudumbashree.org`), diffing the content and updating Qdrant embeddings if changes are detected.
- **Weekly Ministry Scan (`Sunday 3:00 AM IST`)**: Deep-crawls Press Information Bureau (PIB) and Kerala PRD websites to catch completely new scheme announcements before users even ask about them.

---

## 6. Resilience & Fallback Engineering

Jana Mitra is designed to run in highly unreliable environments:
- **LLM Fallback**: If `google-generativeai` throws a `404` or rate-limit `429`, the system instantly routes the prompt matrix to a `Groq` API client running `llama-3.3-70b-versatile`.
- **Database Lock Collision**: Operations interacting with Qdrant are serialized utilizing a module-level singleton `_get_vector_store()`, ensuring health-check polls don't crash file descriptors.
- **Scraper Timeouts**: The web scraper implements strict timeouts (15s). If a Kerala government site is down, it fails gracefully and falls down to the next RAG Tier instead of hanging the entire backend thread.

---

## Conclusion

The architecture of Jana Mitra represents a paradigm shift from traditional "wrapper" AI bots. Through its usage of a **Self-Healing Knowledge Base** (Tier 2/3), an **Orchestration layer** handling complex voice operations, and an **Autonomous Agent fallback** for difficult reasoning, the system guarantees accurate, localized, and contextually profound governance assistance.
