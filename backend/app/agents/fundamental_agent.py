"""Fundamental Research Agent: deterministic evaluation of company financials."""

from __future__ import annotations

from app.agents.schemas import AgentFinding
from app.providers.fundamentals import FundamentalDataResult
from app.schemas import AgentStatus


def run_fundamental_agent(fund: FundamentalDataResult) -> AgentFinding:
    """Evaluate fundamental metrics without inventing missing values."""
    if fund.metrics is None:
        return AgentFinding(
            agent_name="Fundamental Research Agent",
            status=AgentStatus.FAILED,
            data_sources=[fund.provider],
            retrieved_at=fund.retrieved_at,
            data_freshness=fund.data_freshness,
            confidence_score=0.0,
            confidence_explanation="Fundamental analysis could not run because metrics are unavailable.",
            missing_information=["Financial statements and valuation ratios"],
            error=fund.error or "Fundamental data unavailable.",
        )

    m = fund.metrics
    key_findings: list[str] = []
    positive: list[str] = []
    negative: list[str] = []

    if m.revenue_growth_pct is not None:
        key_findings.append(f"Revenue growth: {m.revenue_growth_pct}%.")
        if m.revenue_growth_pct > 5.0:
            positive.append(f"Positive revenue growth of {m.revenue_growth_pct}%.")
        elif m.revenue_growth_pct < 0:
            negative.append(f"Negative revenue growth of {m.revenue_growth_pct}%.")

    if m.net_margin_pct is not None:
        key_findings.append(f"Net profit margin: {m.net_margin_pct}%.")
        if m.net_margin_pct >= 10.0:
            positive.append(f"Healthy net margin at {m.net_margin_pct}%.")
        elif m.net_margin_pct < 0:
            negative.append(f"Negative net margin at {m.net_margin_pct}%.")

    if m.free_cashflow is not None:
        if m.free_cashflow > 0:
            positive.append(f"Positive free cash flow ({m.free_cashflow:,.0f} {fund.currency}).")
        else:
            negative.append(f"Negative free cash flow ({m.free_cashflow:,.0f} {fund.currency}).")

    if m.total_debt is not None and m.total_cash is not None:
        if m.total_cash >= m.total_debt:
            positive.append("Total cash exceeds total debt.")
        else:
            negative.append("Total debt exceeds total cash.")

    if m.pe_ratio is not None:
        key_findings.append(f"Trailing P/E ratio: {m.pe_ratio}.")
        if m.pe_ratio > 40:
            negative.append(f"Elevated P/E valuation multiple ({m.pe_ratio}).")

    total_fields = 13
    available_count = total_fields - len(m.unavailable_fields)
    confidence = round((available_count / total_fields) * 90.0, 1)

    return AgentFinding(
        agent_name="Fundamental Research Agent",
        status=AgentStatus.COMPLETED,
        key_findings=key_findings or ["Partial fundamental metrics retrieved."],
        positive_evidence=positive,
        negative_evidence=negative,
        risks=[
            "Reported fundamentals are historical and may not reflect current-quarter changes.",
            "Missing fields are excluded rather than estimated.",
        ],
        data_sources=[fund.provider],
        retrieved_at=fund.retrieved_at,
        data_freshness=fund.data_freshness,
        confidence_score=confidence,
        confidence_explanation=f"{available_count}/{total_fields} fundamental fields available.",
        missing_information=m.unavailable_fields,
        raw_data={
            "provider": fund.provider,
            "is_demo": fund.is_demo,
            "currency": fund.currency,
            "metrics": m.model_dump(),
        },
    )
