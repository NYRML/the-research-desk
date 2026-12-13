# VIVA_PREPARATION.md — Examiner Q&A & Project Defense

## 1. Elevator Pitch
**The Research Desk** is a multi-agent AI investment research and decision-support system. Instead of relying on a single LLM prompt that can hallucinate numbers, it separates deterministic financial calculations, independent data providers, classical ML classification, and LLM-assisted news sentiment inside a parallel LangGraph `StateGraph`.

## 2. Core Technical Talking Points
- **Why LangGraph?** Provides explicit shared state (`ResearchGraphState`), parallel fan-out/fan-in across 5 specialist agents, feature-flag routing, and isolated per-agent error handling.
- **Why Classical ML instead of training an LLM?** Tabular time-series indicators (RSI, MACD, rolling volatility, lagged returns) are better suited to Logistic Regression and Random Forest on limited historical data, with strict chronological splits and 5-day purge gaps to prevent lookahead bias.
- **Demo vs. Live Mode:** `DEMO_MODE=true` uses deterministic offline fixtures labeled `sample` and `LLM_PROVIDER=mock`. `DEMO_MODE=false` queries live APIs and marks failures `unavailable` or `failed` without silently substituting demo data.

## 3. Likely Examiner Questions (Q&A)
- **Q: How do you prevent data leakage in your ML pipeline?**
  - *A:* We sort chronologically, never shuffle, split 60/20/20, and drop 5 observations at both split boundaries (`train|val` and `val|test`) because our target is a 5-day forward return. `StandardScaler` is fit only on training data inside `sklearn.pipeline.Pipeline`.
- **Q: What happens if an API key is missing or an external API fails?**
  - *A:* `LLMClient` falls back to `mock` when no API key is configured, and `News & Sentiment Agent` falls back to deterministic keyword classification on malformed LLM JSON. Each LangGraph node catches its own exceptions so one failure results in `workflow_status="partial"` rather than crashing the request.
- **Q: Why does `3mo` return `ML Prediction Agent` as `unavailable`?**
  - *A:* `3mo` provides ~63 trading days, which is below the 120-row minimum required for chronological train/val/test splits with 5-day purge gaps. Returning `AgentStatus.UNAVAILABLE` distinguishes expected data insufficiency from genuine crashes (`FAILED`).
