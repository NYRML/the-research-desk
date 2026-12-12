"""ML Prediction Agent: 5-day direction classification via classical ML."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from app.agents.schemas import AgentFinding
from app.ml.predict import predict_direction
from app.providers.market import MarketDataResult
from app.schemas import AgentStatus


def _bars_to_dataframe(market: MarketDataResult) -> pd.DataFrame:
    if not market.bars:
        return pd.DataFrame()
    records = [
        {
            "Date": pd.to_datetime(b.date),
            "Open": b.open,
            "High": b.high,
            "Low": b.low,
            "Close": b.close,
            "Volume": b.volume,
        }
        for b in market.bars
    ]
    df = pd.DataFrame(records).set_index("Date").sort_index()
    return df


def run_ml_agent(
    market: MarketDataResult,
    model_dir: Optional[Path] = None,
) -> AgentFinding:
    """Run classical ML training/inference on market OHLCV data."""
    if market.error or not market.bars:
        return AgentFinding(
            agent_name="ML Prediction Agent",
            status=AgentStatus.UNAVAILABLE,
            data_sources=[market.provider],
            retrieved_at=market.retrieved_at,
            data_freshness=market.data_freshness,
            confidence_score=0.0,
            confidence_explanation="ML prediction unavailable because market OHLCV data is missing.",
            missing_information=["Historical OHLCV bars"],
            error=market.error or "No OHLCV bars available.",
        )

    df = _bars_to_dataframe(market)
    ml_res = predict_direction(df, market.normalized_ticker, model_dir=model_dir)

    if not ml_res.available or ml_res.evaluation is None:
        return AgentFinding(
            agent_name="ML Prediction Agent",
            status=AgentStatus.UNAVAILABLE,
            key_findings=[f"ML model unavailable: {ml_res.unavailable_reason}"],
            risks=ml_res.limitations,
            data_sources=[market.provider],
            retrieved_at=market.retrieved_at,
            data_freshness=market.data_freshness,
            confidence_score=0.0,
            confidence_explanation=ml_res.unavailable_reason or "ML model unavailable.",
            missing_information=["Sufficient historical trading days (>= 120 labeled rows)"],
            error=ml_res.unavailable_reason,
            raw_data=ml_res.model_dump(),
        )

    ev = ml_res.evaluation
    key_findings = [
        f"5-day direction signal: {ml_res.prediction.value} (model: {ml_res.model_name}).",
        f"Untouched test accuracy: {ev.accuracy:.2%} | Macro F1: {ev.macro_f1:.3f} (Baseline F1: {ev.baseline_macro_f1:.3f}).",
        f"Training window: {ml_res.train_date_range} | Test samples: {ev.test_sample_count}.",
    ]
    pos = (
        [f"ML 5-day signal is BULLISH (estimated prob: {ml_res.model_estimated_probabilities.get('BULLISH', 0):.2%})."]
        if ml_res.prediction.value == "BULLISH"
        else []
    )
    neg = (
        [f"ML 5-day signal is BEARISH (estimated prob: {ml_res.model_estimated_probabilities.get('BEARISH', 0):.2%})."]
        if ml_res.prediction.value == "BEARISH"
        else []
    )

    return AgentFinding(
        agent_name="ML Prediction Agent",
        status=AgentStatus.COMPLETED,
        key_findings=key_findings,
        positive_evidence=pos,
        negative_evidence=neg,
        risks=ml_res.limitations,
        data_sources=[market.provider, f"sklearn:{ml_res.model_name}"],
        retrieved_at=market.retrieved_at,
        data_freshness=market.data_freshness,
        confidence_score=round(ev.balanced_accuracy * 100.0, 1),
        confidence_explanation=(
            f"Reflects untouched test balanced accuracy ({ev.balanced_accuracy:.2%}) "
            f"on {ev.test_sample_count} samples; not a return guarantee."
        ),
        raw_data=ml_res.model_dump(),
    )
