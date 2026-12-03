"""Pydantic schemas for campaigns and AI campaign idea generation."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.research import ResearchResponse
from app.schemas.strategy import StrategyResponse


class CampaignIdeasRequest(BaseModel):
    """Input payload for POST /campaigns/ideas."""

    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: str = Field(..., min_length=1, max_length=64)
    language: str = Field(..., min_length=2, max_length=32)
    count: int = Field(default=3, ge=1, le=5)
    focus_area: Optional[str] = Field(default=None, max_length=200)
    save_campaigns: bool = Field(default=True)

    @field_validator("business_id", "channel_id", "language")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned

    @field_validator("focus_area")
    @classmethod
    def strip_focus(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class CampaignIdeaItem(BaseModel):
    """Single AI-generated campaign idea."""

    campaign_id: Optional[str] = None
    topic: str
    objective: str
    content_category: str
    suggested_format: str
    rationale: str
    verification_requirements: List[str]


class CampaignIdeasResponse(BaseModel):
    """API response for POST /campaigns/ideas."""

    business_id: str
    channel_id: str
    language: str
    ideas: List[CampaignIdeaItem]


class CampaignSummarySchema(BaseModel):
    """Persisted campaign record."""

    id: str
    business_id: str
    channel_id: str
    topic: str
    objective: Optional[str] = None
    language: str
    input_type: Literal["manual", "ai_suggested"]
    status: str
    created_at: datetime


class CampaignListResponse(BaseModel):
    """API response for GET /campaigns."""

    campaigns: List[CampaignSummarySchema]
    total: int


class CampaignDetailResponse(BaseModel):
    """API response for GET /campaigns/{campaign_id}."""

    campaign: CampaignSummarySchema
    research_results: List[ResearchResponse]
    strategies: List[StrategyResponse]
