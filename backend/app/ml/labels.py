"""Forward-return target label generation."""

from __future__ import annotations

import pandas as pd

from app.ml.schemas import DirectionLabel

DEFAULT_HORIZON_DAYS = 5
DEFAULT_POS_THRESHOLD = 0.01
DEFAULT_NEG_THRESHOLD = -0.01


def build_forward_labels(
    close: pd.Series,
    horizon_days: int = DEFAULT_HORIZON_DAYS,
    pos_threshold: float = DEFAULT_POS_THRESHOLD,
    neg_threshold: float = DEFAULT_NEG_THRESHOLD,
) -> pd.Series:
    """Create 3-class direction labels from forward N-trading-day returns.

    Rows without a fully observable future target remain NaN.
    """
    forward_ret = (close.shift(-horizon_days) / close) - 1.0
    labels = pd.Series(index=close.index, dtype="object")
    labels.loc[forward_ret > pos_threshold] = DirectionLabel.BULLISH.value
    labels.loc[forward_ret < neg_threshold] = DirectionLabel.BEARISH.value
    labels.loc[(forward_ret >= neg_threshold) & (forward_ret <= pos_threshold)] = (
        DirectionLabel.NEUTRAL.value
    )
    return labels
