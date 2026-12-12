"""ML prediction service with artifact caching and retraining."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

from app.ml.features import FEATURE_COLUMNS, build_features
from app.ml.model_store import load_artifact, save_artifact
from app.ml.schemas import DirectionLabel, MLPredictionResult
from app.ml.train import InsufficientDataError, train_and_evaluate


def predict_direction(
    df: pd.DataFrame,
    normalized_ticker: str,
    model_dir: Optional[Path] = None,
) -> MLPredictionResult:
    """Predict 5-day direction using cached or newly trained pipeline."""
    if df is None or df.empty:
        return MLPredictionResult(
            available=False,
            normalized_ticker=normalized_ticker,
            unavailable_reason="No historical OHLCV data provided.",
        )

    ordered = df.sort_index().copy()
    latest_date = str(ordered.index[-1])[:10]

    features = build_features(ordered)
    valid_features = features.dropna(subset=FEATURE_COLUMNS)
    if valid_features.empty:
        return MLPredictionResult(
            available=False,
            normalized_ticker=normalized_ticker,
            latest_data_date=latest_date,
            unavailable_reason="Insufficient history to compute causal technical features.",
        )

    reused = False
    loaded = load_artifact(normalized_ticker, model_dir=model_dir)
    if loaded is not None and loaded[1].latest_data_date == latest_date:
        pipeline, metadata = loaded
        reused = True
    else:
        try:
            pipeline, metadata = train_and_evaluate(ordered, normalized_ticker)
            save_artifact(pipeline, metadata, model_dir=model_dir)
        except InsufficientDataError as exc:
            return MLPredictionResult(
                available=False,
                normalized_ticker=normalized_ticker,
                latest_data_date=latest_date,
                unavailable_reason=str(exc),
            )
        except Exception as exc:
            return MLPredictionResult(
                available=False,
                normalized_ticker=normalized_ticker,
                latest_data_date=latest_date,
                unavailable_reason=f"ML training failed: {exc}",
            )

    latest_X = valid_features.iloc[[-1]][FEATURE_COLUMNS]
    pred_label = str(pipeline.predict(latest_X)[0])

    probs: dict[str, float] = {}
    if hasattr(pipeline, "predict_proba"):
        raw_probs = pipeline.predict_proba(latest_X)[0]
        classes = [str(c) for c in pipeline.classes_]
        probs = {cls: round(float(p), 4) for cls, p in zip(classes, raw_probs)}

    return MLPredictionResult(
        available=True,
        normalized_ticker=normalized_ticker,
        prediction=DirectionLabel(pred_label),
        model_estimated_probabilities=probs,
        model_name=metadata.model_name,
        horizon_days=metadata.horizon_days,
        train_date_range=f"{metadata.train_start_date} to {metadata.train_end_date}",
        latest_data_date=metadata.latest_data_date,
        evaluation=metadata.evaluation,
        reused_cached_model=reused,
    )
