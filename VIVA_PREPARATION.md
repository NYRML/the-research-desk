# VIVA_PREPARATION.md — Examiner Q&A & Project Defense

## 1. Elevator Pitch
**The Research Desk** is a multi-agent AI investment research and decision-support system. Instead of relying on a single LLM prompt that can hallucinate numbers, it separates deterministic financial calculations, independent data providers, classical ML classification, and LLM-assisted qualitative synthesis inside a LangGraph state machine, scored by a transparent Reliability Score.

## 2. Core Technical Talking Points
- **Why LangGraph?** Provides explicit shared state (`ResearchState`), conditional routing (feature flags), and isolated per-agent error handling.
- **Why Classical ML instead of training an LLM?** Tabular time-series indicators (RSI, MACD, rolling volatility, lagged returns) are better suited to Logistic Regression, Random Forest, and XGBoost on limited historical data, with strict chronological splits to prevent lookahead bias.
- **How is hallucination prevented?** Numerical metrics and the Reliability Score (`0.30S + 0.25F + 0.25C + 0.20A`) are computed deterministically in Python. LLMs only classify news or synthesize already-computed evidence, validated via Pydantic schemas.

## 3. Likely Examiner Questions (Q&A)
- **Q: How do you prevent data leakage in your ML pipeline?**
  - *A:* We never shuffle rows. We split chronologically and drop a 5-trading-day embargo window between train and test sets because our target is a 5-day forward return.
- **Q: What happens if an API key is missing or Yahoo Finance fails?**
  - *A:* In `DEMO_MODE=true`, clearly labeled `sample` fixtures are used and `LLM_PROVIDER=mock` provides deterministic structured responses. In live mode, failures are logged and surfaced as `unavailable` rather than silently fabricating data.
- **Q: Why is Reliability Score deterministic?**
  - *A:* So the user gets an auditable measure of evidence quality (Source Quality, Freshness, Coverage, Agreement), never an LLM-invented confidence number.
