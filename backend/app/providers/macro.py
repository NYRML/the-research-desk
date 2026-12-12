"""Macroeconomic data provider using public World Bank APIs."""

from __future__ import annotations

from datetime import datetime, timezone
import logging
from typing import Optional

import httpx
from pydantic import BaseModel, Field

from app.schemas import DataFreshness, Exchange

logger = logging.getLogger(__name__)

WORLD_BANK_BASE = "https://api.worldbank.org/v2/country/{country}/indicator/{indicator}"

INDICATORS: dict[str, tuple[str, str]] = {
    "gdp_growth_pct": ("NY.GDP.MKTP.KD.ZG", "GDP growth (annual %)"),
    "inflation_cpi_pct": ("FP.CPI.TOTL.ZG", "Inflation, consumer prices (annual %)"),
    "real_interest_rate_pct": ("FR.INR.RINR", "Real interest rate (%)"),
    "unemployment_pct": ("SL.UEM.TOTL.ZS", "Unemployment, total (% of labor force)"),
}


class MacroIndicatorValue(BaseModel):
    """Single macroeconomic indicator observation."""

    key: str
    name: str
    value: Optional[float] = None
    observation_date: Optional[str] = None
    source: str = "World Bank API"
    note: Optional[str] = None


class MacroDataResult(BaseModel):
    """Standardized macroeconomic provider output."""

    provider: str
    country_code: str
    exchange: Exchange
    data_freshness: DataFreshness
    is_demo: bool
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    indicators: list[MacroIndicatorValue] = Field(default_factory=list)
    unavailable_indicators: list[str] = Field(default_factory=list)
    error: Optional[str] = None


def _country_for_exchange(exchange: Exchange) -> str:
    return "IND" if exchange == Exchange.NSE else "USA"


def _demo_macro(country: str) -> list[MacroIndicatorValue]:
    if country == "IND":
        values = {
            "gdp_growth_pct": (6.8, "2025"),
            "inflation_cpi_pct": (4.9, "2025"),
            "real_interest_rate_pct": (2.1, "2025"),
            "unemployment_pct": (4.2, "2025"),
        }
    else:
        values = {
            "gdp_growth_pct": (2.5, "2025"),
            "inflation_cpi_pct": (2.9, "2025"),
            "real_interest_rate_pct": (1.8, "2025"),
            "unemployment_pct": (4.0, "2025"),
        }
    return [
        MacroIndicatorValue(
            key=k,
            name=name,
            value=values[k][0],
            observation_date=values[k][1],
            source="Demo Fixture (World Bank schema)",
        )
        for k, (_, name) in INDICATORS.items()
    ]


def fetch_macro_data(
    exchange: Exchange,
    *,
    demo_mode: bool = False,
    timeout_seconds: int = 8,
) -> MacroDataResult:
    """Fetch macroeconomic indicators from World Bank API or demo fixtures."""
    country = _country_for_exchange(exchange)

    if demo_mode:
        return MacroDataResult(
            provider="demo_fixture",
            country_code=country,
            exchange=exchange,
            data_freshness=DataFreshness.SAMPLE,
            is_demo=True,
            indicators=_demo_macro(country),
        )

    results: list[MacroIndicatorValue] = []
    unavailable: list[str] = []
    errors: list[str] = []

    try:
        with httpx.Client(timeout=timeout_seconds) as client:
            for key, (code, name) in INDICATORS.items():
                url = WORLD_BANK_BASE.format(country=country, indicator=code)
                try:
                    resp = client.get(url, params={"format": "json", "per_page": 10})
                    resp.raise_for_status()
                    payload = resp.json()
                    series = payload[1] if isinstance(payload, list) and len(payload) > 1 else []
                    obs = next((row for row in (series or []) if row.get("value") is not None), None)
                    if obs is None:
                        unavailable.append(key)
                        results.append(
                            MacroIndicatorValue(
                                key=key,
                                name=name,
                                value=None,
                                observation_date=None,
                                note="No recent non-null observation returned by World Bank API.",
                            )
                        )
                    else:
                        results.append(
                            MacroIndicatorValue(
                                key=key,
                                name=name,
                                value=round(float(obs["value"]), 3),
                                observation_date=str(obs.get("date") or ""),
                            )
                        )
                except Exception as exc:
                    unavailable.append(key)
                    errors.append(f"{key}: {exc}")
                    results.append(
                        MacroIndicatorValue(
                            key=key,
                            name=name,
                            value=None,
                            note=f"Unavailable ({exc})",
                        )
                    )
    except Exception as exc:
        logger.error("Macro provider client failure: %s", exc)
        return MacroDataResult(
            provider="world_bank",
            country_code=country,
            exchange=exchange,
            data_freshness=DataFreshness.UNAVAILABLE,
            is_demo=False,
            error=f"Macro provider failed: {exc}",
        )

    has_any = len(unavailable) < len(INDICATORS)
    return MacroDataResult(
        provider="world_bank",
        country_code=country,
        exchange=exchange,
        data_freshness=DataFreshness.HISTORICAL if has_any else DataFreshness.UNAVAILABLE,
        is_demo=False,
        indicators=results,
        unavailable_indicators=unavailable,
        error="; ".join(errors) if errors else None,
    )
