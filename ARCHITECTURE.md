# ARCHITECTURE.md — The Research Desk

## 1. High-Level System Architecture

```mermaid
flowchart TD
    UI["React + Vite Dashboard (Recharts)"] -->|HTTP/JSON| API["FastAPI Backend (/api/v1)"]
    API --> Orch["LangGraph Orchestrator (Shared State)"]
    API --> DB["SQLite Persistence"]
    API --> ML["ML Pipeline (scikit-learn / joblib)"]

    Orch --> MarketAgent["Market Data Agent"]
    Orch --> NewsAgent["News & Sentiment Agent"]
    Orch --> FundAgent["Fundamental Research Agent"]
    Orch --> MacroAgent["Macroeconomic Agent"]
    Orch --> SynthAgent["Synthesis Agent"]

    MarketAgent --> MarketProv["Market Provider (yfinance / demo)"]
    FundAgent --> FundProv["Fundamentals Provider (yfinance / demo)"]
    NewsAgent --> NewsProv["News Provider (GDELT / RSS / demo)"]
    MacroAgent --> MacroProv["Macro Provider (World Bank / demo)"]

    NewsAgent --> LLM["LLM Abstraction (Mock / Gemini / OpenRouter)"]
    SynthAgent --> LLM
    Orch --> Rel["Deterministic Reliability Scorer"]
```

## 2. Layer Responsibilities

1. **Frontend (`frontend/`)**:
   - Ticker, exchange (`NSE`, `NASDAQ`, `NYSE`), and analysis period input.
   - Displays price & volume charts (Recharts), agent execution statuses, financial ratios, news sentiment, ML evaluation/prediction, deterministic reliability breakdown, and bullish/bearish research memo.
   - Clearly displays data freshness tags (`live`, `delayed`, `historical`, `sample`) and timestamps.
2. **Backend API (`backend/app/api/`)**:
   - REST endpoints for health, running research, retrieving reports, ML evaluation/prediction, and optional exports.
3. **Data Provider Layer (`backend/app/providers/`)**:
   - Independent of agents. Standardizes outputs, records retrieval timestamps, handles timeouts/rate limits, and never silently substitutes fake data for live failures.
4. **Agent Layer (`backend/app/agents/`)**:
   - 5 specialized agents with Pydantic-validated inputs/outputs. Deterministic Python for all numerical calculations.
5. **Orchestration (`backend/app/graph/`)**:
   - LangGraph `StateGraph` with explicit shared state, conditional execution based on feature flags (`ENABLE_FUNDAMENTAL_AGENT`, `ENABLE_MACRO_AGENT`, `ENABLE_ML_MODEL`), and graceful per-agent error handling.
6. **ML Pipeline (`backend/app/ml/`)**:
   - Independently testable supervised 3-class classification (`Positive`, `Neutral`, `Negative`) on 5-trading-day forward returns.
7. **Reliability Scorer (`backend/app/services/reliability.py`)**:
   - Deterministic `R = 0.30S + 0.25F + 0.25C + 0.20A` calculator.
8. **Database (`backend/app/database/`)**:
   - SQLite storage for research runs and report retrieval.
