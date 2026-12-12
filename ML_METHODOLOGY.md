# ML_METHODOLOGY.md — Machine Learning Pipeline

## 1. Problem Formulation
- **Task:** Classical supervised 3-class market-direction classification (not price regression, not an LLM).
- **Target:** Forward 5-trading-day return $r_{t+5} = \frac{P_{t+5} - P_t}{P_t}$:
  - **Positive (`2`):** $r_{t+5} > +\tau_{\text{pos}}$ (default `+0.015`, i.e., +1.5%)
  - **Negative (`0`):** $r_{t+5} < \tau_{\text{neg}}$ (default `-0.015`, i.e., -1.5%)
  - **Neutral (`1`):** $\tau_{\text{neg}} \le r_{t+5} \le \tau_{\text{pos}}$
  - Thresholds are configurable via `ML_POS_THRESHOLD` and `ML_NEG_THRESHOLD`.

## 2. Features (Strictly Causal / Prediction-Time Available)
- Lagged returns (1d, 2d, 5d, 10d, 20d)
- Moving average ratios (`Close / SMA_10`, `Close / SMA_20`, `SMA_10 / SMA_50`)
- RSI (14-day)
- MACD & MACD Signal histogram
- Rolling volatility (10-day, 20-day annualized/daily std)
- Volume change & volume ratio vs 20-day average
- Benchmark return (e.g., NIFTY 50 `^NSEI` or S&P 500 `^GSPC` when available)

## 3. Leakage Prevention & Validation
1. **Chronological Split:** Never random-shuffle time-series rows. Train on earlier dates, test on later dates.
2. **Boundary Embargo / Purge:** Drop the last `horizon` (5) rows of the training fold before the test start date so forward-return labels do not overlap into the test window.
3. **Hyperparameter Tuning:** Performed strictly within the training split using `TimeSeriesSplit`.
4. **Minimum Sample Guard:** If cleaned samples are insufficient (e.g., `< 120` rows), return an explicit `model_unavailable` state instead of fabricating metrics.

## 4. Candidate Models & Metrics
- **Baseline:** Majority-class (`DummyClassifier(strategy="most_frequent")`)
- **Linear:** `LogisticRegression` (with `StandardScaler`)
- **Tree Ensemble:** `RandomForestClassifier`
- **Gradient Boosting (optional):** `XGBClassifier` (if supported on Apple Silicon)

**Reported Metrics (on untouched test set):**
- Accuracy, Macro Precision, Macro Recall, Macro F1-score
- Multi-class ROC-AUC (OVR, when all classes are present in test set) & PR-AUC
- Confusion Matrix
- Brier Score (probability calibration quality)
- Baseline comparison delta

## 5. Limitations
- Historical technical patterns do not guarantee future returns.
- Short-horizon equity returns have a low signal-to-noise ratio.
- Model outputs are decision-support signals, never trading advice.
