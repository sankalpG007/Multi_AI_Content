"""Pydantic schemas for research requests and structured findings."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class ResearchRequest(BaseModel):
    """Input payload for POST /research."""

    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: str = Field(..., min_length=1, max_length=64)
    topic: str = Field(..., min_length=2, max_length=300)
    language: str = Field(..., min_length=2, max_length=32)
    objective: Optional[str] = Field(default=None, max_length=500)
    acknowledge_topic_warning: bool = False
    topic_override_authorized: bool = False
    topic_override_reason: Optional[str] = Field(default=None, max_length=300)

    @field_validator("business_id", "channel_id", "topic", "language")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned

    @field_validator("objective", "topic_override_reason")
    @classmethod
    def strip_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class SourceReference(BaseModel):
    """Verified web source retrieved from Tavily search."""

    title: str
    url: str
    snippet: str
    score: Optional[float] = None


class ResearchResponse(BaseModel):
    """Structured output persisted and returned for a research run."""

    campaign_id: str
    research_id: str
    business_id: str
    channel_id: str
    topic: str
    objective: Optional[str] = None
    language: str
    search_query: str
    research_summary: str
    key_findings: List[str]
    potential_content_angles: List[str]
    relevant_keywords: List[str]
    source_references: List[SourceReference]
    claims_requiring_company_verification: List[str]
    research_limitations: List[str]
    created_at: datetime
