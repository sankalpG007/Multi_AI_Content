"""Pydantic schemas for Social Media Scheduling, Content Calendar, and Content Deletion."""

from datetime import datetime, timedelta, timezone
from typing import List, Literal, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

ScheduleStatusLiteral = Literal["scheduled", "aired", "cancelled"]
_IST_FALLBACK = timezone(timedelta(hours=5, minutes=30))


def _resolve_timezone(tz_label: str):
    try:
        return ZoneInfo(tz_label)
    except (ZoneInfoNotFoundError, ValueError):
        if tz_label == "Asia/Kolkata":
            return _IST_FALLBACK
        return timezone.utc


class ScheduleCreateRequest(BaseModel):
    """Request payload to schedule an approved content package on a channel calendar."""

    model_config = ConfigDict(extra="forbid")

    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: str = Field(..., min_length=1, max_length=64)
    content_id: str = Field(..., min_length=1, max_length=64)
    scheduled_for: datetime
    timezone_label: str = Field(default="Asia/Kolkata", min_length=2, max_length=64)
    schedule_note: Optional[str] = Field(default=None, max_length=1000)
    created_by: str = Field(default="Content Studio User", min_length=1, max_length=120)

    @field_validator("business_id", "channel_id", "content_id", "timezone_label", "created_by")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace.")
        return cleaned

    @field_validator("schedule_note")
    @classmethod
    def strip_optional_note(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def ensure_tz_aware_scheduled_for(self) -> "ScheduleCreateRequest":
        if self.scheduled_for.tzinfo is None:
            self.scheduled_for = self.scheduled_for.replace(
                tzinfo=_resolve_timezone(self.timezone_label)
            )
        return self


class ScheduleUpdateRequest(BaseModel):
    """Partial update payload to reschedule, annotate, mark aired, or cancel a ScheduledPost."""

    model_config = ConfigDict(extra="forbid")

    business_id: Optional[str] = Field(default=None, min_length=1, max_length=64)
    scheduled_for: Optional[datetime] = None
    timezone_label: Optional[str] = Field(default=None, min_length=2, max_length=64)
    schedule_note: Optional[str] = Field(default=None, max_length=1000)
    status: Optional[ScheduleStatusLiteral] = None

    @field_validator("business_id", "timezone_label", "schedule_note")
    @classmethod
    def strip_optional_str(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def validate_updates_present(self) -> "ScheduleUpdateRequest":
        mutable_fields = {"scheduled_for", "timezone_label", "schedule_note", "status"}
        if not (self.model_fields_set & mutable_fields):
            raise ValueError(
                "At least one of scheduled_for, timezone_label, schedule_note, or status must be provided."
            )
        if self.scheduled_for is not None and self.scheduled_for.tzinfo is None:
            tz_name = self.timezone_label or "Asia/Kolkata"
            self.scheduled_for = self.scheduled_for.replace(tzinfo=_resolve_timezone(tz_name))
        return self


class ScheduledPostResponse(BaseModel):
    """Scheduled calendar entry enriched with parent ContentPackage display metadata."""

    id: str
    business_id: str
    channel_id: str
    content_id: str
    scheduled_for: datetime
    timezone_label: str
    status: ScheduleStatusLiteral
    schedule_note: Optional[str] = None
    created_by: str
    created_at: datetime
    updated_at: datetime
    content_title: str
    content_format: str
    language: str
    platform: str


class ScheduledPostListResponse(BaseModel):
    """Chronological collection of scheduled posts."""

    schedules: List[ScheduledPostResponse]
    total: int


class ContentDeleteResponse(BaseModel):
    """Confirmation payload for safe content package deletion."""

    status: Literal["deleted"] = "deleted"
    content_id: str
