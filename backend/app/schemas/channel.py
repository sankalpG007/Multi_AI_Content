"""Pydantic schemas for social media channel profiles."""

from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator, model_validator


class ChannelProfileSchema(BaseModel):
    """Canonical representation of a business's social media channel."""

    channel_id: str = Field(..., description="Unique channel identifier")
    business_id: str = Field(..., description="Owning business identifier")
    business_name: str = Field(..., description="Owning business display name")
    platform: Literal["instagram", "youtube"] = Field(...)
    account_url: HttpUrl = Field(...)
    supported_languages: List[str] = Field(..., min_length=1)
    target_market: str = Field(...)
    business_goals: List[str] = Field(..., min_length=1)
    content_formats: List[str] = Field(..., min_length=1)
    target_audience: str = Field(default="Pending company confirmation")
    brand_tone: str = Field(default="Pending brand-guideline review")
    posting_frequency: str = Field(default="Pending confirmation")
    visual_guidelines: str = Field(default="Pending asset review")
    hashtag_and_keyword_guidelines: str = Field(default="Pending research")
    is_active: bool = Field(default=True)


class ChannelUpdateRequest(BaseModel):
    """Partial update payload for PATCH /channels/{channel_id} brand guidelines."""

    model_config = ConfigDict(extra="forbid")

    target_audience: Optional[str] = Field(default=None, min_length=2, max_length=255)
    brand_tone: Optional[str] = Field(default=None, min_length=2, max_length=255)
    posting_frequency: Optional[str] = Field(default=None, min_length=2, max_length=255)
    visual_guidelines: Optional[str] = Field(default=None, min_length=2, max_length=255)
    hashtag_and_keyword_guidelines: Optional[str] = Field(default=None, min_length=2, max_length=255)

    @field_validator(
        "target_audience",
        "brand_tone",
        "posting_frequency",
        "visual_guidelines",
        "hashtag_and_keyword_guidelines",
    )
    @classmethod
    def strip_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Guideline value cannot be blank.")
        return cleaned

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "ChannelUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one channel guideline field must be provided.")
        return self


class ChannelListResponse(BaseModel):
    """API response containing configured channel profiles."""

    channels: List[ChannelProfileSchema]
    total: int
