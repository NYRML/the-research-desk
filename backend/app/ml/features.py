"""Strictly causal feature engineering from daily OHLCV data."""

from __future__ import annotations

import numpy as np
import pandas as pd

FEATURE_COLUMNS: list[str] = [
    "ret_1d",
    "ret_5d",
    "ret_10d",
    "ret_20d",
    "sma_20",
    "sma_50",
    "price_to_sma20",
    "price_to_sma50",
    "rsi_14",
    "macd",
    "macd_diff",
    "vol_20d",
    "volume_change_1d",
    "volume_rel_20d",
    "hl_range_rel_close",
]


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Compute causal technical features using only data on or before each date.

    Expects columns: Open, High, Low, Close, Volume, sorted chronologically.
    """
    out = pd.DataFrame(index=df.index)
    close = df["Close"].astype(float)
    high = df["High"].astype(float)
    low = df["Low"].astype(float)
    volume = df["Volume"].astype(float)

    # Lagged returns
    out["ret_1d"] = close.pct_change(1)
    out["ret_5d"] = close.pct_change(5)
    out["ret_10d"] = close.pct_change(10)
    out["ret_20d"] = close.pct_change(20)

    # Moving averages & ratios
    sma_20 = close.rolling(20, min_periods=20).mean()
    sma_50 = close.rolling(50, min_periods=50).mean()
    out["sma_20"] = sma_20
    out["sma_50"] = sma_50
    out["price_to_sma20"] = (close / sma_20) - 1.0
    out["price_to_sma50"] = (close / sma_50) - 1.0

    # RSI 14
    delta = close.diff()
    gain = delta.clip(lower=0.0).rolling(14, min_periods=14).mean()
    loss = (-delta.clip(upper=0.0)).rolling(14, min_periods=14).mean()
    rs = gain / loss.replace(0.0, np.nan)
    out["rsi_14"] = 100.0 - (100.0 / (1.0 + rs))
    out.loc[(loss == 0.0) & (gain > 0.0), "rsi_14"] = 100.0
    out.loc[(loss == 0.0) & (gain == 0.0), "rsi_14"] = 50.0

    # MACD (12, 26, 9)
    ema_12 = close.ewm(span=12, adjust=False).mean()
    ema_26 = close.ewm(span=26, adjust=False).mean()
    macd = ema_12 - ema_26
    signal = macd.ewm(span=9, adjust=False).mean()
    out["macd"] = macd
    out["macd_diff"] = macd - signal

    # 20-day rolling volatility
    out["vol_20d"] = out["ret_1d"].rolling(20, min_periods=20).std()

    # Volume features
    out["volume_change_1d"] = volume.pct_change(1)
    vol_sma_20 = volume.rolling(20, min_periods=20).mean()
    out["volume_rel_20d"] = volume / vol_sma_20.replace(0.0, np.nan)

    # Intraday range relative to close
    out["hl_range_rel_close"] = (high - low) / close.replace(0.0, np.nan)

    # Replace infinities with NaN (never forward-fill future info)
    out = out.replace([np.inf, -np.inf], np.nan)
    return out
