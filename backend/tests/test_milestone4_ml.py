"""Focused offline tests for Milestone 4: ML Pipeline and LangGraph Integration."""

from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from app.agents.ml_agent import run_ml_agent
from app.config import Settings
from app.graph.workflow import run_research_workflow
from app.main import app
from app.ml.features import FEATURE_COLUMNS, build_features
from app.ml.labels import build_forward_labels
from app.ml.model_store import load_artifact
from app.ml.predict import predict_direction
from app.ml.schemas import DirectionLabel
from app.ml.train import InsufficientDataError, chronological_purged_split, train_and_evaluate
from app.providers.market import fetch_market_data
from app.schemas import AgentStatus, AnalysisPeriod, Exchange

client = TestClient(app)


def _synthetic_ohlcv(n_days: int = 260, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rets = rng.normal(0.0005, 0.015, size=n_days)
    close = 100.0 * np.cumprod(1.0 + rets)
    open_p = close * (1.0 + rng.normal(0.0, 0.003, size=n_days))
    high = np.maximum(open_p, close) * 1.005
    low = np.minimum(open_p, close) * 0.995
    vol = rng.integers(100_000, 1_000_000, size=n_days)
    dates = pd.bdate_range("2025-01-01", periods=n_days)
    return pd.DataFrame(
        {"Open": open_p, "High": high, "Low": low, "Close": close, "Volume": vol},
        index=dates,
    )


def test_feature_engineering_causal_and_finite() -> None:
    df = _synthetic_ohlcv(120)
    feats = build_features(df)
    assert list(feats.columns) == FEATURE_COLUMNS
    valid = feats.dropna()
    assert not valid.empty
    assert np.isfinite(valid.to_numpy()).all()


def test_forward_labels_thresholds() -> None:
    close = pd.Series([100.0, 100.0, 100.0, 100.0, 100.0, 102.0, 98.0, 100.5])
    labels = build_forward_labels(close, horizon_days=5, pos_threshold=0.01, neg_threshold=-0.01)
    assert labels.iloc[0] == DirectionLabel.BULLISH.value
    assert labels.iloc[1] == DirectionLabel.BEARISH.value
    assert labels.iloc[2] == DirectionLabel.NEUTRAL.value
    assert pd.isna(labels.iloc[-1])


def test_chronological_split_and_purge_gap() -> None:
    df = _synthetic_ohlcv(260)
    feats = build_features(df).dropna()
    labels = build_forward_labels(df["Close"]).loc[feats.index].dropna()
    X = feats.loc[labels.index]
    split = chronological_purged_split(X, labels, purge_gap=5)

    assert split.X_train.index[-1] < split.X_val.index[0]
    assert split.X_val.index[-1] < split.X_test.index[0]
    # Verify 5-row purge gap between train/val and val/test
    train_end_pos = X.index.get_loc(split.X_train.index[-1])
    val_start_pos = X.index.get_loc(split.X_val.index[0])
    assert val_start_pos - train_end_pos == 6


def test_insufficient_data_raises_and_returns_unavailable(tmp_path: Path) -> None:
    short_df = _synthetic_ohlcv(60)
    with pytest.raises(InsufficientDataError):
        train_and_evaluate(short_df, "TEST.NS")

    res = predict_direction(short_df, "TEST.NS", model_dir=tmp_path)
    assert res.available is False
    assert res.unavailable_reason is not None


def test_train_evaluate_save_reuse_and_retrain(tmp_path: Path) -> None:
    df = _synthetic_ohlcv(260)
    res1 = predict_direction(df, "RELIANCE.NS", model_dir=tmp_path)
    assert res1.available is True
    assert res1.reused_cached_model is False
    assert res1.prediction in (DirectionLabel.BULLISH, DirectionLabel.NEUTRAL, DirectionLabel.BEARISH)
    assert res1.evaluation is not None
    assert res1.evaluation.test_sample_count > 0
    assert abs(sum(res1.model_estimated_probabilities.values()) - 1.0) < 0.01

    # Same latest date -> reuses cached model
    res2 = predict_direction(df, "RELIANCE.NS", model_dir=tmp_path)
    assert res2.available is True
    assert res2.reused_cached_model is True

    # Newer data arrives -> retrains
    df_newer = _synthetic_ohlcv(265)
    res3 = predict_direction(df_newer, "RELIANCE.NS", model_dir=tmp_path)
    assert res3.available is True
    assert res3.reused_cached_model is False

    loaded = load_artifact("RELIANCE.NS", model_dir=tmp_path)
    assert loaded is not None


def test_ml_agent_and_langgraph_partial_failure(tmp_path: Path) -> None:
    m_res = fetch_market_data("RELIANCE", Exchange.NSE, AnalysisPeriod.ONE_YEAR, demo_mode=True)
    finding = run_ml_agent(m_res, model_dir=tmp_path)
    assert finding.status == AgentStatus.COMPLETED
    assert finding.raw_data["available"] is True

    with patch("app.graph.workflow.run_ml_agent", side_effect=RuntimeError("ML crash")):
        state = run_research_workflow("TCS", Exchange.NSE, AnalysisPeriod.ONE_YEAR)
    assert state["workflow_status"] == "partial"
    statuses = {f["agent_name"]: f["status"] for f in state["findings"]}
    assert statuses["ML Prediction Agent"] == AgentStatus.FAILED.value
    assert statuses["Market Data Agent"] == AgentStatus.COMPLETED.value


def test_api_research_includes_ml_agent() -> None:
    response = client.post(
        "/api/v1/research",
        json={"ticker": "RELIANCE", "exchange": "NSE", "period": "1y"},
    )
    assert response.status_code == 200
    data = response.json()
    names = [a["agent_name"] for a in data["agents"]]
    assert "ML Prediction Agent" in names


def test_ml_insufficient_history_returns_unavailable_and_workflow_completes() -> None:
    # 3mo demo fixture has 63 bars (< 120 required) -> UNAVAILABLE, not FAILED
    state = run_research_workflow("WIPRO", Exchange.NSE, AnalysisPeriod.THREE_MONTHS)
    assert state["workflow_status"] == "completed"
    statuses = {f["agent_name"]: f["status"] for f in state["findings"]}
    assert statuses["ML Prediction Agent"] == AgentStatus.UNAVAILABLE.value
    assert statuses["Market Data Agent"] == AgentStatus.COMPLETED.value
    assert statuses["News & Sentiment Agent"] == AgentStatus.COMPLETED.value
    assert statuses["Fundamental Research Agent"] == AgentStatus.COMPLETED.value
    assert statuses["Macroeconomic Agent"] == AgentStatus.COMPLETED.value


def test_ml_disabled_returns_skipped() -> None:
    cfg = Settings(demo_mode=True, enable_ml_model=False)
    state = run_research_workflow("RELIANCE", Exchange.NSE, AnalysisPeriod.ONE_YEAR, settings=cfg)
    statuses = {f["agent_name"]: f["status"] for f in state["findings"]}
    assert statuses["ML Prediction Agent"] == AgentStatus.SKIPPED.value
