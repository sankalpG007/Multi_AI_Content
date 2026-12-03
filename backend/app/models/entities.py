"""SQLAlchemy ORM entities for Phase 1 persistence."""

from datetime import datetime, timezone
import uuid
from typing import Any, Dict, List, Optional

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _new_uuid() -> str:
    return str(uuid.uuid4())


class BusinessProfile(Base):
    """Persisted business profile metadata (no credentials stored)."""

    __tablename__ = "business_profiles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    business_types: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    social_accounts: Mapped[Dict[str, str]] = mapped_column(JSON, nullable=False)
    target_market: Mapped[str] = mapped_column(String(120), nullable=False)
    supported_languages: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    business_goals: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    content_categories: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    accuracy_guardrails: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    verified_knowledge_status: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    channels: Mapped[List["ChannelProfile"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
    )
    campaigns: Mapped[List["Campaign"]] = relationship(back_populates="business")
    knowledge_items: Mapped[List["BrandKnowledgeItem"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        order_by="BrandKnowledgeItem.created_at.desc()",
    )
    templates: Mapped[List["ContentTemplate"]] = relationship(
        back_populates="business",
        cascade="all, delete-orphan",
        order_by="ContentTemplate.created_at.desc()",
    )


class ChannelProfile(Base):
    """Persisted social media channel configuration."""

    __tablename__ = "channel_profiles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    business_id: Mapped[str] = mapped_column(ForeignKey("business_profiles.id"), nullable=False, index=True)
    business_name: Mapped[str] = mapped_column(String(200), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    account_url: Mapped[str] = mapped_column(String(500), nullable=False)
    supported_languages: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    target_market: Mapped[str] = mapped_column(String(120), nullable=False)
    business_goals: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    content_formats: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    target_audience: Mapped[str] = mapped_column(String(255), nullable=False)
    brand_tone: Mapped[str] = mapped_column(String(255), nullable=False)
    posting_frequency: Mapped[str] = mapped_column(String(255), nullable=False)
    visual_guidelines: Mapped[str] = mapped_column(String(255), nullable=False)
    hashtag_and_keyword_guidelines: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    business: Mapped["BusinessProfile"] = relationship(back_populates="channels")
    campaigns: Mapped[List["Campaign"]] = relationship(back_populates="channel")


class Campaign(Base):
    """Marketing campaign record created manually or via AI idea generation."""

    __tablename__ = "campaigns"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("business_profiles.id"), nullable=False, index=True)
    channel_id: Mapped[str] = mapped_column(ForeignKey("channel_profiles.id"), nullable=False, index=True)
    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    input_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="created")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    business: Mapped["BusinessProfile"] = relationship(back_populates="campaigns")
    channel: Mapped["ChannelProfile"] = relationship(back_populates="campaigns")
    research_results: Mapped[List["ResearchResult"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="ResearchResult.created_at.desc()",
    )
    strategies: Mapped[List["StrategyResult"]] = relationship(
        back_populates="campaign",
        cascade="all, delete-orphan",
        order_by="StrategyResult.created_at.desc()",
    )
    content_packages: Mapped[List["ContentPackage"]] = relationship(
        back_populates="campaign",
        order_by="ContentPackage.created_at.desc()",
    )


class ResearchResult(Base):
    """Web research and Gemini synthesis linked to a campaign."""

    __tablename__ = "research_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"), nullable=False, index=True)
    search_query: Mapped[str] = mapped_column(String(500), nullable=False)
    research_summary: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    key_findings: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    potential_content_angles: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    relevant_keywords: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    claims_requiring_company_verification: Mapped[List[str]] = mapped_column(
        JSON, nullable=False, default=list
    )
    research_limitations: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    campaign: Mapped["Campaign"] = relationship(back_populates="research_results")
    strategies: Mapped[List["StrategyResult"]] = relationship(back_populates="research_result")


class StrategyResult(Base):
    """Phase 1 strategy output derived from a campaign's saved research."""

    __tablename__ = "strategy_results"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    campaign_id: Mapped[str] = mapped_column(ForeignKey("campaigns.id"), nullable=False, index=True)
    research_id: Mapped[str] = mapped_column(ForeignKey("research_results.id"), nullable=False, index=True)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    suggested_campaign_themes: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    suggested_target_audience: Mapped[str] = mapped_column(Text, nullable=False)
    target_audience_is_hypothesis: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    campaign_objective: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_content_angles: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    recommended_formats: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    potential_cta: Mapped[str] = mapped_column(Text, nullable=False)
    suggested_keywords: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    compliance_notes: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)

    campaign: Mapped["Campaign"] = relationship(back_populates="strategies")
    research_result: Mapped["ResearchResult"] = relationship(back_populates="strategies")


class ContentPackage(Base):
    """Phase 2 generated content package with format payload, QC, and human approval."""

    __tablename__ = "content_packages"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    business_id: Mapped[str] = mapped_column(ForeignKey("business_profiles.id"), nullable=False, index=True)
    channel_id: Mapped[str] = mapped_column(ForeignKey("channel_profiles.id"), nullable=False, index=True)
    campaign_id: Mapped[Optional[str]] = mapped_column(ForeignKey("campaigns.id"), nullable=True, index=True)
    research_id: Mapped[Optional[str]] = mapped_column(ForeignKey("research_results.id"), nullable=True, index=True)
    research_ids: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    strategy_id: Mapped[Optional[str]] = mapped_column(ForeignKey("strategy_results.id"), nullable=True)

    topic: Mapped[str] = mapped_column(String(300), nullable=False)
    objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    content_format: Mapped[str] = mapped_column(String(64), nullable=False, index=True)

    hook: Mapped[str] = mapped_column(Text, nullable=False)
    main_body: Mapped[str] = mapped_column(Text, nullable=False)
    format_payload: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    caption_or_description: Mapped[str] = mapped_column(Text, nullable=False)
    cta: Mapped[str] = mapped_column(Text, nullable=False)
    hashtags_or_keywords: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    visual_prompts: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)
    thumbnail_concept: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    source_references: Mapped[List[Dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    claims_requiring_verification: Mapped[List[str]] = mapped_column(JSON, nullable=False, default=list)

    qc_status: Mapped[str] = mapped_column(String(16), nullable=False, default="NOT_RUN", index=True)
    qc_results: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)

    approval_status: Mapped[str] = mapped_column(String(32), nullable=False, default="draft", index=True)
    reviewer_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reviewed_by: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    reviewed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    business: Mapped["BusinessProfile"] = relationship()
    channel: Mapped["ChannelProfile"] = relationship()
    campaign: Mapped[Optional["Campaign"]] = relationship(back_populates="content_packages")
    research_result: Mapped[Optional["ResearchResult"]] = relationship()
    strategy_result: Mapped[Optional["StrategyResult"]] = relationship()
    scheduled_posts: Mapped[List["ScheduledPost"]] = relationship(
        back_populates="content_package",
        cascade="all, delete-orphan",
    )
    performance_metrics: Mapped[List["PostPerformanceMetric"]] = relationship(
        back_populates="content_package",
        cascade="all, delete-orphan",
    )


class BrandKnowledgeItem(Base):
    """Verified company knowledge entry strictly isolated per business."""

    __tablename__ = "brand_knowledge_items"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    business_id: Mapped[str] = mapped_column(
        ForeignKey("business_profiles.id"),
        nullable=False,
        index=True,
    )
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    source_label: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    business: Mapped["BusinessProfile"] = relationship(back_populates="knowledge_items")


class ContentTemplate(Base):
    """Reusable channel-validated prompt template per business."""

    __tablename__ = "content_templates"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    business_id: Mapped[str] = mapped_column(
        ForeignKey("business_profiles.id"),
        nullable=False,
        index=True,
    )
    channel_id: Mapped[str] = mapped_column(
        ForeignKey("channel_profiles.id"),
        nullable=False,
    )
    content_format: Mapped[str] = mapped_column(String(64), nullable=False)
    language: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    topic_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    objective: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    target_audience: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    tone_style: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    creation_mode: Mapped[str] = mapped_column(
        String(64),
        default="Standalone",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )

    business: Mapped["BusinessProfile"] = relationship(back_populates="templates")
    channel: Mapped["ChannelProfile"] = relationship()


class MediaAsset(Base):
    """Generated visual or uploaded brand asset strictly isolated by business_id."""

    __tablename__ = "media_assets"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    business_id: Mapped[str] = mapped_column(
        ForeignKey("business_profiles.id"),
        nullable=False,
        index=True,
    )
    content_id: Mapped[Optional[str]] = mapped_column(
        ForeignKey("content_packages.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    asset_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    prompt_used: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    aspect_ratio: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    relative_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(64), nullable=False)
    width: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    height: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )

    business: Mapped["BusinessProfile"] = relationship()
    content_package: Mapped[Optional["ContentPackage"]] = relationship()


class ScheduledPost(Base):
    """Calendar schedule slot for a human-approved ContentPackage."""

    __tablename__ = "scheduled_posts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    business_id: Mapped[str] = mapped_column(
        ForeignKey("business_profiles.id"),
        nullable=False,
        index=True,
    )
    channel_id: Mapped[str] = mapped_column(
        ForeignKey("channel_profiles.id"),
        nullable=False,
        index=True,
    )
    content_id: Mapped[str] = mapped_column(
        ForeignKey("content_packages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    scheduled_for: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    timezone_label: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="Asia/Kolkata",
    )
    status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="scheduled",
        index=True,
    )
    schedule_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        default="Content Studio User",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    business: Mapped["BusinessProfile"] = relationship()
    channel: Mapped["ChannelProfile"] = relationship()
    content_package: Mapped["ContentPackage"] = relationship(back_populates="scheduled_posts")


class PostPerformanceMetric(Base):
    """Recorded audience performance metrics for a ContentPackage, isolated by business_id."""

    __tablename__ = "post_performance_metrics"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_uuid)
    business_id: Mapped[str] = mapped_column(
        ForeignKey("business_profiles.id"),
        nullable=False,
        index=True,
    )
    channel_id: Mapped[str] = mapped_column(
        ForeignKey("channel_profiles.id"),
        nullable=False,
        index=True,
    )
    content_id: Mapped[str] = mapped_column(
        ForeignKey("content_packages.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    views: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    reach: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    likes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comments: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    saves: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    shares: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    watch_time_minutes: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    avg_view_duration_seconds: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    engagement_rate: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    performance_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utc_now,
        onupdate=_utc_now,
        nullable=False,
    )

    business: Mapped["BusinessProfile"] = relationship()
    channel: Mapped["ChannelProfile"] = relationship()
    content_package: Mapped["ContentPackage"] = relationship(back_populates="performance_metrics")
