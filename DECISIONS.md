# DECISIONS.md — Architecture & Engineering Decisions

## ADR-001: Incremental Dependency Installation & Python 3.12
- **Context:** Workspace inspection showed only macOS system Python 3.9.6 and no Node.js installed. The specification requires Python 3.12 and React+Vite.
- **Decision:** Install `python@3.12` and `node` via Homebrew, create an isolated `backend/.venv` using Python 3.12, and install Python packages incrementally per milestone.
- **Status:** Accepted.

## ADR-002: Mock-First LLM & Demo-Capable Architecture
- **Context:** Free-tier LLM APIs have rate limits and require keys, and external financial APIs can throttle or fail during live demos.
- **Decision:** Default to `LLM_PROVIDER=mock` and `DEMO_MODE=true` in `.env.example`, while keeping live providers (`yfinance`, GDELT/RSS, World Bank, Gemini, OpenRouter) cleanly separated and toggleable. Sample data is always explicitly labeled as `sample`.
- **Status:** Accepted.

## ADR-003: SQLite for Persistence
- **Context:** Single-machine college MVP with limited budget and no Docker/cloud DB requirement.
- **Decision:** Use Python's built-in `sqlite3` (or lightweight SQLAlchemy/aiosqlite) for storing research runs, agent outputs, and reliability breakdowns.
- **Status:** Accepted.

## ADR-004: Classical ML with Leakage Prevention
- **Context:** Predicting 5-trading-day forward return direction without lookahead bias.
- **Decision:** Use chronological train/test splits with an embargo gap matching the 5-day label horizon, `TimeSeriesSplit` for validation, and compare Majority Baseline, Logistic Regression, Random Forest, and optional XGBoost.
- **Status:** Accepted.

## ADR-005: Deterministic Reliability Score
- **Context:** Evidence quality must be auditable and never fabricated by an LLM.
- **Decision:** Compute `R = 0.30*S + 0.25*F + 0.25*C + 0.20*A` deterministically in Python with explicit factor explanations and missing-data penalties.
- **Status:** Accepted.
