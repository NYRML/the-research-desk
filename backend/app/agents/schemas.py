"""Structured output schema for specialist research agents."""

from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, Field

from app.schemas import AgentStatus, DataFreshness


class AgentFinding(BaseModel):
    """Standardized structured findings from a specialist agent."""

    agent_name: str
    status: AgentStatus
    key_findings: list[str] = Field(default_factory=list)
    positive_evidence: list[str] = Field(default_factory=list)
    negative_evidence: list[str] = Field(default_factory=list)
    risks: list[str] = Field(default_factory=list)
    data_sources: list[str] = Field(default_factory=list)
    retrieved_at: Optional[datetime] = None
    data_freshness: DataFreshness = DataFreshness.UNAVAILABLE
    confidence_score: float = Field(default=0.0, ge=0.0, le=100.0)
    confidence_explanation: str = ""
    missing_information: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    raw_data: dict[str, Any] = Field(default_factory=dict)
