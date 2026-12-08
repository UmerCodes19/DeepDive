<div align="center">
  <h1>🔬 DeepDive — Grounded Research Synthesis</h1>

  **An AI-powered research assistant that combines academic literature and real-time web search to stream cited, cross-checked reports.**

  ![FastAPI](https://img.shields.io/badge/FastAPI-Backend-1E3A5F?style=for-the-badge&logo=fastapi&logoColor=white)
  ![Next.js](https://img.shields.io/badge/Next.js-16-0F172A?style=for-the-badge&logo=nextdotjs&logoColor=white)
  ![SSE](https://img.shields.io/badge/Streaming-SSE-B45309?style=for-the-badge)
  ![Ollama](https://img.shields.io/badge/Ollama-Local_LLM-334155?style=for-the-badge&logo=ollama&logoColor=white)

  <p>
    <a href="#-what-is-deepdive">Overview</a> &bull;
    <a href="#-core-pillars--features">Features</a> &bull;
    <a href="#%EF%B8%8F-architecture--tech-stack">Architecture</a> &bull;
    <a href="#-getting-started">Getting Started</a> &bull;
    <a href="#-testing">Testing</a>
  </p>
</div>

---

## 📖 What is DeepDive?

Single-source search rarely gives a complete picture: academic papers hold peer-reviewed rigor that general search engines miss, while web search surfaces recent policy, market, and regulatory updates that haven't reached published journals yet.

**DeepDive** queries both pools in parallel, extracts claims, checks for cross-source gaps, strips unverified citations, and streams a cited report in real time over Server-Sent Events (SSE).

---

## ✨ Core Pillars & Features

### 1. Dual-Pool Search (Academic + Web)
- **Academic Literature:** Queries **Semantic Scholar** and **arXiv** for peer-reviewed papers, authors, and venues.
- **General Web Search:** Queries **Tavily** and **Serper** for real-time developments, announcements, and policy updates.

### 2. Configurable Depth Budgets
DeepDive enforces a server-side search budget per research request (hard cap: 15):

| Depth Level | Max Searches | Tradeoff |
| :--- | :--- | :--- |
| **Quick** | **3** | Fast overview with minimal LLM calls and low token usage |
| **Standard** | **8** | Default balanced mode with cross-source analysis and conflict checks |
| **Deep** | **15** | Exhaustive gap-chasing and fact extraction |

### 3. Citation Safety & Web Compliance
- **Citation Sanitization:** `sanitize_citations` strips references to any source that was not actually fetched and read.
- **`robots.txt` Compliance:** `RobotsChecker` checks every retrieved URL asynchronously and skips disallowed paths.
- **Per-Domain Rate Limiter:** `DomainRateLimiter` enforces a minimum `1.0s` token-bucket interval per domain.

### 4. Flexible LLM & Offline Demo Mode
- **Cloud or Local:** Works with **Google Gemini**, **OpenAI**, or local models via **Ollama** (with automatic retry-with-reprompt fallback for structured outputs).
- **Offline Demo Mode:** `DEMO_MODE=true` is enabled by default in `.env.example` so you can test the full UI and export flow without API keys.

---

## 🏗️ Architecture & Tech Stack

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

### Tech Stack
- **Backend:** Python, FastAPI, Uvicorn, `sse-starlette`, Pydantic, `httpx`
- **Frontend:** Next.js 16, React 19, TypeScript, Tailwind CSS v4
- **AI & Search:** `google-genai`, `openai`, Ollama, Semantic Scholar, arXiv, Tavily, Serper
- **Parsing & Testing:** `pypdf`, `pdfplumber`, `beautifulsoup4`, `lxml`, `pytest`, `pytest-asyncio`

### Project Structure
```text
DeepDive/
├── backend/
│   ├── app/
│   │   ├── config.py                  # Pydantic settings and depth budgets
│   │   ├── main.py                    # FastAPI app, SSE stream, and export endpoints
│   │   ├── schemas/research.py        # Request/response schemas
│   │   └── services/
│   │       ├── research_engine.py     # Core research loop and sanitize_citations
│   │       ├── search_service.py      # Academic & web search clients
│   │       ├── document_service.py    # robots.txt checker, rate limiter, PDF parsing
│   │       └── llm_service.py         # Gemini, OpenAI, and Ollama adapters
│   ├── tests/test_research.py         # Pytest unit tests
│   └── requirements.txt
├── frontend/
│   ├── src/app/                       # Next.js App Router pages and styles
│   ├── src/components/                # LandingPage, ThinkingTimeline, ReportView, SourceLibrary
│   └── package.json
└── .env.example
```

---

## 🚀 Getting Started

### 1. Backend (FastAPI)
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
Runs at `http://localhost:8000`. Configure environment variables using [.env.example](.env.example) (`DEMO_MODE=true` works out of the box; set `GEMINI_API_KEY` or `OPENAI_API_KEY` plus `TAVILY_API_KEY` or `SERPER_API_KEY` for live search).

### 2. Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 3. Local Models (Ollama)
```bash
ollama serve
ollama pull llama3.1
```
Set `LLM_PROVIDER=ollama`, `OLLAMA_BASE_URL=http://localhost:11434`, and `OLLAMA_MODEL=llama3.1` in `backend/.env`.

---

## 🧪 Testing

```bash
cd backend
pytest
```
