# THE RESEARCH DESK
### Multi-Agent AI Investment Research and Decision Support System

> **Educational Disclaimer:** The Research Desk is an educational research and decision-support platform built for a B.Tech Computer Science project. It is **NOT** an automated trading platform and does **NOT** provide personalized financial advice.

---

## 1. Overview
The Research Desk accepts a stock ticker (e.g., `RELIANCE.NS`, `TCS.NS`, `AAPL`), exchange, and analysis period, orchestrates specialized analytical agents via **LangGraph**, trains/evaluates a classical supervised **ML** direction classifier, computes a deterministic **Reliability Score (0–100)**, and produces an evidence-backed research memo.

## 2. Features (Planned & Implemented)
- **Market Data Agent:** Deterministic returns, moving averages, RSI, MACD, volatility, and volume analysis.
- **News & Sentiment Agent:** Deduplicated articles with LLM or deterministic fallback sentiment classification.
- **Fundamental Research Agent:** Revenue growth, margins, debt, cash flow, and valuation ratios (missing values marked `unavailable`).
- **Macroeconomic Agent:** World Bank macro indicators with explicit observation dates.
- **Synthesis Agent:** Combines agent findings into bullish/bearish evidence and limitations.
- **Classical ML Pipeline:** 5-day forward return classification with chronological splits and leakage prevention.
- **Deterministic Reliability Score:** `R = 0.30S + 0.25F + 0.25C + 0.20A`.
- **Demo Mode:** Works out-of-the-box without paid API keys.

## 3. Tech Stack
- **Frontend:** React, Vite, JavaScript, Recharts
- **Backend:** Python 3.12, FastAPI, Pydantic, Uvicorn, SQLite
- **Orchestration:** LangGraph
- **ML:** pandas, numpy, scikit-learn, joblib (optional XGBoost)
- **Data:** yfinance, GDELT/RSS, World Bank API
- **LLM:** Provider abstraction (`mock`, `gemini`, `openrouter`)

## 4. Quick Start
See [SETUP.md](SETUP.md) for full macOS, Windows, and Linux instructions.

## 5. Screenshots
Screenshots and verification evidence are tracked in `docs/screenshots/` and `docs/evidence/EVIDENCE_REGISTER.md`.

## 6. Limitations
- Free-tier external APIs may be delayed, rate-limited, or missing fields for certain tickers.
- ML predictions reflect historical statistical patterns and carry uncertainty.
