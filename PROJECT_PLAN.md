# PROJECT_PLAN.md — The Research Desk

## 1. Delivered Scope
**The Research Desk** is a multi-agent AI investment research and decision-support system built with FastAPI, LangGraph, scikit-learn, and React + Vite.

## 2. Completed Milestones
- **Milestone 0:** Workspace audit, Git initialization, `.gitignore`, `.env.example`, and core documentation.
- **Milestone 1:** Python 3.12 virtual environment, FastAPI skeleton (`/health`, `/api/v1/research`), shared Pydantic schemas, and React 18 + Vite frontend shell.
- **Milestone 2A–2E:** Four independent data providers (Market via `yfinance`, News via `GDELT`/RSS, Fundamentals via `yfinance`, Macro via `World Bank API`) with deterministic offline demo fixtures.
- **Milestone 3:** LLM provider abstraction (`mock`, `gemini`, `openrouter`), 4 specialist agents, and parallel LangGraph `StateGraph` orchestration.
- **Milestone 4:** Classical ML prediction engine (`backend/app/ml/`), chronological purged splits, Majority/LogReg/RandomForest comparison, `joblib` persistence, and `ML Prediction Agent` integration with `AgentStatus.UNAVAILABLE` handling.

## 3. Deferred / Unimplemented Scope
- Deterministic Reliability Score calculation (`0.30S + 0.25F + 0.25C + 0.20A`).
- SQLite report persistence and retrieval endpoints.
- Final Synthesis Agent memo.
- Optional features: peer comparison, PDF export, watchlists, risk alerts.
