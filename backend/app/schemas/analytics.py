"""Pydantic schemas for Post Performance Metrics, Analytics Overview, and Strategy Winning Insights."""

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PerformanceMetricUpsertRequest(BaseModel):
    """Request payload to record or update performance stats for a content package."""

    model_config = ConfigDict(extra="forbid")

    content_id: str = Field(..., min_length=1, max_length=64)
    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: str = Field(..., min_length=1, max_length=64)
    views: int = Field(default=0, ge=0)
    reach: int = Field(default=0, ge=0)
    likes: int = Field(default=0, ge=0)
    comments: int = Field(default=0, ge=0)
    saves: int = Field(default=0, ge=0)
    shares: int = Field(default=0, ge=0)
    watch_time_minutes: float = Field(default=0.0, ge=0.0)
    avg_view_duration_seconds: float = Field(default=0.0, ge=0.0)
    performance_note: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("content_id", "business_id", "channel_id")
    @classmethod
    def strip_required_ids(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Identifier cannot be empty or whitespace.")
        return cleaned

    @field_validator("performance_note")
    @classmethod
    def strip_optional_note(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class PerformanceMetricResponse(BaseModel):
    """Persisted post performance metric enriched with parent ContentPackage display metadata."""

    id: str
    business_id: str
    channel_id: str
    content_id: str
    platform: str
    views: int
    reach: int
    likes: int
    comments: int
    saves: int
    shares: int
    watch_time_minutes: float
    avg_view_duration_seconds: float
    engagement_rate: float
    performance_note: Optional[str] = None
    content_title: str
    topic: str
    content_format: str
    language: str
    recorded_at: datetime
    updated_at: datetime


class PerformanceMetricListResponse(BaseModel):
    """Collection of tracked performance metrics."""

    metrics: List[PerformanceMetricResponse]
    total: int


class ChannelPerformanceSummary(BaseModel):
    """Aggregated performance roll-up for a single social channel."""

    channel_id: str
    platform: str
    posts_tracked: int
    total_views: int
    total_reach: int
    total_engagements: int
    avg_engagement_rate: float


class WinningTopicInsight(BaseModel):
    """Top-performing post insight fed back into StrategyAgent prompts."""

    content_id: str
    title: str
    topic: str
    content_format: str
    channel_id: str
    platform: str
    views: int
    reach: int
    engagement_rate: float
    win_reason: str


class AnalyticsOverviewResponse(BaseModel):
    """Cross-channel analytics overview strictly scoped to a business or all brands."""

    business_id: str
    total_posts_tracked: int
    total_views: int
    total_reach: int
    total_engagements: int
    avg_engagement_rate: float
    channel_breakdown: List[ChannelPerformanceSummary]
    top_performing_posts: List[WinningTopicInsight]
    winning_formats: List[Dict[str, Any]]
    strategy_feedback_summary: str
