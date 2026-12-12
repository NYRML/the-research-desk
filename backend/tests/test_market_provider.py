"""Focused tests for Milestone 2A Market Data Provider."""

from unittest.mock import MagicMock, patch
import pandas as pd
import pytest

from app.providers.market import MarketDataError, compute_indicators, fetch_market_data
from app.schemas import AnalysisPeriod, DataFreshness, Exchange


def test_demo_fixture_is_deterministic_and_labeled_sample() -> None:
    res1 = fetch_market_data("RELIANCE", Exchange.NSE, AnalysisPeriod.THREE_MONTHS, demo_mode=True)
    res2 = fetch_market_data("RELIANCE", Exchange.NSE, AnalysisPeriod.THREE_MONTHS, demo_mode=True)

    assert res1.is_demo is True
    assert res1.data_freshness == DataFreshness.SAMPLE
    assert res1.provider == "demo_fixture"
    assert res1.normalized_ticker == "RELIANCE.NS"
    assert res1.currency == "INR"
    assert res1.row_count == 63
    assert res1.indicators is not None
    assert res1.indicators.latest_close == res2.indicators.latest_close
    assert res1.indicators.rsi_14 is not None
    assert res1.indicators.sma_20 is not None
    assert res1.indicators.macd is not None
    assert res1.indicators.volatility_20d_annualized_pct is not None


def test_live_yfinance_success_is_labeled_delayed() -> None:
    dates = pd.bdate_range("2026-01-01", periods=30)
    df = pd.DataFrame(
        {
            "Open": [100.0 + i for i in range(30)],
            "High": [102.0 + i for i in range(30)],
            "Low": [99.0 + i for i in range(30)],
            "Close": [101.0 + i for i in range(30)],
            "Volume": [1_000_000] * 30,
        },
        index=dates,
    )
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = df

    with patch("app.providers.market.yf.Ticker", return_value=mock_ticker) as patched:
        res = fetch_market_data("AAPL", Exchange.NASDAQ, AnalysisPeriod.THREE_MONTHS, demo_mode=False)
        patched.assert_called_once_with("AAPL")

    assert res.is_demo is False
    assert res.data_freshness == DataFreshness.DELAYED
    assert res.provider == "yfinance"
    assert res.error is None
    assert res.row_count == 30
    assert res.indicators is not None
    assert res.indicators.latest_close == 130.0


def test_missing_or_insufficient_data_returns_unavailable() -> None:
    mock_ticker = MagicMock()
    mock_ticker.history.return_value = pd.DataFrame()

    with patch("app.providers.market.yf.Ticker", return_value=mock_ticker):
        res = fetch_market_data("INVALID", Exchange.NSE, AnalysisPeriod.ONE_YEAR, demo_mode=False)

    assert res.is_demo is False
    assert res.data_freshness == DataFreshness.UNAVAILABLE
    assert res.indicators is None
    assert res.error is not None
    assert "No OHLCV data" in res.error


def test_compute_indicators_rejects_missing_columns() -> None:
    df = pd.DataFrame({"Close": [100.0, 101.0]})
    with pytest.raises(MarketDataError, match="Missing required OHLCV columns"):
        compute_indicators(df)


def test_provider_timeout_or_exception_handled_gracefully() -> None:
    mock_ticker = MagicMock()
    mock_ticker.history.side_effect = TimeoutError("Read timed out")

    with patch("app.providers.market.yf.Ticker", return_value=mock_ticker):
        res = fetch_market_data("TCS", Exchange.NSE, AnalysisPeriod.SIX_MONTHS, demo_mode=False)

    assert res.data_freshness == DataFreshness.UNAVAILABLE
    assert res.indicators is None
    assert "Read timed out" in (res.error or "")
