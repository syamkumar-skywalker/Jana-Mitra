# Jana Mitra — Demo Mode Setup Guide (Zero API Keys)

This guide walks you through perfectly running the Jana Mitra full-stack application strictly in **Demo Mode**, bypassing all real LLM networks so you don't need legitimate API keys.

---

### Why the previous errors happened:
When you originally copied `.env.example` to `.env`, the value was `GEMINI_API_KEY=your_gemini_api_key_here`. 
The backend system checks if that key is "empty". Because the string "your_gemini_api_key_here" is text, the backend thought you provided a *real* key and tried to contact Google! Google rejected the fake key with a 400 error, and the system threw that "ക്ഷമിക്കണം, ഇപ്പോൾ ഈ വിഷയത്തിൽ വിവരങ്ങൾ..." fallback text.

We have now completely emptied those values so the backend accurately knows it's in Demo Mode.

---

### Step 1: Ensure `.env` is properly wiped of fake keys
I have already done this step strictly for you, but for reference, your `backend/.env` file now looks like this:
```env
GEMINI_API_KEY=
GROQ_API_KEY=
SARVAM_API_KEY=
```
*(By leaving them totally blank after the `=`, the orchestrator successfully skips Google and activates the offline demo override.)*

### Step 2: Restart the Backend Server
Because the `.env` file just changed, the backend server that is currently running in your terminal doesn't see the new configuration yet. 

1. Open your VS Code terminal running the backend: `.\venv\Scripts\python -m uvicorn main:app --port 8000`
2. Press **`Ctrl + C`** to kill the active server.
3. Start it again:
   ```powershell
   .\venv\Scripts\python -m uvicorn main:app --port 8000
   ```
4. You will see a golden log pop up in your terminal immediately:
   `WARNING | DEMO MODE ENABLED: No GEMINI_API_KEY found. Orchestrator will return mock responses.`

### Step 3: Run the Frontend
1. Keep the frontend running on `http://localhost:3000` 
2. Refresh the browser page.
3. Type anything into the chat (e.g. "My eligible pensions").

**The Result:** 
The frontend will show the golden typing indicator for 1.5 seconds, then gracefully simulate the rich markdown response, complete with bold formatting, a scheme table layout, and external source document links — no real API keys needed!
