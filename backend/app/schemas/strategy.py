"""Pydantic schemas for strategy generation."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class StrategyRequest(BaseModel):
    """Input payload for POST /strategy."""

    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: str = Field(..., min_length=1, max_length=64)
    campaign_id: str = Field(..., min_length=1, max_length=64)
    research_id: Optional[str] = Field(default=None, max_length=64)
    language: Optional[str] = Field(default=None, max_length=32)

    @field_validator("business_id", "channel_id", "campaign_id")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned


class StrategyResponse(BaseModel):
    """Structured Phase 1 strategy output based on saved research."""

    strategy_id: str
    campaign_id: str
    research_id: str
    business_id: str
    channel_id: str
    language: str
    suggested_campaign_themes: List[str]
    suggested_target_audience: str
    target_audience_is_hypothesis: bool
    campaign_objective: str
    suggested_content_angles: List[str]
    recommended_formats: List[str]
    potential_cta: str
    suggested_keywords: List[str]
    compliance_notes: List[str]
    created_at: datetime
