# PROJECT_PLAN.md — The Research Desk

## 1. Project Overview
**The Research Desk** is a multi-agent AI investment research and decision-support system designed as an educational B.Tech Computer Science project. Given a stock ticker, exchange, and analysis period, the system gathers market, fundamental, news, and macroeconomic data, runs specialized analytical agents via LangGraph, trains/evaluates a classical supervised ML market-direction model, computes a deterministic Reliability Score (0–100), and synthesizes an evidence-backed research memo.

> **Disclaimer:** This is an educational research and decision-support tool, NOT an automated trading platform and NOT personalized financial advice.

---

## 2. Realistic One-Day Implementation Schedule

| Time Block | Milestone | Focus | Deliverable |
| :--- | :--- | :--- | :--- |
| **Hour 0.0 – 0.5** | **Milestone 0** | Workspace audit, Git init, core docs, dependency plan | Docs, `.gitignore`, `.env.example` |
| **Hour 0.5 – 1.5** | **Milestone 1** | Install Python 3.12 + Node, FastAPI skeleton, React+Vite shell, shared Pydantic schemas | `/health`, `/api/v1/research` stub, React UI shell, `pytest` passing |
| **Hour 1.5 – 3.0** | **Milestone 2** | Demo fixtures + Live Data Providers (`yfinance`, GDELT/RSS, World Bank) with validation & timestamps | Independent provider modules + unit tests |
| **Hour 3.0 – 4.5** | **Milestone 3** | Deterministic financial calculations & 5 individual agents (Market, News, Fundamental, Macro, Synthesis) | Tested agent modules |
| **Hour 4.5 – 5.5** | **Milestone 4** | LangGraph orchestration: explicit shared state, conditional execution, SQLite persistence | End-to-end graph execution + API integration |
| **Hour 5.5 – 7.0** | **Milestone 5** | Classical ML pipeline (features, 5-day forward labels, TimeSeriesSplit, Baseline/LogReg/RF/XGBoost, Brier score, joblib) | Tested `backend/app/ml/` + `/ml/evaluate` & `/ml/predict` |
| **Hour 7.0 – 8.0** | **Milestone 6** | LLM provider abstraction (`mock`, `gemini`, `openrouter`) with structured Pydantic outputs & fallback | Evidence-backed News & Synthesis |
| **Hour 8.0 – 9.5** | **Milestone 7** | Full React dashboard (Recharts price/volume, agent status, ML metrics, bullish/bearish evidence, freshness) | Connected full-stack UI |
| **Hour 9.5 – 10.5** | **Milestone 8** | Deterministic Reliability Score (`0.30S + 0.25F + 0.25C + 0.20A`), final test sweep, docs sync, demo prep | Passing test suite, updated docs, viva prep |

---

## 3. Highest-Risk Tasks & Mitigations

1. **External API Rate Limits / Schema Changes (`yfinance`, GDELT, World Bank)**
   - *Risk:* Network timeouts, Yahoo Finance throttling, or missing fundamental fields for NSE tickers.
   - *Mitigation:* Build deterministic demo fixtures first; enforce timeouts, retries, and explicit `unavailable` markers; never substitute fake data silently for live mode.
2. **ML Data Leakage & Insufficient History**
   - *Risk:* Forward-return label overlap across train/test splits or short analysis periods with too few samples.
   - *Mitigation:* Strict chronological split with purge/embargo gap equal to horizon (`5` trading days), `TimeSeriesSplit` inside training set, and explicit `model_unavailable` state when sample count is below minimum threshold.
3. **Apple Silicon Dependency Compatibility (`xgboost`, `scikit-learn`, `langgraph`)**
   - *Risk:* Build failures on Python 3.9.6 or missing OpenMP for XGBoost.
   - *Mitigation:* Install Python 3.12 via Homebrew (`python@3.12`), install dependencies incrementally per milestone, and treat XGBoost as optional with graceful fallback to Logistic Regression & Random Forest.
4. **LLM Quota / Invalid JSON**
   - *Risk:* Free-tier Gemini/OpenRouter rate limits or malformed JSON responses.
   - *Mitigation:* `LLM_PROVIDER=mock` default for reliable demo mode, Pydantic validation, bounded retries, and deterministic fallback summaries.

---

## 4. Dependency Installation Plan (Incremental)

- **System prerequisites (Milestone 1):**
  - `brew install python@3.12 node`
- **Milestone 1 (Core Web + API):**
  - Backend: `fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `pytest`, `httpx`
  - Frontend: `react`, `react-dom`, `vite`, `@vitejs/plugin-react`, `recharts`, `lucide-react`
- **Milestone 2 (Data Providers):**
  - `yfinance`, `requests`, `feedparser`, `pandas`, `numpy`
- **Milestone 4 (Orchestration):**
  - `langgraph`, `langchain-core`
- **Milestone 5 (ML Pipeline):**
  - `scikit-learn`, `joblib`, `xgboost` (optional, verified at install time)
- **Milestone 6 (LLM Providers):**
  - `google-genai` (or `httpx` REST client for Gemini/OpenRouter to keep dependencies minimal)

---

## 5. API Keys Plan
- **Needed Immediately:** **None.** The entire Milestone 1–8 MVP can be built and demonstrated using `DEMO_MODE=true` and `LLM_PROVIDER=mock`, plus keyless public data (`yfinance`, GDELT/RSS, World Bank API).
- **Optional / Postponed to Milestone 6:**
  - `GEMINI_API_KEY` (Google AI Studio free tier) — for live LLM news classification and memo synthesis.
  - `OPENROUTER_API_KEY` — optional alternative LLM provider.
