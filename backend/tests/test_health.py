"""Milestone 1 tests for health endpoint and research schema validation."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "demo_mode" in data
    assert "feature_flags" in data


def test_research_endpoint_nse_normalization() -> None:
    response = client.post(
        "/api/v1/research",
        json={"ticker": "reliance", "exchange": "NSE", "period": "1y"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["original_ticker"] == "RELIANCE"
    assert data["normalized_ticker"] == "RELIANCE.NS"
    assert data["exchange"] == "NSE"
    assert data["period"] == "1y"
    assert len(data["agents"]) == 5


def test_research_endpoint_us_ticker() -> None:
    response = client.post(
        "/api/v1/research",
        json={"ticker": "aapl", "exchange": "NASDAQ", "period": "6mo"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["normalized_ticker"] == "AAPL"


def test_research_endpoint_rejects_empty_ticker() -> None:
    response = client.post(
        "/api/v1/research",
        json={"ticker": "   ", "exchange": "NSE", "period": "1y"},
    )
    assert response.status_code == 422
