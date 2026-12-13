# ML_METHODOLOGY.md — Machine Learning Pipeline

## 1. Problem Formulation
- **Task:** Classical supervised 3-class market-direction classification.
- **Target (`backend/app/ml/labels.py`):** Forward 5-trading-day return:
  - `BULLISH`: forward return `> +1%` (`+0.01`)
  - `BEARISH`: forward return `< -1%` (`-0.01`)
  - `NEUTRAL`: forward return between `-1%` and `+1%`
  - Rows without an observable 5-day future target are dropped.

## 2. Causal Features (`backend/app/ml/features.py`)
15 strictly causal features computed from data on or before each prediction date:
- Lagged returns: `ret_1d`, `ret_5d`, `ret_10d`, `ret_20d`
- Moving averages & ratios: `sma_20`, `sma_50`, `price_to_sma20`, `price_to_sma50`
- Momentum: `rsi_14`, `macd`, `macd_diff`
- Volatility: `vol_20d` (20-day rolling std of 1-day returns)
- Volume & range: `volume_change_1d`, `volume_rel_20d`, `hl_range_rel_close`

## 3. Chronological Splits & Leakage Prevention (`backend/app/ml/train.py`)
- Observations are sorted chronologically (never shuffled).
- Split: 60% train / 20% validation / 20% untouched test.
- **Purge Gap:** 5 observations are dropped at both split boundaries (`train|val` and `val|test`) to prevent overlapping 5-day forward-return labels from leaking across partitions.
- `StandardScaler` is fit strictly inside `sklearn.pipeline.Pipeline` on training data.
- Minimum 120 labeled rows required; shorter periods return `available=False` (`AgentStatus.UNAVAILABLE`).

## 4. Candidate Models & Evaluation (`backend/app/ml/evaluate.py`)
- **Candidates:** Majority-class (`DummyClassifier`), `LogisticRegression` (with `StandardScaler`, `class_weight="balanced"`), and `RandomForestClassifier` (`n_estimators=100`, `max_depth=5`, `min_samples_leaf=5`, `class_weight="balanced"`).
- **Selection:** Best model selected on validation macro F1 (with balanced accuracy tie-breaker), then retrained on train+val and evaluated once on the untouched test set.
- **Metrics:** Accuracy, balanced accuracy, macro precision/recall/F1, confusion matrix, per-class precision/recall/F1, test sample count, class distribution, and majority-baseline comparison.

## 5. Limitations
- `model_estimated_probabilities` are raw `predict_proba` outputs, not calibrated probabilities.
- Small test sample counts and class imbalance can affect macro metrics.
- Historical technical patterns do not guarantee future returns.
