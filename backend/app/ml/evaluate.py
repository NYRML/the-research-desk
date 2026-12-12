"""Evaluation metrics for 3-class direction classification."""

from __future__ import annotations

from collections import Counter
from typing import Sequence

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

from app.ml.schemas import ClassMetrics, DirectionLabel, EvaluationReport

ALL_LABELS = [
    DirectionLabel.BEARISH.value,
    DirectionLabel.NEUTRAL.value,
    DirectionLabel.BULLISH.value,
]


def evaluate_predictions(
    y_true: Sequence[str],
    y_pred: Sequence[str],
    baseline_pred: Sequence[str],
) -> EvaluationReport:
    """Compute actual test metrics, handling missing classes safely."""
    acc = float(accuracy_score(y_true, y_pred))
    bal_acc = float(balanced_accuracy_score(y_true, y_pred))

    macro_p, macro_r, macro_f1, _ = precision_recall_fscore_support(
        y_true, y_pred, labels=ALL_LABELS, average="macro", zero_division=0
    )

    p_cls, r_cls, f1_cls, sup_cls = precision_recall_fscore_support(
        y_true, y_pred, labels=ALL_LABELS, average=None, zero_division=0
    )

    cm = confusion_matrix(y_true, y_pred, labels=ALL_LABELS).tolist()
    per_class = {
        lbl: ClassMetrics(
            precision=round(float(p_cls[i]), 4),
            recall=round(float(r_cls[i]), 4),
            f1=round(float(f1_cls[i]), 4),
            support=int(sup_cls[i]),
        )
        for i, lbl in enumerate(ALL_LABELS)
    }

    dist = dict(Counter(y_true))
    base_acc = float(accuracy_score(y_true, baseline_pred))
    base_bal = float(balanced_accuracy_score(y_true, baseline_pred))
    _, _, base_f1, _ = precision_recall_fscore_support(
        y_true, baseline_pred, labels=ALL_LABELS, average="macro", zero_division=0
    )

    return EvaluationReport(
        accuracy=round(acc, 4),
        balanced_accuracy=round(bal_acc, 4),
        macro_precision=round(float(macro_p), 4),
        macro_recall=round(float(macro_r), 4),
        macro_f1=round(float(macro_f1), 4),
        confusion_matrix=cm,
        labels_order=ALL_LABELS,
        per_class=per_class,
        test_sample_count=len(y_true),
        class_distribution={k: int(v) for k, v in dist.items()},
        baseline_accuracy=round(base_acc, 4),
        baseline_balanced_accuracy=round(base_bal, 4),
        baseline_macro_f1=round(float(base_f1), 4),
    )
