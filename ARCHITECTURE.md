# ARCHITECTURE.md — The Research Desk

## 1. System Architecture

```mermaid
flowchart TD
    UI["React 18 + Vite Frontend"] -->|HTTP/JSON| API["FastAPI Backend (/health, /api/v1/research)"]
    API --> Orch["LangGraph StateGraph (ResearchGraphState)"]

    Orch --> MarketAgent["Market Data Agent"]
    Orch --> NewsAgent["News & Sentiment Agent"]
    Orch --> FundAgent["Fundamental Research Agent"]
    Orch --> MacroAgent["Macroeconomic Agent"]
    Orch --> MLAgent["ML Prediction Agent"]

    MarketAgent --> MarketProv["Market Provider (yfinance / demo)"]
    FundAgent --> FundProv["Fundamentals Provider (yfinance / demo)"]
    NewsAgent --> NewsProv["News Provider (GDELT / RSS / demo)"]
    MacroAgent --> MacroProv["Macro Provider (World Bank / demo)"]
    MLAgent --> MLPipe["ML Pipeline (scikit-learn / joblib)"]

    NewsAgent --> LLM["LLMClient (Mock / Gemini / OpenRouter)"]
```

## 2. Implemented Layers
1. **Frontend (`frontend/`):** React 18 + Vite shell with ticker/exchange/period form, `/health` status badge, and agent execution summary cards.
2. **Backend API (`backend/app/main.py`):** Exposes `GET /health` and `POST /api/v1/research`.
3. **Data Providers (`backend/app/providers/`):** Independent modules for Market (`yfinance`), News (`GDELT` + `RSS`), Fundamentals (`yfinance`), and Macro (`World Bank API`), each with deterministic demo fixtures, timeouts, and explicit `DataFreshness` labels.
4. **Specialist Agents (`backend/app/agents/`):** 5 agents producing `AgentFinding` outputs (`Market Data Agent`, `News & Sentiment Agent`, `Fundamental Research Agent`, `Macroeconomic Agent`, `ML Prediction Agent`).
5. **LangGraph Orchestration (`backend/app/graph/workflow.py`):** `init_research` → parallel fan-out to all 5 specialist agents → `aggregate_results`. Supports feature flags (`ENABLE_FUNDAMENTAL_AGENT`, `ENABLE_MACRO_AGENT`, `ENABLE_ML_MODEL`) and isolates per-agent failures.
6. **ML Pipeline (`backend/app/ml/`):** 5-trading-day forward-return 3-class classifier (`BULLISH` > +1%, `BEARISH` < -1%, `NEUTRAL` between -1% and +1%) with chronological purged splits and `joblib` persistence in `backend/models/`.
7. **LLM Abstraction (`backend/app/services/llm.py`):** Supports `mock`, `gemini`, and `openrouter` with Pydantic validation, bounded retries, and automatic fallback to `mock` when API keys are absent.

## 3. Unimplemented / Deferred Components
- Deterministic Reliability Score calculation (`ReliabilityBreakdown` schema exists, but scoring logic is not wired).
- SQLite database persistence / report retrieval endpoints.
- Final Synthesis Agent memo generation.
- PDF export, watchlists, peer comparison, and risk alerts.
