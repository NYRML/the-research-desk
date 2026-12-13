"""FastAPI entrypoint for The Research Desk."""

from uuid import uuid4
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.graph.workflow import run_research_workflow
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
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "https://the-research-desk-ivory.vercel.app"],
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
    """Research endpoint orchestrated by the LangGraph multi-agent workflow."""
    norm_ticker = normalize_ticker(payload.ticker, payload.exchange)
    final_state = run_research_workflow(
        ticker=payload.ticker,
        exchange=payload.exchange,
        period=payload.period,
        settings=settings,
    )

    agents: list[AgentExecutionSummary] = []
    for f in final_state.get("findings", []):
        key_findings = f.get("key_findings") or []
        summary_text = " ".join(key_findings[:2]) if key_findings else f.get("confidence_explanation", "")
        agents.append(
            AgentExecutionSummary(
                agent_name=f["agent_name"],
                status=AgentStatus(f["status"]),
                data_freshness=DataFreshness(f.get("data_freshness", DataFreshness.UNAVAILABLE.value)),
                retrieved_at=f.get("retrieved_at"),
                summary=summary_text,
                error=f.get("error"),
                data={
                    **(f.get("raw_data") or {}),
                    "finding": f,
                },
            )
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
        memo_summary=final_state.get("memo_summary", ""),
        instrument_status=final_state.get("instrument_status", "UNVERIFIED"),
        instrument_message=final_state.get("instrument_message", ""),
    )
