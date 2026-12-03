"""Pydantic schemas for business-topic relevance validation."""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


TopicClassificationLiteral = Literal["relevant", "ambiguous", "unrelated"]


class TopicValidationRequest(BaseModel):
    """Input payload for POST /topics/validate."""

    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: Optional[str] = Field(default=None, max_length=64)
    language: str = Field(default="English", min_length=2, max_length=32)
    topic: str = Field(..., min_length=2, max_length=300)
    objective: Optional[str] = Field(default=None, max_length=500)
    use_llm: bool = Field(default=True)

    @field_validator("business_id", "language", "topic")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned

    @field_validator("channel_id", "objective")
    @classmethod
    def strip_optional(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class TopicValidationResponse(BaseModel):
    """Structured relevance verdict for a proposed topic and target business."""

    business_id: str
    company_name: str
    topic: str
    language: str
    classification: TopicClassificationLiteral
    is_cross_business_mismatch: bool = False
    detected_other_business_id: Optional[str] = None
    can_proceed: bool
    requires_warning_confirmation: bool = False
    requires_override: bool = False
    used_llm_classification: bool = False
    reason: str
    suggested_alternatives: List[str] = Field(default_factory=list)
