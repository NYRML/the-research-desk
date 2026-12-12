# CHANGELOG.md

## [0.1.0] - 2026-12-12
### Added
- Milestone 0: Workspace audit, Git initialization, `.gitignore`, `.env.example`, screenshot directories, and core project documentation.
- Milestone 1: Python 3.12 virtual environment (`backend/.venv`), FastAPI skeleton (`/health`, `/api/v1/research`), shared Pydantic schemas (`backend/app/schemas.py`), React + Vite frontend shell (`frontend/`), and passing `pytest` + Vite build verification.
- Milestone 2A: Market Data Provider (`backend/app/providers/market.py`) with `yfinance` integration, deterministic demo fixtures (`sample` freshness), OHLCV validation, Python-computed indicators (returns, SMA-20/50, RSI-14, MACD, 20d volatility), and `/api/v1/research` wiring.
- Milestone 2B–2E: News Provider (`backend/app/providers/news.py`), Fundamental Provider (`backend/app/providers/fundamentals.py`), Macro Provider (`backend/app/providers/macro.py`), full 4-provider integration in `POST /api/v1/research` with graceful degradation, and 10 new unit/integration tests.
