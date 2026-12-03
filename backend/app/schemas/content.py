"""Pydantic schemas for Phase 2 content packages, format payloads, QC, and approval."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional, Tuple, Type, Union

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.research import SourceReference

QCStatusLiteral = Literal["NOT_RUN", "PASS", "WARNING", "FAIL"]
QCOutcomeLiteral = Literal["PASS", "WARNING", "FAIL"]
ApprovalStatusLiteral = Literal[
    "draft",
    "pending_review",
    "approved",
    "rejected",
    "needs_revision",
]


# ---------------------------------------------------------------------------
# Instagram Format Payloads
# ---------------------------------------------------------------------------


class InstagramReelScene(BaseModel):
    scene_number: int = Field(..., ge=1)
    duration_seconds: Optional[int] = Field(default=None, ge=1, le=180)
    voiceover: str = Field(..., min_length=1)
    on_screen_text: str = Field(..., min_length=1)
    visual_direction: str = Field(..., min_length=1)


class InstagramReelPayload(BaseModel):
    format_type: Literal["Reels"] = "Reels"
    hook: str = Field(..., min_length=2)
    scenes: List[InstagramReelScene] = Field(..., min_length=1)
    caption: str = Field(..., min_length=2)
    cta: str = Field(..., min_length=2)
    hashtags: List[str] = Field(..., min_length=1)


class InstagramCarouselSlide(BaseModel):
    slide_number: int = Field(..., ge=1)
    headline: str = Field(..., min_length=1)
    body_text: str = Field(..., min_length=1)
    visual_direction: str = Field(..., min_length=1)


class InstagramCarouselPayload(BaseModel):
    format_type: Literal["Carousel posts"] = "Carousel posts"
    cover_headline: str = Field(..., min_length=2)
    slides: List[InstagramCarouselSlide] = Field(..., min_length=2)
    caption: str = Field(..., min_length=2)
    cta: str = Field(..., min_length=2)
    hashtags: List[str] = Field(default_factory=list)


class InstagramStoryFrame(BaseModel):
    frame_number: int = Field(..., ge=1)
    text_overlay: str = Field(..., min_length=1)
    visual_direction: str = Field(..., min_length=1)
    sticker_or_poll_idea: Optional[str] = None


class InstagramStoryPayload(BaseModel):
    format_type: Literal["Stories"] = "Stories"
    frames: List[InstagramStoryFrame] = Field(..., min_length=1)
    interactive_engagement_idea: str = Field(..., min_length=2)
    cta: str = Field(..., min_length=2)


class InstagramStaticPayload(BaseModel):
    format_type: Literal["Static posts"] = "Static posts"
    headline: str = Field(..., min_length=2)
    post_copy: str = Field(..., min_length=2)
    visual_composition: str = Field(..., min_length=2)
    caption: str = Field(..., min_length=2)
    cta: str = Field(..., min_length=2)
    hashtags: List[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# YouTube Format Payloads
# ---------------------------------------------------------------------------


class YouTubeChapter(BaseModel):
    chapter_number: int = Field(..., ge=1)
    timestamp_hint: str = Field(..., min_length=1)
    title: str = Field(..., min_length=1)
    key_points: List[str] = Field(..., min_length=1)


class YouTubeScriptSection(BaseModel):
    section: str = Field(..., min_length=1)
    spoken_script: str = Field(..., min_length=1)
    b_roll_or_visual_note: str = Field(..., min_length=1)
    on_screen_text: Optional[str] = None


class YouTubeLongFormPayload(BaseModel):
    format_type: Literal["Long-form videos"] = "Long-form videos"
    title_options: List[str] = Field(..., min_length=1)
    recommended_title: Optional[str] = None
    hook: str = Field(..., min_length=2)
    chapters: List[YouTubeChapter] = Field(..., min_length=1)
    structured_script: List[YouTubeScriptSection] = Field(..., min_length=1)
    description: str = Field(..., min_length=2)
    keywords: List[str] = Field(..., min_length=1)
    hashtags: List[str] = Field(default_factory=list)
    cta: str = Field(..., min_length=2)
    thumbnail_concept: str = Field(..., min_length=2)
    thumbnail_text: Optional[str] = None


class YouTubeShortScene(BaseModel):
    scene_number: int = Field(..., ge=1)
    duration_seconds: Optional[int] = Field(default=None, ge=1, le=60)
    spoken_line: str = Field(..., min_length=1)
    on_screen_text: str = Field(..., min_length=1)
    visual_direction: str = Field(..., min_length=1)


class YouTubeShortsPayload(BaseModel):
    format_type: Literal["YouTube Shorts"] = "YouTube Shorts"
    hook_options: List[str] = Field(default_factory=list)
    short_hook: str = Field(..., min_length=2)
    scenes: List[YouTubeShortScene] = Field(..., min_length=1)
    caption_or_description: str = Field(..., min_length=2)
    cta: str = Field(..., min_length=2)
    hashtags: List[str] = Field(..., min_length=1)
    keywords: List[str] = Field(default_factory=list)
    thumbnail_concept: Optional[str] = None


class YouTubeCommunityPayload(BaseModel):
    format_type: Literal["Community posts"] = "Community posts"
    post_text: str = Field(..., min_length=2)
    engagement_question: Optional[str] = None
    poll_concept: Optional[str] = None
    poll_options: Optional[List[str]] = None
    visual_prompt: Optional[str] = None
    cta: str = Field(..., min_length=2)


ContentFormatPayload = Union[
    InstagramReelPayload,
    InstagramCarouselPayload,
    InstagramStoryPayload,
    InstagramStaticPayload,
    YouTubeLongFormPayload,
    YouTubeShortsPayload,
    YouTubeCommunityPayload,
]

FORMAT_PAYLOAD_MODELS: Dict[Tuple[str, str], Type[BaseModel]] = {
    ("instagram", "Reels"): InstagramReelPayload,
    ("instagram", "Carousel posts"): InstagramCarouselPayload,
    ("instagram", "Stories"): InstagramStoryPayload,
    ("instagram", "Static posts"): InstagramStaticPayload,
    ("youtube", "Long-form videos"): YouTubeLongFormPayload,
    ("youtube", "YouTube Shorts"): YouTubeShortsPayload,
    ("youtube", "Community posts"): YouTubeCommunityPayload,
}


def validate_format_payload(
    platform: str,
    content_format: str,
    raw_payload: Dict[str, Any],
) -> BaseModel:
    """Validate format-specific payload strictly against (platform, content_format)."""
    key = (platform.strip().lower(), content_format.strip())
    model_cls = FORMAT_PAYLOAD_MODELS.get(key)
    if model_cls is None:
        raise ValueError(
            f"Unsupported combination of platform='{platform}' and content_format='{content_format}'."
        )
    normalized = dict(raw_payload)
    normalized.setdefault("format_type", content_format.strip())
    return model_cls.model_validate(normalized)


# ---------------------------------------------------------------------------
# Quality Control & Approval Schemas
# ---------------------------------------------------------------------------


QCSeverityLiteral = Literal["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
QualitativeStatusLiteral = Literal[
    "COMPLETED",
    "SKIPPED_ON_DETERMINISTIC_FAIL",
    "UNAVAILABLE",
]


class QualityCheckItem(BaseModel):
    check_name: str = Field(..., min_length=1)
    status: QCOutcomeLiteral
    detail: str = Field(..., min_length=1)
    category: str = Field(default="general")
    severity: QCSeverityLiteral = Field(default="INFO")
    affected_field: str = Field(default="package")
    recommendation: Optional[str] = None


class QualityControlReport(BaseModel):
    overall_status: QCOutcomeLiteral
    checks: List[QualityCheckItem] = Field(..., min_length=1)
    blocking_issues: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    actionable_feedback: List[str] = Field(default_factory=list)
    reviewed_version: Optional[int] = None
    provenance_status: str = Field(default="unknown")
    deterministic_passed: bool = True
    qualitative_review_status: QualitativeStatusLiteral = "COMPLETED"
    qualitative_scores: Dict[str, int] = Field(default_factory=dict)
    overall_score: Optional[int] = Field(default=None, ge=0, le=100)
    verification_requirements: List[str] = Field(default_factory=list)
    checked_at: datetime


class ApprovalSubmitRequest(BaseModel):
    submitted_by: Optional[str] = Field(default=None, max_length=120)
    notes: Optional[str] = Field(default=None, max_length=1000)


class ApprovalApproveRequest(BaseModel):
    reviewed_by: str = Field(..., min_length=1, max_length=120)
    reviewer_notes: Optional[str] = Field(default=None, max_length=1000)

    @field_validator("reviewed_by")
    @classmethod
    def strip_reviewer(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reviewed_by cannot be blank")
        return cleaned

    @field_validator("reviewer_notes")
    @classmethod
    def strip_optional_notes(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ApprovalRejectRequest(BaseModel):
    reviewed_by: str = Field(..., min_length=1, max_length=120)
    reviewer_notes: Optional[str] = Field(default=None, max_length=1000)
    reason: Optional[str] = Field(default=None, max_length=1000)
    revision_requested: bool = Field(default=True)

    @field_validator("reviewed_by")
    @classmethod
    def strip_required_reviewer(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("reviewed_by cannot be blank")
        return cleaned

    @model_validator(mode="after")
    def require_rejection_reason(self) -> "ApprovalRejectRequest":
        raw_reason = self.reviewer_notes if self.reviewer_notes is not None else self.reason
        cleaned = (raw_reason or "").strip()
        if not cleaned:
            raise ValueError("A non-empty rejection reason (reviewer_notes or reason) is required.")
        self.reviewer_notes = cleaned
        return self


# ---------------------------------------------------------------------------
# Content Generation, Update & Response Schemas
# ---------------------------------------------------------------------------


class ContentGenerateRequest(BaseModel):
    business_id: str = Field(..., min_length=1, max_length=64)
    channel_id: str = Field(..., min_length=1, max_length=64)
    language: str = Field(..., min_length=2, max_length=32)
    content_format: str = Field(..., min_length=2, max_length=64)
    topic: Optional[str] = Field(default=None, min_length=2, max_length=300)
    objective: Optional[str] = Field(default=None, max_length=500)
    target_audience: Optional[str] = Field(default=None, max_length=300)
    tone_style: Optional[str] = Field(default=None, max_length=200)
    campaign_id: Optional[str] = Field(default=None, max_length=64)
    research_id: Optional[str] = Field(default=None, max_length=64)
    research_ids: List[str] = Field(default_factory=list)
    strategy_id: Optional[str] = Field(default=None, max_length=64)
    run_qc: bool = Field(default=True)
    acknowledge_topic_warning: bool = False
    topic_override_authorized: bool = False
    topic_override_reason: Optional[str] = Field(default=None, max_length=300)

    @field_validator("business_id", "channel_id", "language", "content_format")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace")
        return cleaned

    @field_validator("target_audience", "tone_style", "topic_override_reason")
    @classmethod
    def strip_optional_inputs(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @model_validator(mode="after")
    def require_topic_or_campaign(self) -> "ContentGenerateRequest":
        if not self.topic and not self.campaign_id and not self.research_id:
            raise ValueError("Provide at least a topic, campaign_id, or research_id.")
        return self


class ContentUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    topic: Optional[str] = Field(default=None, min_length=2, max_length=300)
    objective: Optional[str] = Field(default=None, max_length=500)
    hook: Optional[str] = Field(default=None, min_length=2)
    main_body: Optional[str] = Field(default=None, min_length=2)
    format_payload: Optional[Dict[str, Any]] = None
    caption_or_description: Optional[str] = Field(default=None, min_length=2)
    cta: Optional[str] = Field(default=None, min_length=2)
    hashtags_or_keywords: Optional[List[str]] = None
    visual_prompts: Optional[List[str]] = None
    thumbnail_concept: Optional[str] = None
    claims_requiring_verification: Optional[List[str]] = None

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "ContentUpdateRequest":
        if not self.model_fields_set:
            raise ValueError("At least one editable field must be provided.")
        return self


RegenerateSectionLiteral = Literal[
    "hook",
    "cta",
    "caption_or_description",
    "scene_or_item",
    "youtube_title_options",
    "thumbnail_concept",
]


class ContentRegenerateSectionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    business_id: Optional[str] = Field(default=None, max_length=64)
    section: RegenerateSectionLiteral
    instruction: Optional[str] = Field(default=None, max_length=500)
    item_number: Optional[int] = Field(default=None, ge=1, le=50)
    target_language: Optional[str] = Field(default=None, max_length=32)

    @field_validator("business_id", "instruction", "target_language")
    @classmethod
    def strip_optional_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ContentPackageResponse(BaseModel):
    id: str
    business_id: str
    channel_id: str
    campaign_id: Optional[str] = None
    research_id: Optional[str] = None
    research_ids: List[str] = Field(default_factory=list)
    strategy_id: Optional[str] = None
    topic: str
    objective: Optional[str] = None
    language: str
    platform: str
    content_format: str
    hook: str
    main_body: str
    format_payload: Dict[str, Any]
    caption_or_description: str
    cta: str
    hashtags_or_keywords: List[str] = Field(default_factory=list)
    visual_prompts: List[str] = Field(default_factory=list)
    thumbnail_concept: Optional[str] = None
    source_references: List[SourceReference] = Field(default_factory=list)
    claims_requiring_verification: List[str] = Field(default_factory=list)
    qc_status: QCStatusLiteral
    qc_results: Optional[QualityControlReport] = None
    approval_status: ApprovalStatusLiteral
    reviewer_notes: Optional[str] = None
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    version: int
    created_at: datetime
    updated_at: datetime


class ContentListResponse(BaseModel):
    packages: List[ContentPackageResponse]
    total: int
    page: int = 1
    page_size: int = 20
    total_pages: int = 0
