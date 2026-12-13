# CHANGELOG.md

## [0.1.0]
### Added
- **Milestone 0:** Workspace audit, Git initialization, `.gitignore`, `.env.example`, screenshot directories, and core project documentation.
- **Milestone 1:** Python 3.12 virtual environment (`backend/.venv`), FastAPI skeleton (`GET /health`, `POST /api/v1/research`), shared Pydantic schemas (`backend/app/schemas.py`), React 18 + Vite frontend shell (`frontend/`), and passing `pytest` + Vite build verification.
- **Milestone 2A:** Market Data Provider (`backend/app/providers/market.py`) with `yfinance` integration, deterministic demo fixtures (`sample` freshness), OHLCV validation, Python-computed indicators (returns, SMA-20/50, RSI-14, MACD, 20d volatility), and `/api/v1/research` wiring.
- **Milestone 2B–2E:** News Provider (`backend/app/providers/news.py`), Fundamental Provider (`backend/app/providers/fundamentals.py`), Macro Provider (`backend/app/providers/macro.py`), full 4-provider integration in `POST /api/v1/research` with graceful degradation, and 10 new unit/integration tests.
- **Milestone 3:** LLM provider abstraction (`backend/app/services/llm.py`), 4 specialist agents (`backend/app/agents/`), parallel LangGraph `StateGraph` (`backend/app/graph/workflow.py`), `POST /api/v1/research` integration, and 6 new tests (25 total passing).
- **Milestone 4:** Classical ML prediction engine (`backend/app/ml/`), chronological purged splits, Majority/LogReg/RandomForest comparison, `joblib` artifact caching, `ML Prediction Agent` in LangGraph, and 7 new offline tests (32 total passing).
- **Milestone 4 Correction:** Added `AgentStatus.UNAVAILABLE` for expected ML unavailability (e.g., insufficient history) while preserving `FAILED` for unexpected exceptions and `SKIPPED` when disabled (34/34 tests passing).
