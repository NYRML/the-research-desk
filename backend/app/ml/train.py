"""Chronological ML training pipeline with strict leakage prevention."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from app.ml.evaluate import evaluate_predictions
from app.ml.features import FEATURE_COLUMNS, build_features
from app.ml.labels import (
    DEFAULT_HORIZON_DAYS,
    DEFAULT_NEG_THRESHOLD,
    DEFAULT_POS_THRESHOLD,
    build_forward_labels,
)
from app.ml.schemas import MLArtifactMetadata

MIN_LABELED_ROWS = 120


class InsufficientDataError(Exception):
    """Raised when historical data is insufficient for chronological ML."""


@dataclass
class ChronologicalSplit:
    X_train: pd.DataFrame
    y_train: pd.Series
    X_val: pd.DataFrame
    y_val: pd.Series
    X_test: pd.DataFrame
    y_test: pd.Series
    train_start: str
    train_end: str
    test_start: str
    test_end: str


def chronological_purged_split(
    X: pd.DataFrame,
    y: pd.Series,
    purge_gap: int = DEFAULT_HORIZON_DAYS,
) -> ChronologicalSplit:
    """Split chronologically into train (60%), val (20%), test (20%) with purge gaps."""
    n = len(X)
    if n < MIN_LABELED_ROWS:
        raise InsufficientDataError(
            f"Insufficient labeled samples ({n}); at least {MIN_LABELED_ROWS} required."
        )

    train_end_idx = int(n * 0.60)
    val_start_idx = train_end_idx + purge_gap
    val_end_idx = int(n * 0.80)
    test_start_idx = val_end_idx + purge_gap

    if val_start_idx >= val_end_idx or test_start_idx >= n:
        raise InsufficientDataError("Dataset too small after applying purge gaps.")

    X_train, y_train = X.iloc[:train_end_idx], y.iloc[:train_end_idx]
    X_val, y_val = X.iloc[val_start_idx:val_end_idx], y.iloc[val_start_idx:val_end_idx]
    X_test, y_test = X.iloc[test_start_idx:], y.iloc[test_start_idx:]

    if y_train.nunique() < 2:
        raise InsufficientDataError("Training partition contains fewer than 2 target classes.")

    return ChronologicalSplit(
        X_train=X_train,
        y_train=y_train,
        X_val=X_val,
        y_val=y_val,
        X_test=X_test,
        y_test=y_test,
        train_start=str(X_train.index[0])[:10],
        train_end=str(X_val.index[-1])[:10],
        test_start=str(X_test.index[0])[:10],
        test_end=str(X_test.index[-1])[:10],
    )


def _candidate_pipelines() -> dict[str, Pipeline]:
    return {
        "majority_baseline": Pipeline(
            [("clf", DummyClassifier(strategy="most_frequent"))]
        ),
        "logistic_regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
        "random_forest": Pipeline(
            [
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=100,
                        max_depth=5,
                        min_samples_leaf=5,
                        class_weight="balanced",
                        random_state=42,
                    ),
                ),
            ]
        ),
    }


def train_and_evaluate(
    df: pd.DataFrame,
    normalized_ticker: str,
    horizon_days: int = DEFAULT_HORIZON_DAYS,
    pos_threshold: float = DEFAULT_POS_THRESHOLD,
    neg_threshold: float = DEFAULT_NEG_THRESHOLD,
) -> tuple[Pipeline, MLArtifactMetadata]:
    """Train candidate models chronologically, select on val, evaluate once on test."""
    ordered = df.sort_index().copy()
    features = build_features(ordered)
    labels = build_forward_labels(
        ordered["Close"].astype(float),
        horizon_days=horizon_days,
        pos_threshold=pos_threshold,
        neg_threshold=neg_threshold,
    )

    valid_mask = features.notna().all(axis=1) & labels.notna()
    X = features.loc[valid_mask, FEATURE_COLUMNS]
    y = labels.loc[valid_mask]

    split = chronological_purged_split(X, y, purge_gap=horizon_days)

    best_name = "majority_baseline"
    best_score = (-1.0, -1.0)
    for name, pipe in _candidate_pipelines().items():
        pipe.fit(split.X_train, split.y_train)
        val_pred = pipe.predict(split.X_val)
        macro_f1 = float(f1_score(split.y_val, val_pred, average="macro", zero_division=0))
        bal_acc = float(balanced_accuracy_score(split.y_val, val_pred))
        score = (macro_f1, bal_acc)
        if score > best_score:
            best_score = score
            best_name = name

    # Retrain selected model and baseline on permitted train + val data
    X_train_val = pd.concat([split.X_train, split.X_val])
    y_train_val = pd.concat([split.y_train, split.y_val])

    final_pipe = _candidate_pipelines()[best_name]
    final_pipe.fit(X_train_val, y_train_val)
    test_pred = final_pipe.predict(split.X_test)

    baseline_pipe = _candidate_pipelines()["majority_baseline"]
    baseline_pipe.fit(X_train_val, y_train_val)
    baseline_pred = baseline_pipe.predict(split.X_test)

    evaluation = evaluate_predictions(split.y_test.tolist(), test_pred.tolist(), baseline_pred.tolist())
    latest_date = str(ordered.index[-1])[:10]

    metadata = MLArtifactMetadata(
        normalized_ticker=normalized_ticker,
        model_name=best_name,
        horizon_days=horizon_days,
        pos_threshold=pos_threshold,
        neg_threshold=neg_threshold,
        feature_names=FEATURE_COLUMNS,
        train_start_date=split.train_start,
        train_end_date=split.train_end,
        test_start_date=split.test_start,
        test_end_date=split.test_end,
        latest_data_date=latest_date,
        train_sample_count=len(split.X_train),
        val_sample_count=len(split.X_val),
        evaluation=evaluation,
    )
    return final_pipe, metadata
