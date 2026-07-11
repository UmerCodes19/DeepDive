# DeepDive — Grounded Research Synthesis

DeepDive is an AI-powered editorial research assistant designed to search general web sources and academic literature, extraction of claims, cross-source conflict detection, and stream-synthesis of a final, cited report in real-time.

---

## Why Both General Web and Academic Paper Searches are Needed

1. **Academic Literature (Semantic Scholar & arXiv)**: Academic papers contain peer-reviewed, empirically rigorous, long-form research. General search engines rarely surface original PDFs from research repositories. Without academic search, the model would rely on opinion pieces, press releases, or marketing articles about scientific breakthroughs, missing technical details, authors, and venues.
2. **General Web Search (Tavily & Serper)**: Academic papers can lag by months or years due to peer-review pipelines. General web search provides real-time information, market updates, policy implementations, corporate announcements, and regulatory updates (e.g., current grid status, fresh energy targets) not yet captured in published papers.

By combining both, DeepDive bridges the gap between deep empirical rigor and real-time accuracy.

---

## Depth Levels & Search Cap Tradeoffs

DeepDive enforces a server-side search budget cap based on the selected depth. Every search queries both the Web search client and the Academic client:

| Depth Level | Max Searches (Budget) | Description & Cost Tradeoffs |
| :--- | :--- | :--- |
| **Quick** | **3 searches** | Designed for swift overviews. Uses minimal LLM calls, low token count, and quick execution. Ideal for fast lookups. |
| **Standard** | **8 searches** | The default balanced option. Provides thorough research coverage, performs detailed cross-source analysis, and runs conflict checks. |
| **Deep** | **15 searches** | Deep, unhurried research. Allows the model to chase multiple search gaps and perform exhaustive fact extraction. Increases LLM token usage and search API calls. |

*Note: There is a hard backend cap of 15 queries per research request to prevent excessive API costs.*

---

## Rate-Limiting & Robots.txt Compliance

DeepDive is built with a production-grade safety architecture to respect host web servers:
1. **Robots.txt Parser**: Every website and document URL retrieved by search results passes through an asynchronous robots.txt check. If the path is disallowed by the website owner, DeepDive skips scraping the page.
2. **Per-Domain Rate Limiter**: DeepDive runs a domain-based rate limiter (token bucket). It spaces requests out by a minimum of 1.0 second per domain to prevent triggering rate limits or spamming websites.

---

## Setup & Running the Application

### 1. Backend (FastAPI)
1. Navigate to the backend directory:
   ```bash
   cd backend
   ```
2. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Configure `.env` (refer to `.env.example` at root). By default, `DEMO_MODE=true` is enabled to allow offline testing with mockups. If you disable demo mode, ensure you provide `GEMINI_API_KEY` (or `OPENAI_API_KEY`) and `TAVILY_API_KEY` (or `SERPER_API_KEY`).
5. Run the FastAPI development server:
   ```bash
   python -m app.main
   ```
   *The server runs at http://localhost:8000.*

### 2. Frontend (Next.js)
1. Navigate to the frontend directory:
   ```bash
   cd ../frontend
   ```
2. Install dependencies:
   ```bash
   npm install
   ```
3. Start the Next.js local dev server:
   ```bash
   npm run dev
   ```
   *The browser app opens at http://localhost:3000.*

---

## Running with Local Models (Ollama)

DeepDive supports local LLM reasoning via Ollama. 

### Setup Instructions
1. Install and start Ollama on your system:
   ```bash
   ollama serve
   ```
2. Pull your target model (Llama 3.1 is recommended by default):
   ```bash
   ollama pull llama3.1
   ```
3. Update your `.env` configuration file in `/backend/.env`:
   ```env
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=llama3.1
   ```
4. Note that structured output calls (`plan`, `check_gap`, etc.) utilize an automatic **retry-with-reprompt fallback** in DeepDive to improve structured schema reliability when using local models.
5. Execution speed and report quality will vary heavily depending on your local machine's GPU/hardware specs.

