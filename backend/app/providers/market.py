"""Market data provider supporting yfinance (live) and deterministic demo fixtures."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import logging
from typing import Any, Optional

import numpy as np
import pandas as pd
import yfinance as yf
from pydantic import BaseModel, Field

from app.schemas import AnalysisPeriod, DataFreshness, Exchange, normalize_ticker

logger = logging.getLogger(__name__)

PERIOD_TO_TRADING_DAYS: dict[AnalysisPeriod, int] = {
    AnalysisPeriod.THREE_MONTHS: 63,
    AnalysisPeriod.SIX_MONTHS: 126,
    AnalysisPeriod.ONE_YEAR: 252,
    AnalysisPeriod.TWO_YEARS: 504,
    AnalysisPeriod.FIVE_YEARS: 1260,
}

REQUIRED_OHLCV_COLUMNS = ("Open", "High", "Low", "Close", "Volume")


class MarketDataError(Exception):
    """Raised when market data retrieval or validation fails."""


class OHLCVBar(BaseModel):
    """Single OHLCV bar."""

    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    daily_return: Optional[float] = None


class MarketIndicators(BaseModel):
    """Deterministic technical and return indicators."""

    latest_close: float
    previous_close: Optional[float] = None
    daily_return_pct: Optional[float] = None
    cumulative_return_pct: Optional[float] = None
    sma_20: Optional[float] = None
    sma_50: Optional[float] = None
    rsi_14: Optional[float] = None
    macd: Optional[float] = None
    macd_signal: Optional[float] = None
    macd_histogram: Optional[float] = None
    volatility_20d_annualized_pct: Optional[float] = None
    avg_volume_20d: Optional[float] = None


class MarketDataResult(BaseModel):
    """Standardized market data provider output."""

    provider: str
    original_ticker: str
    normalized_ticker: str
    exchange: Exchange
    period: AnalysisPeriod
    data_freshness: DataFreshness
    is_demo: bool
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    row_count: int
    currency: str = "UNKNOWN"
    indicators: Optional[MarketIndicators] = None
    bars: list[OHLCVBar] = Field(default_factory=list)
    error: Optional[str] = None


def _compute_rsi(close: pd.Series, window: int = 14) -> Optional[float]:
    if len(close) < window + 1:
        return None
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)
    avg_gain = gain.rolling(window=window, min_periods=window).mean()
    avg_loss = loss.rolling(window=window, min_periods=window).mean()
    last_gain = avg_gain.iloc[-1]
    last_loss = avg_loss.iloc[-1]
    if pd.isna(last_gain) or pd.isna(last_loss):
        return None
    if last_loss == 0:
        return 100.0 if last_gain > 0 else 50.0
    rs = last_gain / last_loss
    return round(float(100.0 - (100.0 / (1.0 + rs))), 2)


def compute_indicators(df: pd.DataFrame) -> tuple[MarketIndicators, list[OHLCVBar]]:
    """Validate OHLCV DataFrame and compute deterministic indicators."""
    if df is None or df.empty:
        raise MarketDataError("No OHLCV data returned.")

    missing_cols = [c for c in REQUIRED_OHLCV_COLUMNS if c not in df.columns]
    if missing_cols:
        raise MarketDataError(f"Missing required OHLCV columns: {missing_cols}")

    clean = df[list(REQUIRED_OHLCV_COLUMNS)].dropna(subset=["Close"]).copy()
    if len(clean) < 2:
        raise MarketDataError("Insufficient market data: at least 2 valid close prices are required.")

    close = clean["Close"].astype(float)
    returns = close.pct_change()

    latest_close = round(float(close.iloc[-1]), 4)
    prev_close = round(float(close.iloc[-2]), 4)
    daily_ret = round(float(returns.iloc[-1] * 100.0), 4) if pd.notna(returns.iloc[-1]) else None
    cum_ret = round(float(((close.iloc[-1] / close.iloc[0]) - 1.0) * 100.0), 4)

    sma_20 = round(float(close.rolling(20).mean().iloc[-1]), 4) if len(close) >= 20 else None
    sma_50 = round(float(close.rolling(50).mean().iloc[-1]), 4) if len(close) >= 50 else None
    rsi_14 = _compute_rsi(close, 14)

    macd_val = macd_sig = macd_hist = None
    if len(close) >= 26:
        ema_12 = close.ewm(span=12, adjust=False).mean()
        ema_26 = close.ewm(span=26, adjust=False).mean()
        macd_series = ema_12 - ema_26
        signal_series = macd_series.ewm(span=9, adjust=False).mean()
        macd_val = round(float(macd_series.iloc[-1]), 4)
        macd_sig = round(float(signal_series.iloc[-1]), 4)
        macd_hist = round(float((macd_series - signal_series).iloc[-1]), 4)

    vol_20d = None
    if len(returns.dropna()) >= 20:
        vol_20d = round(float(returns.rolling(20).std().iloc[-1] * np.sqrt(252) * 100.0), 4)

    avg_vol_20d = (
        round(float(clean["Volume"].astype(float).rolling(20).mean().iloc[-1]), 2)
        if len(clean) >= 20
        else None
    )

    bars: list[OHLCVBar] = []
    for idx, row in clean.iterrows():
        dt_str = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)[:10]
        r_val = returns.loc[idx]
        bars.append(
            OHLCVBar(
                date=dt_str,
                open=round(float(row["Open"]), 4),
                high=round(float(row["High"]), 4),
                low=round(float(row["Low"]), 4),
                close=round(float(row["Close"]), 4),
                volume=int(row["Volume"]) if pd.notna(row["Volume"]) else 0,
                daily_return=round(float(r_val * 100.0), 4) if pd.notna(r_val) else None,
            )
        )

    indicators = MarketIndicators(
        latest_close=latest_close,
        previous_close=prev_close,
        daily_return_pct=daily_ret,
        cumulative_return_pct=cum_ret,
        sma_20=sma_20,
        sma_50=sma_50,
        rsi_14=rsi_14,
        macd=macd_val,
        macd_signal=macd_sig,
        macd_histogram=macd_hist,
        volatility_20d_annualized_pct=vol_20d,
        avg_volume_20d=avg_vol_20d,
    )
    return indicators, bars


def _generate_demo_dataframe(normalized_ticker: str, period: AnalysisPeriod) -> pd.DataFrame:
    """Generate deterministic sample OHLCV data for offline demo mode."""
    n_days = PERIOD_TO_TRADING_DAYS[period]
    seed_bytes = hashlib.sha256(f"{normalized_ticker}:{period.value}".encode()).digest()
    seed = int.from_bytes(seed_bytes[:4], "big")
    rng = np.random.default_rng(seed)

    base_price = 2500.0 if normalized_ticker.endswith(".NS") else 180.0
    daily_returns = rng.normal(loc=0.0004, scale=0.015, size=n_days)
    closes = base_price * np.cumprod(1.0 + daily_returns)
    opens = closes * (1.0 + rng.normal(0.0, 0.004, size=n_days))
    highs = np.maximum(opens, closes) * (1.0 + np.abs(rng.normal(0.0, 0.006, size=n_days)))
    lows = np.minimum(opens, closes) * (1.0 - np.abs(rng.normal(0.0, 0.006, size=n_days)))
    volumes = rng.integers(500_000, 5_000_000, size=n_days)

    end_date = datetime(2026, 12, 11, tzinfo=timezone.utc)
    dates = pd.bdate_range(end=end_date, periods=n_days)
    return pd.DataFrame(
        {
            "Open": opens,
            "High": highs,
            "Low": lows,
            "Close": closes,
            "Volume": volumes,
        },
        index=dates,
    )


def fetch_market_data(
    ticker: str,
    exchange: Exchange,
    period: AnalysisPeriod,
    *,
    demo_mode: bool = False,
    timeout_seconds: int = 10,
) -> MarketDataResult:
    """Fetch and validate market data from yfinance or deterministic demo fixtures."""
    norm_ticker = normalize_ticker(ticker, exchange)
    currency = "INR" if exchange == Exchange.NSE else "USD"

    if demo_mode:
        df = _generate_demo_dataframe(norm_ticker, period)
        indicators, bars = compute_indicators(df)
        return MarketDataResult(
            provider="demo_fixture",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            period=period,
            data_freshness=DataFreshness.SAMPLE,
            is_demo=True,
            row_count=len(bars),
            currency=currency,
            indicators=indicators,
            bars=bars,
        )

    try:
        yf_ticker: Any = yf.Ticker(norm_ticker)
        df = yf_ticker.history(period=period.value, timeout=timeout_seconds)
        indicators, bars = compute_indicators(df)
        return MarketDataResult(
            provider="yfinance",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            period=period,
            data_freshness=DataFreshness.DELAYED,
            is_demo=False,
            row_count=len(bars),
            currency=currency,
            indicators=indicators,
            bars=bars,
        )
    except MarketDataError as exc:
        logger.warning("Market data validation error for %s: %s", norm_ticker, exc)
        return MarketDataResult(
            provider="yfinance",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            period=period,
            data_freshness=DataFreshness.UNAVAILABLE,
            is_demo=False,
            row_count=0,
            currency=currency,
            error=str(exc),
        )
    except Exception as exc:
        logger.error("Market data provider failure for %s: %s", norm_ticker, exc)
        return MarketDataResult(
            provider="yfinance",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            period=period,
            data_freshness=DataFreshness.UNAVAILABLE,
            is_demo=False,
            row_count=0,
            currency=currency,
            error=f"Provider request failed: {exc}",
        )
