"""FastAPI entrypoint for The Research Desk."""

from uuid import uuid4
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.providers.fundamentals import fetch_fundamental_data
from app.providers.macro import fetch_macro_data
from app.providers.market import fetch_market_data
from app.providers.news import fetch_news_data
from app.schemas import (
    AgentExecutionSummary,
    AgentStatus,
    DataFreshness,
    HealthResponse,
    ResearchRequest,
    ResearchResponse,
    normalize_ticker,
)

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="Multi-Agent AI Investment Research and Decision Support System",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse, tags=["system"])
def health_check() -> HealthResponse:
    """Return service health, active configuration mode, and feature flags."""
    return HealthResponse(
        app_name=settings.app_name,
        version=settings.app_version,
        demo_mode=settings.demo_mode,
        llm_provider=settings.llm_provider,
        feature_flags={
            "ENABLE_PEER_COMPARISON": settings.enable_peer_comparison,
            "ENABLE_PDF_EXPORT": settings.enable_pdf_export,
            "ENABLE_WATCHLIST": settings.enable_watchlist,
            "ENABLE_RISK_ALERTS": settings.enable_risk_alerts,
            "ENABLE_FUNDAMENTAL_AGENT": settings.enable_fundamental_agent,
            "ENABLE_MACRO_AGENT": settings.enable_macro_agent,
            "ENABLE_ML_MODEL": settings.enable_ml_model,
        },
    )


@app.post("/api/v1/research", response_model=ResearchResponse, tags=["research"])
def run_research(payload: ResearchRequest) -> ResearchResponse:
    """Research endpoint wired with Market, News, Fundamental, and Macro providers."""
    norm_ticker = normalize_ticker(payload.ticker, payload.exchange)
    agents: list[AgentExecutionSummary] = []

    # 1. Market Data Provider
    market_result = fetch_market_data(
        payload.ticker,
        payload.exchange,
        payload.period,
        demo_mode=settings.demo_mode,
    )
    if market_result.error or market_result.indicators is None:
        agents.append(
            AgentExecutionSummary(
                agent_name="Market Data Agent",
                status=AgentStatus.FAILED,
                data_freshness=market_result.data_freshness,
                retrieved_at=market_result.retrieved_at,
                summary=f"Market data unavailable for {norm_ticker}.",
                error=market_result.error,
            )
        )
    else:
        ind = market_result.indicators
        source_label = "DEMO fixture" if market_result.is_demo else "yfinance (delayed)"
        agents.append(
            AgentExecutionSummary(
                agent_name="Market Data Agent",
                status=AgentStatus.COMPLETED,
                data_freshness=market_result.data_freshness,
                retrieved_at=market_result.retrieved_at,
                summary=(
                    f"{source_label}: {market_result.row_count} bars | "
                    f"Close {ind.latest_close} {market_result.currency} | "
                    f"Cum. Return {ind.cumulative_return_pct}% | RSI(14) {ind.rsi_14}"
                ),
                data={
                    "provider": market_result.provider,
                    "is_demo": market_result.is_demo,
                    "currency": market_result.currency,
                    "row_count": market_result.row_count,
                    "indicators": ind.model_dump(),
                    "bars": [b.model_dump() for b in market_result.bars[-30:]],
                },
            )
        )

    # 2. News Provider
    news_result = fetch_news_data(
        payload.ticker,
        payload.exchange,
        demo_mode=settings.demo_mode,
    )
    if news_result.article_count == 0 and news_result.error:
        agents.append(
            AgentExecutionSummary(
                agent_name="News & Sentiment Agent",
                status=AgentStatus.FAILED,
                data_freshness=news_result.data_freshness,
                retrieved_at=news_result.retrieved_at,
                summary=f"News unavailable for {norm_ticker}.",
                error=news_result.error,
            )
        )
    else:
        agents.append(
            AgentExecutionSummary(
                agent_name="News & Sentiment Agent",
                status=AgentStatus.COMPLETED,
                data_freshness=news_result.data_freshness,
                retrieved_at=news_result.retrieved_at,
                summary=f"{news_result.provider}: {news_result.article_count} deduplicated articles.",
                error=news_result.error,
                data={
                    "provider": news_result.provider,
                    "is_demo": news_result.is_demo,
                    "article_count": news_result.article_count,
                    "articles": [a.model_dump() for a in news_result.articles],
                },
            )
        )

    # 3. Fundamental Provider
    if settings.enable_fundamental_agent:
        fund_result = fetch_fundamental_data(
            payload.ticker,
            payload.exchange,
            demo_mode=settings.demo_mode,
        )
        if fund_result.metrics is None:
            agents.append(
                AgentExecutionSummary(
                    agent_name="Fundamental Research Agent",
                    status=AgentStatus.FAILED,
                    data_freshness=fund_result.data_freshness,
                    retrieved_at=fund_result.retrieved_at,
                    summary=f"Fundamentals unavailable for {norm_ticker}.",
                    error=fund_result.error,
                )
            )
        else:
            m = fund_result.metrics
            agents.append(
                AgentExecutionSummary(
                    agent_name="Fundamental Research Agent",
                    status=AgentStatus.COMPLETED,
                    data_freshness=fund_result.data_freshness,
                    retrieved_at=fund_result.retrieved_at,
                    summary=(
                        f"{fund_result.provider}: P/E {m.pe_ratio} | "
                        f"Net Margin {m.net_margin_pct}% | "
                        f"Unavailable fields: {len(m.unavailable_fields)}"
                    ),
                    data={
                        "provider": fund_result.provider,
                        "is_demo": fund_result.is_demo,
                        "currency": fund_result.currency,
                        "metrics": m.model_dump(),
                    },
                )
            )
    else:
        agents.append(
            AgentExecutionSummary(
                agent_name="Fundamental Research Agent",
                status=AgentStatus.SKIPPED,
                summary="Disabled by ENABLE_FUNDAMENTAL_AGENT=false.",
            )
        )

    # 4. Macro Provider
    if settings.enable_macro_agent:
        macro_result = fetch_macro_data(
            payload.exchange,
            demo_mode=settings.demo_mode,
        )
        if macro_result.data_freshness == DataFreshness.UNAVAILABLE and not macro_result.indicators:
            agents.append(
                AgentExecutionSummary(
                    agent_name="Macroeconomic Agent",
                    status=AgentStatus.FAILED,
                    data_freshness=macro_result.data_freshness,
                    retrieved_at=macro_result.retrieved_at,
                    summary=f"Macro data unavailable for {macro_result.country_code}.",
                    error=macro_result.error,
                )
            )
        else:
            agents.append(
                AgentExecutionSummary(
                    agent_name="Macroeconomic Agent",
                    status=AgentStatus.COMPLETED,
                    data_freshness=macro_result.data_freshness,
                    retrieved_at=macro_result.retrieved_at,
                    summary=(
                        f"{macro_result.provider} ({macro_result.country_code}): "
                        f"{len(macro_result.indicators) - len(macro_result.unavailable_indicators)}/"
                        f"{len(macro_result.indicators)} indicators available."
                    ),
                    error=macro_result.error,
                    data={
                        "provider": macro_result.provider,
                        "is_demo": macro_result.is_demo,
                        "country_code": macro_result.country_code,
                        "indicators": [i.model_dump() for i in macro_result.indicators],
                        "unavailable_indicators": macro_result.unavailable_indicators,
                    },
                )
            )
    else:
        agents.append(
            AgentExecutionSummary(
                agent_name="Macroeconomic Agent",
                status=AgentStatus.SKIPPED,
                summary="Disabled by ENABLE_MACRO_AGENT=false.",
            )
        )

    completed_count = sum(1 for a in agents if a.status == AgentStatus.COMPLETED)
    memo = (
        f"Data ingestion completed for {norm_ticker} ({payload.exchange.value}, "
        f"{payload.period.value}): {completed_count}/{len(agents)} providers succeeded."
    )

    return ResearchResponse(
        run_id=str(uuid4()),
        original_ticker=payload.ticker,
        normalized_ticker=norm_ticker,
        exchange=payload.exchange,
        period=payload.period,
        demo_mode=settings.demo_mode,
        llm_provider=settings.llm_provider,
        llm_model=settings.llm_model or "mock-deterministic",
        agents=agents,
        memo_summary=memo,
    )
