"""Pydantic schemas for the ML prediction engine."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class DirectionLabel(str, Enum):
    """3-class forward 5-trading-day return direction."""

    BEARISH = "BEARISH"
    NEUTRAL = "NEUTRAL"
    BULLISH = "BULLISH"


class ClassMetrics(BaseModel):
    """Per-class evaluation metrics."""

    precision: float
    recall: float
    f1: float
    support: int


class EvaluationReport(BaseModel):
    """Untouched test-set evaluation metrics."""

    accuracy: float
    balanced_accuracy: float
    macro_precision: float
    macro_recall: float
    macro_f1: float
    confusion_matrix: list[list[int]]
    labels_order: list[str]
    per_class: dict[str, ClassMetrics] = Field(default_factory=dict)
    test_sample_count: int
    class_distribution: dict[str, int] = Field(default_factory=dict)
    baseline_accuracy: float
    baseline_balanced_accuracy: float
    baseline_macro_f1: float


class MLArtifactMetadata(BaseModel):
    """Metadata persisted alongside a trained sklearn Pipeline."""

    normalized_ticker: str
    model_name: str
    horizon_days: int = 5
    pos_threshold: float = 0.01
    neg_threshold: float = -0.01
    feature_names: list[str]
    train_start_date: str
    train_end_date: str
    test_start_date: str
    test_end_date: str
    latest_data_date: str
    train_sample_count: int
    val_sample_count: int
    evaluation: EvaluationReport
    saved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class MLPredictionResult(BaseModel):
    """Output of the ML prediction service."""

    available: bool
    normalized_ticker: str
    prediction: Optional[DirectionLabel] = None
    model_estimated_probabilities: dict[str, float] = Field(default_factory=dict)
    model_name: Optional[str] = None
    horizon_days: int = 5
    train_date_range: Optional[str] = None
    latest_data_date: Optional[str] = None
    evaluation: Optional[EvaluationReport] = None
    reused_cached_model: bool = False
    unavailable_reason: Optional[str] = None
    limitations: list[str] = Field(
        default_factory=lambda: [
            "Model-estimated class probabilities are uncalibrated and not guaranteed forecasts.",
            "Short-horizon equity returns have high noise and regime sensitivity.",
            "Educational research signal only; not financial or trading advice.",
        ]
    )
