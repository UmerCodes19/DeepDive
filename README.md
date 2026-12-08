# DeepDive — Grounded Research Synthesis

**An AI-powered research assistant that combines academic literature and real-time web search to stream cited, cross-checked reports.**

FastAPI &middot; Next.js 16 &middot; SSE Streaming &middot; Python &middot; TypeScript

---

## Overview

Single-source search rarely gives a complete picture: academic repositories hold peer-reviewed depth that web engines miss, while general web search surfaces recent policy, market, and regulatory updates that haven't reached published papers yet.

DeepDive queries both pools in parallel, extracts claims, checks for cross-source gaps, strips unverified citations, and streams the final report in real time over Server-Sent Events (SSE).

---

## Key Features

- **Dual-Pool Search**: Queries academic literature (**Semantic Scholar** and **arXiv**) alongside general web search (**Tavily** and **Serper**).
- **Iterative Gap-Checking & Citation Safety**: Plans sub-questions, dynamically queues follow-up searches within a hard cap, and runs `sanitize_citations` so only sources that were actually fetched and read can be cited.
- **Real-Time SSE Streaming**: Streams planning, search progress, source summaries, and report chunks to the UI as they happen.
- **Web Compliance & Rate Limiting**: Enforces asynchronous `robots.txt` checks (`RobotsChecker`) and a per-domain token-bucket rate limiter (`DomainRateLimiter`, minimum 1.0s spacing per domain).
- **Offline Demo Mode**: Ships with `DEMO_MODE=true` enabled by default in `.env.example` for testing the UI and export flow without external API keys.
- **Flexible LLM Support**: Works with **Google Gemini**, **OpenAI**, or local models via **Ollama** (with automatic retry-with-reprompt fallback for structured outputs).

### Depth Levels & Search Budgets

| Depth Level | Max Searches | Tradeoff |
| :--- | :--- | :--- |
| **Quick** | **3** | Fast overview with minimal LLM calls and low token usage |
| **Standard** | **8** | Default balanced mode with cross-source analysis and conflict checks |
| **Deep** | **15** | Exhaustive gap-chasing and fact extraction (hard backend cap: 15) |

---

## Architecture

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
│   ├── src/
│   │   ├── app/                       # Next.js App Router pages and styles
│   │   └── components/                # LandingPage, ThinkingTimeline, ReportView, SourceLibrary
│   └── package.json
└── .env.example                       # Reference environment variables
```

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, FastAPI, Uvicorn, `sse-starlette`, Pydantic, `httpx` |
| **Frontend** | Next.js 16, React 19, TypeScript, Tailwind CSS v4 |
| **AI & Search** | `google-genai`, `openai`, Ollama, Semantic Scholar, arXiv, Tavily, Serper |
| **Parsing & Testing** | `pypdf`, `pdfplumber`, `beautifulsoup4`, `lxml`, `pytest`, `pytest-asyncio` |

---

## Getting Started

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
```

Configure environment variables using `.env.example` at the repository root as your reference:
- `DEMO_MODE=true` is enabled by default for offline UI testing.
- When `DEMO_MODE=false`, provide `GEMINI_API_KEY` (or `OPENAI_API_KEY`) and at least one search key (`TAVILY_API_KEY` or `SERPER_API_KEY`).

Start the API server (runs at `http://localhost:8000`):

```bash
python -m app.main
```

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000` in your browser.

### 3. Running with Local Models (Ollama)

1. Start Ollama and pull a model (Llama 3.1 recommended):
   ```bash
   ollama serve
   ollama pull llama3.1
   ```
2. Set in `backend/.env`:
   ```env
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=llama3.1
   ```

---

## API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/research/stream` | Starts a research run and streams SSE events (`plan`, `search_start`, `citation_registered`, `source_summary`, `report_chunk`) |
| `GET` | `/api/research/{run_id}/export` | Exports a completed research run |

---

## Testing

Run the backend test suite from `backend/`:

```bash
pytest
```
