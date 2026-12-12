# TESTING.md — Testing Strategy & Commands

## 1. Testing Layers
1. **Backend Unit & API Tests (`backend/tests/`):**
   - `pytest` + `fastapi.testclient.TestClient`
   - Covers health endpoints, schema validation, deterministic math, providers, agents, LangGraph flow, reliability scoring, and error handling.
2. **ML Test Suite (`backend/tests/ml/`):**
   - Independent tests for feature engineering, forward-return label generation, chronological split leakage prevention, model training/persistence, and `model_unavailable` edge cases.
3. **Frontend Tests (`frontend/`):**
   - Build verification (`npm run build`) and component/service tests as added in Milestone 1/7.

## 2. Running Tests
```bash
cd backend
source .venv/bin/activate
pytest -v
```

> **Rule:** Only mark tests as passing after running them on the latest code and observing all reported cases pass.
