"""Pydantic schemas for Verified Business Knowledge Base and Reusable Content Templates."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class BrandKnowledgeCreateRequest(BaseModel):
    """Input payload for POST /businesses/{business_id}/knowledge."""

    model_config = ConfigDict(extra="forbid")

    category: str = Field(..., min_length=2, max_length=64)
    title: str = Field(..., min_length=2, max_length=200)
    content: str = Field(..., min_length=5, max_length=4000)
    source_label: Optional[str] = Field(default=None, max_length=200)

    @field_validator("category", "title", "content")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned

    @field_validator("source_label")
    @classmethod
    def strip_optional(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class BrandKnowledgeResponse(BaseModel):
    """Persisted verified company knowledge entry."""

    id: str
    business_id: str
    category: str
    title: str
    content: str
    source_label: Optional[str] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class BrandKnowledgeListResponse(BaseModel):
    """List of verified knowledge entries scoped strictly to one business."""

    business_id: str
    items: List[BrandKnowledgeResponse]
    total: int


class ContentTemplateCreateRequest(BaseModel):
    """Input payload for POST /templates."""

    model_config = ConfigDict(extra="forbid")

    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: str = Field(..., min_length=1, max_length=64)
    content_format: str = Field(..., min_length=2, max_length=64)
    language: str = Field(..., min_length=2, max_length=32)
    name: str = Field(..., min_length=2, max_length=160)
    topic_prompt: str = Field(..., min_length=4, max_length=2000)
    objective: Optional[str] = Field(default=None, max_length=500)
    target_audience: Optional[str] = Field(default=None, max_length=300)
    tone_style: Optional[str] = Field(default=None, max_length=200)
    creation_mode: str = Field(default="Standalone", min_length=2, max_length=64)

    @field_validator(
        "business_id",
        "channel_id",
        "content_format",
        "language",
        "name",
        "topic_prompt",
        "creation_mode",
    )
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned

    @field_validator("objective", "target_audience", "tone_style")
    @classmethod
    def strip_optional(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ContentTemplateResponse(BaseModel):
    """Reusable content prompt template returned by /templates endpoints."""

    id: str
    business_id: str
    channel_id: str
    content_format: str
    language: str
    name: str
    topic_prompt: str
    objective: Optional[str] = None
    target_audience: Optional[str] = None
    tone_style: Optional[str] = None
    creation_mode: str
    created_at: datetime


class ContentTemplateListResponse(BaseModel):
    """Response wrapper for GET /templates."""

    templates: List[ContentTemplateResponse]
    total: int


class DeleteConfirmationResponse(BaseModel):
    """Standard delete confirmation response."""

    deleted: bool = True
    id: str
    business_id: Optional[str] = None
