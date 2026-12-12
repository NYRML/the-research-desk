"""News data provider using GDELT Doc 2.0 API, RSS feeds, and deterministic demo fixtures."""

from __future__ import annotations

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import logging
from typing import Optional
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

import httpx
from pydantic import BaseModel, Field

from app.schemas import DataFreshness, Exchange, normalize_ticker

logger = logging.getLogger(__name__)

GDELT_DOC_URL = "https://api.gdeltproject.org/api/v2/doc/doc"


class NewsArticle(BaseModel):
    """Normalized financial news article."""

    title: str
    publisher: str
    url: str
    published_at: Optional[datetime] = None
    description: str = ""
    source_type: str = "gdelt"


class NewsDataResult(BaseModel):
    """Standardized news provider output."""

    provider: str
    original_ticker: str
    normalized_ticker: str
    exchange: Exchange
    data_freshness: DataFreshness
    is_demo: bool
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    article_count: int
    articles: list[NewsArticle] = Field(default_factory=list)
    error: Optional[str] = None


def _is_valid_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _parse_date(raw: Optional[str]) -> Optional[datetime]:
    if not raw or not isinstance(raw, str):
        return None
    text = raw.strip()
    # GDELT format: YYYYMMDDTHHMMSSZ
    for fmt in ("%Y%m%dT%H%M%SZ", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=timezone.utc)
        except ValueError:
            continue
    try:
        dt = parsedate_to_datetime(text)
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except Exception:
        return None


def deduplicate_articles(articles: list[NewsArticle]) -> list[NewsArticle]:
    """Deduplicate articles by normalized URL and case-insensitive title."""
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    unique: list[NewsArticle] = []
    for art in articles:
        norm_url = art.url.strip().rstrip("/").lower()
        norm_title = " ".join(art.title.lower().split())
        if norm_url in seen_urls or norm_title in seen_titles:
            continue
        seen_urls.add(norm_url)
        seen_titles.add(norm_title)
        unique.append(art)
    return unique


def _demo_articles(norm_ticker: str, exchange: Exchange) -> list[NewsArticle]:
    base_name = norm_ticker.split(".")[0]
    ts = datetime(2026, 12, 11, 9, 30, tzinfo=timezone.utc)
    return [
        NewsArticle(
            title=f"{base_name} reports quarterly operational update on {exchange.value}",
            publisher="Demo Financial Wire",
            url=f"https://example.com/news/{base_name.lower()}-quarterly-update",
            published_at=ts,
            description=f"Sample offline article for {norm_ticker} operational performance.",
            source_type="demo_fixture",
        ),
        NewsArticle(
            title=f"Sector analysts review {base_name} margin outlook",
            publisher="Demo Market Desk",
            url=f"https://example.com/news/{base_name.lower()}-margin-outlook",
            published_at=ts,
            description=f"Sample offline commentary on {norm_ticker} cost structure and demand.",
            source_type="demo_fixture",
        ),
    ]


def _fetch_gdelt(query: str, timeout_seconds: int) -> list[NewsArticle]:
    params = {
        "query": f"{query} finance OR stock",
        "mode": "artlist",
        "maxrecords": "10",
        "format": "json",
    }
    with httpx.Client(timeout=timeout_seconds) as client:
        resp = client.get(GDELT_DOC_URL, params=params)
        resp.raise_for_status()
        payload = resp.json()

    articles: list[NewsArticle] = []
    for item in payload.get("articles", []) or []:
        url = str(item.get("url", "")).strip()
        title = str(item.get("title", "")).strip()
        if not title or not _is_valid_url(url):
            continue
        articles.append(
            NewsArticle(
                title=title,
                publisher=str(item.get("domain") or item.get("sourcecountry") or "GDELT").strip(),
                url=url,
                published_at=_parse_date(item.get("seendate")),
                description="",
                source_type="gdelt",
            )
        )
    return articles


def _fetch_rss(rss_url: str, timeout_seconds: int) -> list[NewsArticle]:
    with httpx.Client(timeout=timeout_seconds) as client:
        resp = client.get(rss_url)
        resp.raise_for_status()
        root = ET.fromstring(resp.text)

    articles: list[NewsArticle] = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = item.findtext("pubDate")
        desc = (item.findtext("description") or "").strip()
        if not title or not _is_valid_url(link):
            continue
        articles.append(
            NewsArticle(
                title=title,
                publisher="RSS Feed",
                url=link,
                published_at=_parse_date(pub_date),
                description=desc[:300],
                source_type="rss",
            )
        )
    return articles


def fetch_news_data(
    ticker: str,
    exchange: Exchange,
    *,
    demo_mode: bool = False,
    timeout_seconds: int = 8,
    rss_url: Optional[str] = None,
) -> NewsDataResult:
    """Fetch, validate, and deduplicate financial news."""
    norm_ticker = normalize_ticker(ticker, exchange)

    if demo_mode:
        articles = deduplicate_articles(_demo_articles(norm_ticker, exchange))
        return NewsDataResult(
            provider="demo_fixture",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            data_freshness=DataFreshness.SAMPLE,
            is_demo=True,
            article_count=len(articles),
            articles=articles,
        )

    query = norm_ticker.split(".")[0]
    collected: list[NewsArticle] = []
    errors: list[str] = []

    try:
        collected.extend(_fetch_gdelt(query, timeout_seconds))
    except Exception as exc:
        logger.warning("GDELT news fetch failed for %s: %s", norm_ticker, exc)
        errors.append(f"GDELT: {exc}")

    if rss_url:
        try:
            collected.extend(_fetch_rss(rss_url, timeout_seconds))
        except Exception as exc:
            logger.warning("RSS news fetch failed for %s: %s", norm_ticker, exc)
            errors.append(f"RSS: {exc}")

    deduped = deduplicate_articles(collected)
    if not deduped and errors:
        return NewsDataResult(
            provider="gdelt+rss",
            original_ticker=ticker,
            normalized_ticker=norm_ticker,
            exchange=exchange,
            data_freshness=DataFreshness.UNAVAILABLE,
            is_demo=False,
            article_count=0,
            articles=[],
            error="; ".join(errors),
        )

    return NewsDataResult(
        provider="gdelt+rss",
        original_ticker=ticker,
        normalized_ticker=norm_ticker,
        exchange=exchange,
        data_freshness=DataFreshness.LIVE if deduped else DataFreshness.UNAVAILABLE,
        is_demo=False,
        article_count=len(deduped),
        articles=deduped,
        error="; ".join(errors) if errors else None,
    )
