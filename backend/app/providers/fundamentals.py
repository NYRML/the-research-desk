"""Fundamental data provider using yfinance with honest missing-field handling."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Any, Optional

import yfinance as yf
from pydantic import BaseModel, Field

from app.schemas import DataFreshness, Exchange, normalize_ticker

logger = logging.getLogger(__name__)


class FundamentalMetrics(BaseModel):
    """Normalized fundamental metrics; unavailable fields remain None."""

    total_revenue: Optional[float] = None
    revenue_growth_pct: Optional[float] = None
    gross_margin_pct: Optional[float] = None
    operating_margin_pct: Optional[float] = None
    net_margin_pct: Optional[float] = None
    net_income: Optional[float] = None
    total_debt: Optional[float] = None
    total_cash: Optional[float] = None
    operating_cashflow: Optional[float] = None
    free_cashflow: Optional[float] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    market_cap: Optional[float] = None
    unavailable_fields: list[str] = Field(default_factory=list)


class FundamentalDataResult(BaseModel):
    """Standardized fundamental data provider output."""

    provider: str
    original_ticker: str
    normalized_ticker: str
    exchange: Exchange
    data_freshness: DataFreshness
    is_demo: bool
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    currency: str = "UNKNOWN"
    metrics: Optional[FundamentalMetrics] = None
    error: Optional[str] = None


def _to_float(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        num = float(val)
        return None if num != num else num  # NaN check
    except (TypeError, ValueError):
        return None


def _to_pct(val: Any) -> Optional[float]:
    num = _to_float(val)
    return round(num * 100.0, 2) if num is not None else None


def _extract_metrics(info: dict[str, Any]) -> FundamentalMetrics:
    field_map = {
        "total_revenue": _to_float(info.get("totalRevenue")),
        "revenue_growth_pct": _to_pct(info.get("revenueGrowth")),
        "gross_margin_pct": _to_pct(info.get("grossMargins")),
        "operating_margin_pct": _to_pct(info.get("operatingMargins")),
        "net_margin_pct": _to_pct(info.get("profitMargins")),
        "net_income": _to_float(info.get("netIncomeToCommon")),
        "total_debt": _to_float(info.get("totalDebt")),
        "total_cash": _to_float(info.get("totalCash")),
        "operating_cashflow": _to_float(info.get("operatingCashflow")),
        "free_cashflow": _to_float(info.get("freeCashflow")),
        "pe_ratio": _to_float(info.get("trailingPE")),
        "pb_ratio": _to_float(info.get("priceToBook")),
        "market_cap": _to_float(info.get("marketCap")),
    }
    unavailable = [k for k, v in field_map.items() if v is None]
    return FundamentalMetrics(**field_map, unavailable_fields=unavailable)


def _demo_metrics() -> FundamentalMetrics:
    return FundamentalMetrics(
        total_revenue=125_000_000_000.0,
        revenue_growth_pct=8.4,
        gross_margin_pct=42.1,
        operating_margin_pct=18.6,
        net_margin_pct=12.4,
        net_income=15_500_000_000.0,
        total_debt=28_000_000_000.0,
        total_cash=19_500_000_000.0,
        operating_cashflow=21_000_000_000.0,
        free_cashflow=14_200_000_000.0,
        pe_ratio=24.5,
        pb_ratio=3.8,
        market_cap=380_000_000_000.0,
        unavailable_fields=[],
    )


def fetch_fundamental_data(
    ticker: str,
    exchange: Exchange,
    *,
    demo_mode: bool = False,
) -> FundamentalDataResult:
    """Fetch and normalize company fundamentals from yfinance or demo fixtures."""
    norm_ticker = normalize_ticker(ticker, exchange)
    default_currency = "INR" if exchange == Exchange.NSE else "USD"

    if demo_mode:
        return FundamentalDataResult(
            provider="demo_fixture",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            data_freshness=DataFreshness.SAMPLE,
            is_demo=True,
            currency=default_currency,
            metrics=_demo_metrics(),
        )

    try:
        info = yf.Ticker(norm_ticker).info or {}
        if not isinstance(info, dict) or not info:
            return FundamentalDataResult(
                provider="yfinance",
                original_ticker=ticker,
                normalized_ticker=norm_ticker,
                exchange=exchange,
                data_freshness=DataFreshness.UNAVAILABLE,
                is_demo=False,
                currency=default_currency,
                error="No fundamental info returned by yfinance.",
            )

        metrics = _extract_metrics(info)
        currency = str(info.get("currency") or default_currency)
        has_any = len(metrics.unavailable_fields) < 13
        return FundamentalDataResult(
            provider="yfinance",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            data_freshness=DataFreshness.HISTORICAL if has_any else DataFreshness.UNAVAILABLE,
            is_demo=False,
            currency=currency,
            metrics=metrics if has_any else None,
            error=None if has_any else "All fundamental fields unavailable.",
        )
    except Exception as exc:
        logger.error("Fundamental provider failure for %s: %s", norm_ticker, exc)
        return FundamentalDataResult(
            provider="yfinance",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            data_freshness=DataFreshness.UNAVAILABLE,
            is_demo=False,
            currency=default_currency,
            error=f"Fundamental provider failed: {exc}",
        )
