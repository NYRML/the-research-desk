"""LangGraph multi-agent research workflow with parallel specialist execution."""

from __future__ import annotations

from typing import Any, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.fundamental_agent import run_fundamental_agent
from app.agents.macro_agent import run_macro_agent
from app.agents.market_agent import run_market_agent
from app.agents.ml_agent import run_ml_agent
from app.agents.news_agent import run_news_agent
from app.agents.schemas import AgentFinding
from app.config import Settings, get_settings
from app.providers.fundamentals import fetch_fundamental_data
from app.providers.macro import fetch_macro_data
from app.providers.market import fetch_market_data
from app.providers.instrument import VALIDATED, UNVERIFIED, validate_instrument
from app.providers.news import fetch_news_data
from app.schemas import AgentStatus, AnalysisPeriod, Exchange, normalize_ticker


class ResearchGraphState(TypedDict, total=False):
    """Explicit shared state for the LangGraph research workflow."""

    ticker: str
    normalized_ticker: str
    exchange: Exchange
    period: AnalysisPeriod
    demo_mode: bool
    enable_fundamental_agent: bool
    enable_macro_agent: bool
    enable_ml_model: bool

    market_finding: dict[str, Any]
    news_finding: dict[str, Any]
    fundamental_finding: dict[str, Any]
    macro_finding: dict[str, Any]
    ml_finding: dict[str, Any]

    findings: list[dict[str, Any]]
    workflow_status: str
    memo_summary: str
    instrument_status: str
    instrument_message: str


def _init_node(state: ResearchGraphState) -> dict[str, Any]:
    return {
        "normalized_ticker": normalize_ticker(state["ticker"], state["exchange"]),
        "workflow_status": "running",
    }


def _market_node(state: ResearchGraphState) -> dict[str, Any]:
    try:
        data = fetch_market_data(
            state["ticker"],
            state["exchange"],
            state["period"],
            demo_mode=state.get("demo_mode", True),
        )
        finding = run_market_agent(data)
    except Exception as exc:
        finding = AgentFinding(
            agent_name="Market Data Agent",
            status=AgentStatus.FAILED,
            error=f"Unhandled agent error: {exc}",
        )
    return {"market_finding": finding.model_dump()}


def _news_node(state: ResearchGraphState) -> dict[str, Any]:
    try:
        data = fetch_news_data(
            state["ticker"],
            state["exchange"],
            demo_mode=state.get("demo_mode", True),
        )
        finding = run_news_agent(data)
    except Exception as exc:
        finding = AgentFinding(
            agent_name="News & Sentiment Agent",
            status=AgentStatus.FAILED,
            error=f"Unhandled agent error: {exc}",
        )
    return {"news_finding": finding.model_dump()}


def _fundamental_node(state: ResearchGraphState) -> dict[str, Any]:
    if not state.get("enable_fundamental_agent", True):
        finding = AgentFinding(
            agent_name="Fundamental Research Agent",
            status=AgentStatus.SKIPPED,
            confidence_explanation="Disabled by ENABLE_FUNDAMENTAL_AGENT=false.",
        )
        return {"fundamental_finding": finding.model_dump()}

    try:
        data = fetch_fundamental_data(
            state["ticker"],
            state["exchange"],
            demo_mode=state.get("demo_mode", True),
        )
        finding = run_fundamental_agent(data)
    except Exception as exc:
        finding = AgentFinding(
            agent_name="Fundamental Research Agent",
            status=AgentStatus.FAILED,
            error=f"Unhandled agent error: {exc}",
        )
    return {"fundamental_finding": finding.model_dump()}


def _macro_node(state: ResearchGraphState) -> dict[str, Any]:
    if not state.get("enable_macro_agent", True):
        finding = AgentFinding(
            agent_name="Macroeconomic Agent",
            status=AgentStatus.SKIPPED,
            confidence_explanation="Disabled by ENABLE_MACRO_AGENT=false.",
        )
        return {"macro_finding": finding.model_dump()}

    try:
        data = fetch_macro_data(
            state["exchange"],
            demo_mode=state.get("demo_mode", True),
        )
        finding = run_macro_agent(data)
    except Exception as exc:
        finding = AgentFinding(
            agent_name="Macroeconomic Agent",
            status=AgentStatus.FAILED,
            error=f"Unhandled agent error: {exc}",
        )
    return {"macro_finding": finding.model_dump()}


def _ml_node(state: ResearchGraphState) -> dict[str, Any]:
    if not state.get("enable_ml_model", True):
        finding = AgentFinding(
            agent_name="ML Prediction Agent",
            status=AgentStatus.SKIPPED,
            confidence_explanation="Disabled by ENABLE_ML_MODEL=false.",
        )
        return {"ml_finding": finding.model_dump()}

    try:
        data = fetch_market_data(
            state["ticker"],
            state["exchange"],
            state["period"],
            demo_mode=state.get("demo_mode", True),
        )
        finding = run_ml_agent(data)
    except Exception as exc:
        finding = AgentFinding(
            agent_name="ML Prediction Agent",
            status=AgentStatus.FAILED,
            error=f"Unhandled ML agent error: {exc}",
        )
    return {"ml_finding": finding.model_dump()}


def _aggregate_node(state: ResearchGraphState) -> dict[str, Any]:
    ordered = [
        state.get("market_finding"),
        state.get("news_finding"),
        state.get("fundamental_finding"),
        state.get("macro_finding"),
        state.get("ml_finding"),
    ]
    findings = [f for f in ordered if f is not None]
    completed = sum(1 for f in findings if f.get("status") == AgentStatus.COMPLETED.value)
    failed = sum(1 for f in findings if f.get("status") == AgentStatus.FAILED.value)
    status = "completed" if failed == 0 else ("partial" if completed > 0 else "failed")

    norm_ticker = state.get("normalized_ticker", state["ticker"])
    memo = (
        f"LangGraph research workflow {status} for {norm_ticker} "
        f"({state['exchange'].value}, {state['period'].value}): "
        f"{completed}/{len(findings)} specialist agents completed."
    )
    return {
        "findings": findings,
        "workflow_status": status,
        "memo_summary": memo,
    }


def build_research_graph():
    """Compile the parallel multi-agent LangGraph StateGraph."""
    graph = StateGraph(ResearchGraphState)
    graph.add_node("init_research", _init_node)
    graph.add_node("market_agent", _market_node)
    graph.add_node("news_agent", _news_node)
    graph.add_node("fundamental_agent", _fundamental_node)
    graph.add_node("macro_agent", _macro_node)
    graph.add_node("ml_agent", _ml_node)
    graph.add_node("aggregate_results", _aggregate_node)

    graph.add_edge(START, "init_research")
    # Parallel fan-out to all 5 specialist agents
    graph.add_edge("init_research", "market_agent")
    graph.add_edge("init_research", "news_agent")
    graph.add_edge("init_research", "fundamental_agent")
    graph.add_edge("init_research", "macro_agent")
    graph.add_edge("init_research", "ml_agent")

    # Fan-in to aggregation
    graph.add_edge("market_agent", "aggregate_results")
    graph.add_edge("news_agent", "aggregate_results")
    graph.add_edge("fundamental_agent", "aggregate_results")
    graph.add_edge("macro_agent", "aggregate_results")
    graph.add_edge("ml_agent", "aggregate_results")
    graph.add_edge("aggregate_results", END)

    return graph.compile()


def run_research_workflow(
    ticker: str,
    exchange: Exchange,
    period: AnalysisPeriod,
    settings: Optional[Settings] = None,
) -> ResearchGraphState:
    """Execute the compiled LangGraph workflow and return final shared state."""
    cfg = settings or get_settings()

    # Demo mode uses synthetic data and must never imply live verification.
    if cfg.demo_mode:
        instrument_result = {
            "status": UNVERIFIED,
            "message": (
                "Demo mode: instrument listing is unverified. "
                "Research uses synthetic sample data."
            ),
        }
    else:
        instrument_result = validate_instrument(ticker, exchange)

    instrument_status = instrument_result.get("status", UNVERIFIED)
    instrument_message = instrument_result.get(
        "message", "Instrument listing could not be verified."
    )

    # Never run research agents against an unverified live instrument.
    if not cfg.demo_mode and instrument_status != VALIDATED:
        skipped_findings = [
            AgentFinding(
                agent_name=name,
                status=AgentStatus.SKIPPED,
                confidence_explanation=instrument_message,
            ).model_dump()
            for name in [
                "Market Data Agent",
                "News & Sentiment Agent",
                "Fundamental Research Agent",
                "Macro Research Agent",
                "ML Prediction Agent",
            ]
        ]

        normalized = normalize_ticker(ticker, exchange)
        return {
            "ticker": ticker,
            "normalized_ticker": normalized,
            "exchange": exchange,
            "period": period,
            "demo_mode": False,
            "findings": skipped_findings,
            "workflow_status": "blocked",
            "memo_summary": (
                f"Research blocked for {normalized}: {instrument_message}"
            ),
            "instrument_status": instrument_status,
            "instrument_message": instrument_message,
        }

    compiled = build_research_graph()
    initial_state: ResearchGraphState = {
        "ticker": ticker,
        "exchange": exchange,
        "period": period,
        "demo_mode": cfg.demo_mode,
        "enable_fundamental_agent": cfg.enable_fundamental_agent,
        "enable_macro_agent": cfg.enable_macro_agent,
        "enable_ml_model": cfg.enable_ml_model,
        "instrument_status": instrument_status,
        "instrument_message": instrument_message,
    }
    return compiled.invoke(initial_state)
