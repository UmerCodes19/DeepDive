<div align="center">
  <h1>DeepDive</h1>

  **Grounded research synthesis — pairing academic paper search with live web results to stream cited, cross-checked reports.**

  ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-1E3A5F?style=for-the-badge&logo=fastapi&logoColor=white)
  ![Next.js](https://img.shields.io/badge/Next.js-16-0F172A?style=for-the-badge&logo=nextdotjs&logoColor=white)
  ![SSE](https://img.shields.io/badge/Streaming-SSE-B45309?style=for-the-badge)
  ![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-334155?style=for-the-badge&logo=ollama&logoColor=white)

  <p>
    <a href="#why-dual-pool-search">Dual-Pool Search</a> &bull;
    <a href="#search-budgets--compliance">Budgets &amp; Safety</a> &bull;
    <a href="#synthesis-pipeline">Pipeline</a> &bull;
    <a href="#running-locally">Setup</a> &bull;
    <a href="#verification">Tests</a>
  </p>
</div>

---

## Why Dual-Pool Search?

<div align="center">
  <img src="docs/assets/deepdive-preview.png" alt="DeepDive Preview" width="800" />
</div>

1. **Academic Literature (Semantic Scholar & arXiv):** Surfaces peer-reviewed studies, empirical details, authors, and venues that general web engines miss.
2. **Real-Time Web Search (Tavily & Serper):** Captures policy shifts, market updates, and recent developments that haven't cleared peer-review pipelines yet.

DeepDive queries both pools in parallel, extracts claims, checks for gaps, and streams a cited report in real time over Server-Sent Events (SSE).

---

## Search Budgets & Compliance

### Depth Levels
Every request enforces a server-side search budget (hard cap: 15):

| Depth Level | Max Searches | Tradeoff |
| :--- | :--- | :--- |
| **Quick** | **3** | Swift overview with minimal LLM calls and low token usage |
| **Standard** | **8** | Default balanced mode with cross-source analysis and conflict checks |
| **Deep** | **15** | Exhaustive gap-chasing and fact extraction |

### Guardrails
- **Citation Sanitization:** `sanitize_citations` strips any citation referencing a source that was not actually fetched and read.
- **`robots.txt` Compliance:** `RobotsChecker` checks every retrieved URL asynchronously and skips disallowed paths.
- **Per-Domain Rate Limiter:** `DomainRateLimiter` enforces a `1.0s` minimum token-bucket interval per domain.
- **Offline Demo Mode:** `DEMO_MODE=true` is enabled by default in [.env.example](.env.example) for testing the UI and export flow without API keys.

---

## Synthesis Pipeline

```mermaid
flowchart LR
    subgraph Frontend["Frontend (Next.js 16 + React 19)"]
        UI["LandingPage & ThinkingTimeline"]
        Report["ReportView & SourceLibrary"]
    end

    subgraph Backend["Backend (FastAPI + SSE)"]
        API["POST /api/research/stream & GET /export"]
        Engine["research_engine (plan -> search -> extract -> synthesize)"]
        Search["search_service (arXiv, Semantic Scholar, Tavily, Serper)"]
        Docs["document_service (RobotsChecker, RateLimiter, pypdf)"]
        LLM["llm_service (Gemini, OpenAI, Ollama)"]
    end

    UI -->|"ResearchRequest"| API
    API -->|"SSE Events"| UI
    API -->|"Export"| Report
    API --> Engine
    Engine --> Search
    Engine --> Docs
    Engine --> LLM
```

- **Backend:** Python, FastAPI, Uvicorn, `sse-starlette`, Pydantic, `httpx`, `pypdf`, `pdfplumber`, `beautifulsoup4`
- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS v4
- **Models & Search:** `google-genai`, `openai`, Ollama (with retry-with-reprompt fallback), Semantic Scholar, arXiv, Tavily, Serper

---

## Running Locally

### 1. Backend (`backend/`)
```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python -m app.main
```
Runs at `http://localhost:8000`. See [.env.example](.env.example) for `DEMO_MODE`, `GEMINI_API_KEY`, `OPENAI_API_KEY`, `TAVILY_API_KEY`, and `SERPER_API_KEY`.

### 2. Frontend (`frontend/`)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Local Models via Ollama
```bash
ollama serve
ollama pull llama3.1
```
Set `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`, and `OLLAMA_MODEL=llama3.1` in `backend/.env`.

---

## Verification

```bash
cd backend
pytest
```
