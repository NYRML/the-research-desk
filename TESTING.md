# TESTING.md — Testing Strategy & Verified Results

## 1. Automated Backend Tests (`pytest`)
All 34 backend tests run offline using deterministic fixtures and mocked external HTTP/`yfinance` calls:

```bash
backend/.venv/bin/pytest -c backend/pyproject.toml backend/tests -v
```

- **Verified Result:** `34 passed, 0 failed` in `3.05s`.
- **Test Suites:**
  - `backend/tests/test_health.py` — `/health`, ticker normalization, input validation.
  - `backend/tests/test_market_provider.py` — market demo fixtures, mocked `yfinance`, missing/invalid data, timeouts.
  - `backend/tests/test_providers_2b_2e.py` — news deduplication/validation, fundamentals missing fields, World Bank macro, graceful degradation.
  - `backend/tests/test_milestone3_agents.py` — LangGraph 5-agent workflow, partial failures, feature flags, malformed LLM fallback.
  - `backend/tests/test_milestone4_ml.py` — causal features, ±1% forward labels, chronological purged splits, `joblib` save/reuse/retrain, `UNAVAILABLE` vs `FAILED` vs `SKIPPED`.

## 2. Frontend Build Verification
```bash
npm --prefix frontend run build
```
- **Verified Result (Milestone 1):** `vite build` succeeded (`dist/` generated in `302ms`).

## 3. Manual Verification
1. Start backend (`uvicorn`) and frontend (`npm run dev`).
2. Open `http://127.0.0.1:5173`, confirm the API Online badge, and submit `RELIANCE` (`NSE`, `1y`).
