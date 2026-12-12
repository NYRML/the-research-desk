"""Market Research Agent: deterministic technical & price-trend analysis."""

from __future__ import annotations

from app.agents.schemas import AgentFinding
from app.providers.market import MarketDataResult
from app.schemas import AgentStatus


def run_market_agent(market: MarketDataResult) -> AgentFinding:
    """Analyze market data and produce structured technical findings."""
    if market.error or market.indicators is None:
        return AgentFinding(
            agent_name="Market Data Agent",
            status=AgentStatus.FAILED,
            data_sources=[market.provider],
            retrieved_at=market.retrieved_at,
            data_freshness=market.data_freshness,
            confidence_score=0.0,
            confidence_explanation="Analysis could not run because market data is unavailable.",
            missing_information=["OHLCV price history"],
            error=market.error or "Market data unavailable.",
        )

    ind = market.indicators
    key_findings = [
        f"Latest close: {ind.latest_close} {market.currency} ({market.row_count} trading bars).",
        f"Cumulative period return: {ind.cumulative_return_pct}%.",
    ]
    positive: list[str] = []
    negative: list[str] = []
    missing: list[str] = []

    if ind.sma_20 is not None:
        if ind.latest_close > ind.sma_20:
            positive.append(f"Price ({ind.latest_close}) is above 20-day SMA ({ind.sma_20}).")
        else:
            negative.append(f"Price ({ind.latest_close}) is below 20-day SMA ({ind.sma_20}).")
    else:
        missing.append("SMA-20 (insufficient bars)")

    if ind.sma_50 is not None:
        if ind.latest_close > ind.sma_50:
            positive.append(f"Price ({ind.latest_close}) is above 50-day SMA ({ind.sma_50}).")
        else:
            negative.append(f"Price ({ind.latest_close}) is below 50-day SMA ({ind.sma_50}).")
    else:
        missing.append("SMA-50 (insufficient bars)")

    if ind.rsi_14 is not None:
        key_findings.append(f"RSI(14) is {ind.rsi_14}.")
        if ind.rsi_14 >= 70:
            negative.append(f"RSI(14) at {ind.rsi_14} indicates potentially overbought conditions.")
        elif ind.rsi_14 <= 30:
            positive.append(f"RSI(14) at {ind.rsi_14} indicates potentially oversold conditions.")
    else:
        missing.append("RSI-14")

    if ind.macd is not None and ind.macd_signal is not None:
        if ind.macd > ind.macd_signal:
            positive.append(f"MACD ({ind.macd}) is above signal line ({ind.macd_signal}).")
        else:
            negative.append(f"MACD ({ind.macd}) is below signal line ({ind.macd_signal}).")
    else:
        missing.append("MACD(12,26,9)")

    if ind.volatility_20d_annualized_pct is not None:
        key_findings.append(f"20-day annualized volatility: {ind.volatility_20d_annualized_pct}%.")

    risks = [
        "Technical indicators are lagging/coincident and do not guarantee future price direction.",
        "Single-stock volatility can spike around earnings or macro events.",
    ]

    confidence = 85.0 if not missing else max(40.0, 85.0 - 10.0 * len(missing))
    return AgentFinding(
        agent_name="Market Data Agent",
        status=AgentStatus.COMPLETED,
        key_findings=key_findings,
        positive_evidence=positive,
        negative_evidence=negative,
        risks=risks,
        data_sources=[market.provider],
        retrieved_at=market.retrieved_at,
        data_freshness=market.data_freshness,
        confidence_score=confidence,
        confidence_explanation=(
            f"Deterministic calculation on {market.row_count} OHLCV bars; "
            f"{len(missing)} optional indicator(s) unavailable."
        ),
        missing_information=missing,
        raw_data={
            "provider": market.provider,
            "is_demo": market.is_demo,
            "currency": market.currency,
            "row_count": market.row_count,
            "indicators": ind.model_dump(),
            "bars": [b.model_dump() for b in market.bars[-30:]],
        },
    )
