"""Pydantic schemas for generated visuals and uploaded brand media assets."""

from datetime import datetime
from typing import List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

VisualTypeLiteral = Literal["generated_visual", "thumbnail"]
BrandAssetKindLiteral = Literal["brand_logo", "speaker_photo", "background_template"]
AssetKindLiteral = Literal[
    "generated_visual",
    "thumbnail",
    "brand_logo",
    "speaker_photo",
    "background_template",
]
AspectRatioLiteral = Literal["1:1", "9:16", "16:9", "4:5", "4:3", "3:4"]


class GenerateVisualRequest(BaseModel):
    """Request body for generating an image asset attached to a ContentPackage."""

    model_config = ConfigDict(extra="forbid")

    visual_type: VisualTypeLiteral = "generated_visual"
    prompt_override: Optional[str] = Field(default=None, max_length=1500)
    aspect_ratio: Optional[AspectRatioLiteral] = None

    @field_validator("prompt_override")
    @classmethod
    def strip_prompt(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class GenerateImagePromptRequest(BaseModel):
    """Request body for free-tier Gemini flash generation of copy-ready image prompts."""

    model_config = ConfigDict(extra="forbid")

    visual_type: VisualTypeLiteral = "generated_visual"
    aspect_ratio: Optional[str] = Field(default=None, max_length=32)
    custom_note: Optional[str] = Field(default=None, max_length=1500)
    reference_image_base64: Optional[str] = Field(default=None, max_length=15_000_000)
    reference_image_mime_type: Optional[str] = Field(default=None, max_length=64)

    @field_validator("aspect_ratio", "custom_note", "reference_image_base64", "reference_image_mime_type")
    @classmethod
    def strip_optional_fields(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class GeneratedImagePromptResponse(BaseModel):
    """Structured prompt guide ready to copy into Gemini Web App, Canva, or Midjourney."""

    content_id: str
    business_id: str
    visual_type: str
    aspect_ratio: str
    image_prompt: str
    text_overlay_suggestion: str
    composition_notes: str
    avoid_elements: str
    used_reference_image: bool = False


class MediaAssetResponse(BaseModel):
    """Serialized media asset metadata including relative URL for FastAPI serving."""

    id: str
    business_id: str
    content_id: Optional[str] = None
    asset_kind: str
    title: str
    prompt_used: Optional[str] = None
    aspect_ratio: Optional[str] = None
    file_name: str
    relative_path: str
    file_url: str
    mime_type: str
    width: Optional[int] = None
    height: Optional[int] = None
    created_at: datetime


class MediaAssetListResponse(BaseModel):
    """Collection of media assets scoped to a business or content package."""

    assets: List[MediaAssetResponse]
    total: int
    business_id: Optional[str] = None
    content_id: Optional[str] = None
