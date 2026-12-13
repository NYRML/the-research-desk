"""News & Sentiment Agent: analyzes retrieved news with LLM or deterministic fallback."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

from app.agents.schemas import AgentFinding
from app.providers.news import NewsDataResult
from app.schemas import AgentStatus
from app.services.llm import LLMClient, LLMError


class NewsSentimentLLMOutput(BaseModel):
    """Structured LLM output for news sentiment."""

    overall_sentiment: Literal["positive", "neutral", "negative", "mixed"]
    positive_points: list[str] = Field(default_factory=list)
    negative_points: list[str] = Field(default_factory=list)
    key_events: list[str] = Field(default_factory=list)


def _deterministic_news_sentiment(news: NewsDataResult) -> NewsSentimentLLMOutput:
    pos_kw = ("growth", "beat", "surge", "profit", "upgrade", "expansion", "update")
    neg_kw = ("loss", "drop", "miss", "downgrade", "lawsuit", "decline", "risk")
    pos: list[str] = []
    neg: list[str] = []
    events: list[str] = []
    for art in news.articles:
        text = f"{art.title} {art.description}".lower()
        events.append(f"{art.title} ({art.publisher})")
        if any(k in text for k in pos_kw):
            pos.append(f"Article: '{art.title}' ({art.publisher})")
        elif any(k in text for k in neg_kw):
            neg.append(f"Article: '{art.title}' ({art.publisher})")
    overall = "mixed" if pos and neg else ("positive" if pos else ("negative" if neg else "neutral"))
    return NewsSentimentLLMOutput(
        overall_sentiment=overall,
        positive_points=pos,
        negative_points=neg,
        key_events=events[:5],
    )


def run_news_agent(news: NewsDataResult, llm_client: Optional[LLMClient] = None) -> AgentFinding:
    """Analyze retrieved news articles; never invent articles."""
    if news.article_count == 0:
        return AgentFinding(
            agent_name="News & Sentiment Agent",
            status=(
    AgentStatus.UNAVAILABLE
    if news.error
    else AgentStatus.COMPLETED
),
            key_findings=["No news articles were retrieved for analysis."],
            data_sources=[news.provider],
            retrieved_at=news.retrieved_at,
            data_freshness=news.data_freshness,
            confidence_score=0.0,
            confidence_explanation="Sentiment analysis not performed because no articles were available.",
            missing_information=["Recent news articles"],
            error=news.error,
        )

    client = llm_client or LLMClient()
    headlines = "\n".join(f"- {a.title} ({a.publisher})" for a in news.articles[:8])
    prompt = (
        f"Classify sentiment for {news.normalized_ticker} based ONLY on these headlines:\n"
        f"{headlines}\n"
        "Return JSON with keys: overall_sentiment (positive|neutral|negative|mixed), "
        "positive_points, negative_points, key_events."
    )

    llm_note = "deterministic-fallback"
    try:
        parsed, source = client.generate_structured(
            prompt=prompt,
            schema=NewsSentimentLLMOutput,
            mock_factory=lambda: _deterministic_news_sentiment(news),
        )
        llm_note = source
    except LLMError as exc:
        parsed = _deterministic_news_sentiment(news)
        llm_note = f"deterministic-fallback ({exc})"

    return AgentFinding(
        agent_name="News & Sentiment Agent",
        status=AgentStatus.COMPLETED,
        key_findings=[
            f"Analyzed {news.article_count} deduplicated article(s); overall sentiment: {parsed.overall_sentiment}.",
            f"Interpretation mode: {llm_note}.",
            *parsed.key_events[:3],
        ],
        positive_evidence=parsed.positive_points,
        negative_evidence=parsed.negative_points,
        risks=["News headlines may reflect short-term market noise or incomplete coverage."],
        data_sources=[news.provider],
        retrieved_at=news.retrieved_at,
        data_freshness=news.data_freshness,
        confidence_score=min(85.0, 40.0 + 10.0 * news.article_count),
        confidence_explanation=f"Based on {news.article_count} retrieved article(s) via {llm_note}.",
        raw_data={
            "provider": news.provider,
            "is_demo": news.is_demo,
            "article_count": news.article_count,
            "overall_sentiment": parsed.overall_sentiment,
            "interpretation_mode": llm_note,
            "articles": [a.model_dump() for a in news.articles],
        },
    )
