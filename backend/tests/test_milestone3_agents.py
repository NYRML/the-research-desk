"""Focused tests for Milestone 3: Specialist Agents, LLM Abstraction, and LangGraph Workflow."""

from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.agents.fundamental_agent import run_fundamental_agent
from app.agents.macro_agent import run_macro_agent
from app.agents.market_agent import run_market_agent
from app.agents.news_agent import NewsSentimentLLMOutput, run_news_agent
from app.config import Settings
from app.graph.workflow import run_research_workflow
from app.main import app
from app.providers.fundamentals import fetch_fundamental_data
from app.providers.macro import fetch_macro_data
from app.providers.market import fetch_market_data
from app.providers.news import fetch_news_data
from app.schemas import AgentStatus, AnalysisPeriod, DataFreshness, Exchange
from app.services.llm import LLMClient

client = TestClient(app)


def test_langgraph_complete_workflow_demo_mode() -> None:
    state = run_research_workflow("RELIANCE", Exchange.NSE, AnalysisPeriod.ONE_YEAR)
    assert state["workflow_status"] == "completed"
    assert state["normalized_ticker"] == "RELIANCE.NS"
    findings = state["findings"]
    assert len(findings) == 5
    assert all(f["status"] == AgentStatus.COMPLETED.value for f in findings)


def test_langgraph_partial_failure_does_not_crash() -> None:
    with patch("app.graph.workflow.fetch_market_data", side_effect=RuntimeError("Boom")):
        state = run_research_workflow("TCS", Exchange.NSE, AnalysisPeriod.THREE_MONTHS)

    assert state["workflow_status"] == "partial"
    statuses = {f["agent_name"]: f["status"] for f in state["findings"]}
    assert statuses["Market Data Agent"] == AgentStatus.FAILED.value
    assert statuses["News & Sentiment Agent"] == AgentStatus.COMPLETED.value
    assert statuses["Fundamental Research Agent"] == AgentStatus.COMPLETED.value
    assert statuses["Macroeconomic Agent"] == AgentStatus.COMPLETED.value


def test_langgraph_feature_flags_skip_agents() -> None:
    cfg = Settings(
        demo_mode=True,
        enable_fundamental_agent=False,
        enable_macro_agent=False,
    )
    state = run_research_workflow("AAPL", Exchange.NASDAQ, AnalysisPeriod.SIX_MONTHS, settings=cfg)
    statuses = {f["agent_name"]: f["status"] for f in state["findings"]}
    assert statuses["Fundamental Research Agent"] == AgentStatus.SKIPPED.value
    assert statuses["Macroeconomic Agent"] == AgentStatus.SKIPPED.value


def test_individual_agents_handle_missing_data() -> None:
    m_res = fetch_market_data("RELIANCE", Exchange.NSE, AnalysisPeriod.THREE_MONTHS, demo_mode=True)
    m_res.error = "Simulated missing market data"
    m_res.indicators = None
    assert run_market_agent(m_res).status == AgentStatus.FAILED

    f_res = fetch_fundamental_data("RELIANCE", Exchange.NSE, demo_mode=True)
    f_res.metrics = None
    f_res.error = "Missing fundamentals"
    assert run_fundamental_agent(f_res).status == AgentStatus.FAILED

    mac_res = fetch_macro_data(Exchange.NSE, demo_mode=True)
    mac_res.data_freshness = DataFreshness.UNAVAILABLE
    mac_res.indicators = []
    assert run_macro_agent(mac_res).status == AgentStatus.FAILED


def test_news_agent_malformed_llm_falls_back_cleanly() -> None:
    news = fetch_news_data("INFY", Exchange.NSE, demo_mode=True)
    cfg = Settings(llm_provider="gemini", gemini_api_key="fake-key", llm_model="gemini-test", llm_max_retries=0)
    llm = LLMClient(settings=cfg)

    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "candidates": [{"content": {"parts": [{"text": "NOT VALID JSON {{{"}]}}]
    }
    mock_http = MagicMock()
    mock_http.__enter__.return_value.post.return_value = mock_resp

    with patch("app.services.llm.httpx.Client", return_value=mock_http):
        finding = run_news_agent(news, llm_client=llm)

    assert finding.status == AgentStatus.COMPLETED
    assert "deterministic-fallback" in finding.raw_data["interpretation_mode"]


def test_api_research_endpoint_with_langgraph() -> None:
    response = client.post(
        "/api/v1/research",
        json={"ticker": "INFY", "exchange": "NSE", "period": "6mo"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["normalized_ticker"] == "INFY.NS"
    assert len(data["agents"]) == 5
    assert "finding" in data["agents"][0]["data"]


def test_live_unverified_instrument_blocks_all_agents():
    cfg = Settings(demo_mode=False)

    with patch(
        "app.graph.workflow.validate_instrument",
        return_value={
            "status": "UNVERIFIED",
            "message": "Listing could not be verified.",
        },
    ) as validator:
        state = run_research_workflow(
            "MODI",
            Exchange.NSE,
            AnalysisPeriod.ONE_YEAR,
            settings=cfg,
        )

    validator.assert_called_once()
    assert state["workflow_status"] == "blocked"
    assert len(state["findings"]) == 5
    assert all(
        finding["status"] == AgentStatus.SKIPPED.value
        for finding in state["findings"]
    )
