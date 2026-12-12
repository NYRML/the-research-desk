"""Macroeconomic Research Agent: interprets World Bank macro indicators."""

from __future__ import annotations

from app.agents.schemas import AgentFinding
from app.providers.macro import MacroDataResult
from app.schemas import AgentStatus, DataFreshness


def run_macro_agent(macro: MacroDataResult) -> AgentFinding:
    """Interpret macroeconomic indicators while respecting publication lag."""
    if macro.data_freshness == DataFreshness.UNAVAILABLE and not macro.indicators:
        return AgentFinding(
            agent_name="Macroeconomic Agent",
            status=AgentStatus.FAILED,
            data_sources=[macro.provider],
            retrieved_at=macro.retrieved_at,
            data_freshness=macro.data_freshness,
            confidence_score=0.0,
            confidence_explanation="Macroeconomic analysis could not run because indicators are unavailable.",
            missing_information=["GDP growth", "Inflation", "Interest rate", "Unemployment"],
            error=macro.error or "Macroeconomic data unavailable.",
        )

    key_findings: list[str] = []
    positive: list[str] = []
    negative: list[str] = []

    for ind in macro.indicators:
        if ind.value is None:
            continue
        key_findings.append(f"{ind.name} ({ind.observation_date}): {ind.value}%.")
        if ind.key == "gdp_growth_pct":
            if ind.value >= 3.0:
                positive.append(f"Supportive GDP growth ({ind.value}% in {ind.observation_date}).")
            elif ind.value < 1.0:
                negative.append(f"Sluggish GDP growth ({ind.value}% in {ind.observation_date}).")
        elif ind.key == "inflation_cpi_pct":
            if ind.value > 5.0:
                negative.append(f"Elevated CPI inflation ({ind.value}% in {ind.observation_date}).")
            elif 1.5 <= ind.value <= 4.0:
                positive.append(f"Moderate CPI inflation ({ind.value}% in {ind.observation_date}).")

    avail = len(macro.indicators) - len(macro.unavailable_indicators)
    total = max(1, len(macro.indicators))
    confidence = round((avail / total) * 80.0, 1)

    return AgentFinding(
        agent_name="Macroeconomic Agent",
        status=AgentStatus.COMPLETED,
        key_findings=key_findings or ["No recent non-null macro observations available."],
        positive_evidence=positive,
        negative_evidence=negative,
        risks=[
            "World Bank macro series are annual/historical and lag real-time central bank policy.",
        ],
        data_sources=[macro.provider],
        retrieved_at=macro.retrieved_at,
        data_freshness=macro.data_freshness,
        confidence_score=confidence,
        confidence_explanation=f"{avail}/{total} macro indicators available for {macro.country_code}.",
        missing_information=macro.unavailable_indicators,
        error=macro.error,
        raw_data={
            "provider": macro.provider,
            "is_demo": macro.is_demo,
            "country_code": macro.country_code,
            "indicators": [i.model_dump() for i in macro.indicators],
            "unavailable_indicators": macro.unavailable_indicators,
        },
    )
