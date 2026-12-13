"""Shared Pydantic schemas for API requests, responses, and agent outputs."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator


class Exchange(str, Enum):
    """Supported stock exchanges."""

    NSE = "NSE"
    NASDAQ = "NASDAQ"
    NYSE = "NYSE"


class AnalysisPeriod(str, Enum):
    """Supported historical analysis windows."""

    THREE_MONTHS = "3mo"
    SIX_MONTHS = "6mo"
    ONE_YEAR = "1y"
    TWO_YEARS = "2y"
    FIVE_YEARS = "5y"


class DataFreshness(str, Enum):
    """Explicit data freshness classification."""

    LIVE = "live"
    DELAYED = "delayed"
    HISTORICAL = "historical"
    SAMPLE = "sample"
    UNAVAILABLE = "unavailable"


class AgentStatus(str, Enum):
    """Execution status of an individual research agent."""

    PENDING = "pending"
    COMPLETED = "completed"
    SKIPPED = "skipped"
    UNAVAILABLE = "unavailable"
    FAILED = "failed"
    STUB = "stub"


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: Literal["ok"] = "ok"
    app_name: str
    version: str
    demo_mode: bool
    llm_provider: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    feature_flags: dict[str, bool]


class ResearchRequest(BaseModel):
    """Input payload to initiate a stock research run."""

    ticker: str = Field(..., min_length=1, max_length=20, description="Stock ticker symbol")
    exchange: Exchange = Field(default=Exchange.NSE)
    period: AnalysisPeriod = Field(default=AnalysisPeriod.ONE_YEAR)

    @field_validator("ticker")
    @classmethod
    def clean_ticker(cls, value: str) -> str:
        """Strip whitespace and uppercase ticker."""
        cleaned = value.strip().upper()
        if not cleaned:
            raise ValueError("Ticker must not be empty.")
        return cleaned


def normalize_ticker(ticker: str, exchange: Exchange) -> str:
    """Normalize ticker symbol for the target exchange."""
    cleaned = ticker.strip().upper()
    if exchange == Exchange.NSE and not cleaned.endswith(".NS"):
        if "." in cleaned:
            return cleaned
        return f"{cleaned}.NS"
    return cleaned


class AgentExecutionSummary(BaseModel):
    """Structured status and metadata for an agent execution."""

    agent_name: str
    status: AgentStatus
    data_freshness: DataFreshness = DataFreshness.UNAVAILABLE
    retrieved_at: Optional[datetime] = None
    summary: str = ""
    error: Optional[str] = None
    data: dict[str, Any] = Field(default_factory=dict)


class ReliabilityBreakdown(BaseModel):
    """Deterministic reliability score breakdown (0-100)."""

    overall_score: float = Field(..., ge=0.0, le=100.0)
    source_quality: float = Field(..., ge=0.0, le=100.0)
    freshness: float = Field(..., ge=0.0, le=100.0)
    coverage: float = Field(..., ge=0.0, le=100.0)
    agreement: float = Field(..., ge=0.0, le=100.0)
    missing_data_penalties: list[str] = Field(default_factory=list)
    explanation: str
    calculated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResearchResponse(BaseModel):
    """Top-level response for a stock research run."""

    run_id: str
    original_ticker: str
    normalized_ticker: str
    exchange: Exchange
    period: AnalysisPeriod
    demo_mode: bool
    llm_provider: str
    llm_model: str
    report_timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    disclaimer: str = (
        "Educational research and decision-support only. "
        "Not an automated trading platform and not personalized financial advice."
    )
    agents: list[AgentExecutionSummary] = Field(default_factory=list)
    reliability: Optional[ReliabilityBreakdown] = None
    memo_summary: str = ""
    instrument_status: str = "UNVERIFIED"
    instrument_message: str = ""
