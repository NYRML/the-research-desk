# THE RESEARCH DESK
### Multi-Agent AI Investment Research and Decision Support System

> **Disclaimer:** The Research Desk is an educational research and decision-support platform built for a B.Tech Computer Science project. It is **NOT** an automated trading platform, does **NOT** execute trades, and does **NOT** provide personalized financial advice.

---

## 1. Overview
**The Research Desk** accepts a stock ticker (e.g., `RELIANCE`, `TCS`, `AAPL`), exchange (`NSE`, `NASDAQ`, `NYSE`), and analysis period (`3mo`, `6mo`, `1y`, `2y`, `5y`), then orchestrates five specialized agents via **LangGraph** to gather and analyze market, news, fundamental, macroeconomic, and classical ML direction signals.

## 2. Implemented Features
- **5-Agent LangGraph Workflow (`backend/app/graph/workflow.py`):**
  1. **Market Data Agent:** Deterministic returns, SMA-20/50, RSI-14, MACD(12,26,9), and 20-day annualized volatility.
  2. **News & Sentiment Agent:** GDELT Doc 2.0 + RSS retrieval with URL/date validation, deduplication, and LLM or deterministic keyword sentiment classification.
  3. **Fundamental Research Agent:** Revenue, growth, margins, debt, cash, cash flows, and P/E & P/B ratios from `yfinance` (missing fields explicitly marked unavailable).
  4. **Macroeconomic Agent:** World Bank API v2 indicators (`IND` for NSE, `USA` for NASDAQ/NYSE) with observation dates and lag awareness.
  5. **ML Prediction Agent:** Classical supervised 3-class (`BULLISH`, `NEUTRAL`, `BEARISH`) 5-trading-day forward-return classifier using `scikit-learn` and `joblib`.
- **LLM Abstraction (`mock`, `gemini`, `openrouter`):** Pydantic-validated structured outputs with bounded retries and deterministic fallback.
- **API Endpoints:** `GET /health` and `POST /api/v1/research`.
- **Frontend (`frontend/`):** React 18 + Vite dashboard shell with ticker/exchange/period form, API status badge, and agent execution display.

## 3. Demo Mode vs. Live Mode
- **Demo Mode (`DEMO_MODE=true`, `LLM_PROVIDER=mock`):** Uses deterministic offline fixtures labeled `sample` and runs without any API keys.
- **Live Mode (`DEMO_MODE=false`):** Queries `yfinance`, GDELT/RSS, and World Bank APIs. Failed live providers return `unavailable` or `failed` status without silently substituting demo data.

## 4. Tech Stack
- **Frontend:** React 18, Vite, Recharts, lucide-react
- **Backend:** Python 3.12, FastAPI, Pydantic, Uvicorn
- **Orchestration:** LangGraph
- **ML:** pandas, NumPy, scikit-learn, joblib
- **Data:** yfinance, GDELT Doc 2.0, RSS, World Bank API
- **Testing:** pytest, FastAPI TestClient

## 5. Quick Start
See [SETUP.md](SETUP.md) for macOS, Linux, and Windows setup instructions.

## 6. Testing
```bash
backend/.venv/bin/pytest -c backend/pyproject.toml backend/tests -v
```
See [TESTING.md](TESTING.md) for full details.

## 7. Known Limitations
- Reliability score calculation (`ReliabilityBreakdown` schema exists), SQLite report persistence, PDF export, watchlists, peer comparison, and risk alerts are **not implemented** in this release.
- Short analysis periods (`3mo` ≈ 63 trading days) cannot satisfy the 120-row minimum for ML training and return `ML Prediction Agent` as `unavailable`.
- External free-tier APIs (`yfinance`, GDELT, World Bank) may experience rate limits or publication lag.

## 8. Repository Structure
```text
├── backend/
│   ├── app/
│   │   ├── agents/       # 5 specialist agents + AgentFinding schema
│   │   ├── graph/        # LangGraph StateGraph workflow
│   │   ├── ml/           # Features, labels, train, evaluate, predict, model_store
│   │   ├── providers/    # Market, News, Fundamentals, Macro providers
│   │   ├── services/     # LLMClient (mock, gemini, openrouter)
│   │   ├── config.py     # Pydantic Settings
│   │   ├── main.py       # FastAPI app (/health, /api/v1/research)
│   │   └── schemas.py    # Shared API & status schemas
│   ├── tests/            # 34 offline pytest tests
│   └── requirements.txt
├── frontend/             # React 18 + Vite UI
└── docs/                 # Evidence & screenshots directories
```
