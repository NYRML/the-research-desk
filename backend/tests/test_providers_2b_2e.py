"""Focused tests for Milestone 2B-2E: News, Fundamentals, Macro, and Research integration."""

from unittest.mock import MagicMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.providers.fundamentals import fetch_fundamental_data
from app.providers.macro import fetch_macro_data
from app.providers.news import NewsArticle, deduplicate_articles, fetch_news_data
from app.schemas import DataFreshness, Exchange

client = TestClient(app)


# --- News Provider Tests ---
def test_news_demo_fixture() -> None:
    res = fetch_news_data("RELIANCE", Exchange.NSE, demo_mode=True)
    assert res.is_demo is True
    assert res.data_freshness == DataFreshness.SAMPLE
    assert res.article_count == 2
    assert all(a.source_type == "demo_fixture" for a in res.articles)


def test_news_deduplication_and_validation() -> None:
    articles = [
        NewsArticle(title="TCS Q3 Results", publisher="Wire", url="https://example.com/1/"),
        NewsArticle(title="TCS Q3 Results", publisher="Wire2", url="https://example.com/1"),
        NewsArticle(title="tcs q3 results", publisher="Wire3", url="https://example.com/2"),
    ]
    deduped = deduplicate_articles(articles)
    assert len(deduped) == 1


def test_news_live_gdelt_and_invalid_items_filtered() -> None:
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "articles": [
            {
                "title": "Apple launches new chip",
                "url": "https://news.example.com/apple-chip",
                "domain": "news.example.com",
                "seendate": "20261210T120000Z",
            },
            {
                "title": "Bad URL article",
                "url": "not-a-valid-url",
                "seendate": "bad-date",
            },
        ]
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.return_value = mock_resp

    with patch("app.providers.news.httpx.Client", return_value=mock_client):
        res = fetch_news_data("AAPL", Exchange.NASDAQ, demo_mode=False)

    assert res.is_demo is False
    assert res.data_freshness == DataFreshness.LIVE
    assert res.article_count == 1
    assert res.articles[0].published_at is not None


def test_news_provider_timeout_returns_unavailable() -> None:
    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.side_effect = TimeoutError("GDELT timed out")

    with patch("app.providers.news.httpx.Client", return_value=mock_client):
        res = fetch_news_data("TCS", Exchange.NSE, demo_mode=False)

    assert res.is_demo is False
    assert res.data_freshness == DataFreshness.UNAVAILABLE
    assert res.article_count == 0
    assert "GDELT timed out" in (res.error or "")


# --- Fundamental Provider Tests ---
def test_fundamentals_demo_fixture() -> None:
    res = fetch_fundamental_data("RELIANCE", Exchange.NSE, demo_mode=True)
    assert res.is_demo is True
    assert res.data_freshness == DataFreshness.SAMPLE
    assert res.metrics is not None
    assert res.metrics.pe_ratio == 24.5


def test_fundamentals_live_partial_missing_fields() -> None:
    mock_ticker = MagicMock()
    mock_ticker.info = {
        "currency": "INR",
        "totalRevenue": 1000000.0,
        "trailingPE": 22.1,
        # intentionally omit margins, debt, cashflow
    }
    with patch("app.providers.fundamentals.yf.Ticker", return_value=mock_ticker):
        res = fetch_fundamental_data("TCS", Exchange.NSE, demo_mode=False)

    assert res.is_demo is False
    assert res.data_freshness == DataFreshness.HISTORICAL
    assert res.metrics is not None
    assert res.metrics.total_revenue == 1000000.0
    assert res.metrics.gross_margin_pct is None
    assert "gross_margin_pct" in res.metrics.unavailable_fields


def test_fundamentals_empty_info_returns_unavailable() -> None:
    mock_ticker = MagicMock()
    mock_ticker.info = {}
    with patch("app.providers.fundamentals.yf.Ticker", return_value=mock_ticker):
        res = fetch_fundamental_data("UNKNOWN", Exchange.NSE, demo_mode=False)

    assert res.data_freshness == DataFreshness.UNAVAILABLE
    assert res.metrics is None
    assert res.error is not None


# --- Macro Provider Tests ---
def test_macro_demo_fixture_india_and_us() -> None:
    ind = fetch_macro_data(Exchange.NSE, demo_mode=True)
    usa = fetch_macro_data(Exchange.NASDAQ, demo_mode=True)
    assert ind.country_code == "IND"
    assert usa.country_code == "USA"
    assert ind.data_freshness == DataFreshness.SAMPLE
    assert len(ind.indicators) == 4


def test_macro_live_world_bank_partial_unavailable() -> None:
    def fake_get(url: str, params=None):
        resp = MagicMock()
        if "NY.GDP.MKTP.KD.ZG" in url:
            resp.json.return_value = [{"page": 1}, [{"value": 6.5, "date": "2025"}]]
        else:
            resp.json.return_value = [{"page": 1}, [{"value": None, "date": "2025"}]]
        return resp

    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.side_effect = fake_get

    with patch("app.providers.macro.httpx.Client", return_value=mock_client):
        res = fetch_macro_data(Exchange.NSE, demo_mode=False)

    assert res.is_demo is False
    assert res.data_freshness == DataFreshness.HISTORICAL
    assert len(res.unavailable_indicators) == 3
    gdp = next(i for i in res.indicators if i.key == "gdp_growth_pct")
    assert gdp.value == 6.5
    assert gdp.observation_date == "2025"


# --- Integrated Research Endpoint Graceful Degradation ---
def test_research_endpoint_graceful_degradation_when_news_fails() -> None:
    with patch("app.graph.workflow.fetch_news_data") as mock_news:
        mock_news.return_value = fetch_news_data("RELIANCE", Exchange.NSE, demo_mode=True)
        mock_news.return_value.article_count = 0
        mock_news.return_value.articles = []
        mock_news.return_value.error = "Simulated news outage"
        mock_news.return_value.data_freshness = DataFreshness.UNAVAILABLE

        response = client.post(
            "/api/v1/research",
            json={"ticker": "RELIANCE", "exchange": "NSE", "period": "1y"},
        )

    assert response.status_code == 200
    data = response.json()
    assert len(data["agents"]) == 5
    statuses = {a["agent_name"]: a["status"] for a in data["agents"]}
    assert statuses["Market Data Agent"] == "completed"
    assert statuses["News & Sentiment Agent"] == "unavailable"
    assert statuses["Fundamental Research Agent"] == "completed"
    assert statuses["Macroeconomic Agent"] == "completed"

def test_google_news_rss_fallback_filters_irrelevant_articles() -> None:
    relevant = NewsArticle(
        title="Reliance Industries announces expansion",
        publisher="Google News",
        url="https://example.com/reliance",
        source_type="google_news_rss",
    )
    irrelevant = NewsArticle(
        title="Tata Motors announces new vehicle",
        publisher="Google News",
        url="https://example.com/tata",
        source_type="google_news_rss",
    )

    with patch(
        "app.providers.news._fetch_gdelt",
        return_value=[],
    ), patch(
        "app.providers.news._fetch_rss",
        return_value=[relevant, irrelevant],
    ):
        res = fetch_news_data("RELIANCE", Exchange.NSE)

    assert res.article_count == 1
    assert res.articles[0].title == relevant.title
    assert res.articles[0].source_type == "google_news_rss"


def test_google_news_rss_failure_returns_unavailable() -> None:
    with patch(
        "app.providers.news._fetch_gdelt",
        side_effect=TimeoutError("GDELT timeout"),
    ), patch(
        "app.providers.news._fetch_rss",
        side_effect=TimeoutError("RSS timeout"),
    ):
        res = fetch_news_data("RELIANCE", Exchange.NSE)

    assert res.data_freshness == DataFreshness.UNAVAILABLE
    assert res.article_count == 0
    assert "GDELT timeout" in (res.error or "")
    assert "RSS timeout" in (res.error or "")