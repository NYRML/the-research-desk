"""FastAPI entrypoint for The Research Desk."""

from uuid import uuid4
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.providers.market import fetch_market_data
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
    """Research endpoint wired with Milestone 2A Market Data Provider."""
    norm_ticker = normalize_ticker(payload.ticker, payload.exchange)
    market_result = fetch_market_data(
        payload.ticker,
        payload.exchange,
        payload.period,
        demo_mode=settings.demo_mode,
    )

    if market_result.error or market_result.indicators is None:
        market_agent = AgentExecutionSummary(
            agent_name="Market Data Agent",
            status=AgentStatus.FAILED,
            data_freshness=market_result.data_freshness,
            retrieved_at=market_result.retrieved_at,
            summary=f"Market data unavailable for {norm_ticker}.",
            error=market_result.error,
        )
        memo = f"Market data retrieval failed for {norm_ticker}: {market_result.error}"
    else:
        ind = market_result.indicators
        source_label = "DEMO fixture" if market_result.is_demo else "yfinance (delayed)"
        market_agent = AgentExecutionSummary(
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
        memo = (
            f"Market Data Agent completed for {norm_ticker} ({payload.exchange.value}, "
            f"{payload.period.value}) using {source_label}. Latest close: {ind.latest_close} "
            f"{market_result.currency}."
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
        agents=[market_agent],
        memo_summary=memo,
    )
