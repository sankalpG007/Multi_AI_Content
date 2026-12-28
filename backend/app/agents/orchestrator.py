"""Deterministic orchestrator controlling business/channel routing and validation."""

from dataclasses import dataclass
from datetime import datetime
import io
import logging
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
import uuid

from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from app.agents.instagram_content_agent import InstagramContentAgent
from app.agents.quality_control_agent import QualityControlAgent
from app.agents.research_agent import ResearchAgent
from app.agents.section_regenerator import SectionRegenerator
from app.agents.strategy_agent import StrategyAgent
from app.agents.topic_validator import TopicValidator
from app.agents.youtube_content_agent import YouTubeContentAgent
from app.config import Settings, get_settings
from app.models.entities import Campaign, ResearchResult
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.campaign_repository import CampaignRepository
from app.repositories.catalog_repository import CatalogRepository
from app.repositories.content_repository import ContentRepository
from app.repositories.media_repository import MediaRepository
from app.repositories.schedule_repository import ScheduleRepository
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    PerformanceMetricListResponse,
    PerformanceMetricResponse,
    PerformanceMetricUpsertRequest,
)
from app.schemas.brand_studio import (
    BrandKnowledgeCreateRequest,
    BrandKnowledgeListResponse,
    BrandKnowledgeResponse,
    ContentTemplateCreateRequest,
    ContentTemplateListResponse,
    ContentTemplateResponse,
    DeleteConfirmationResponse,
)
from app.schemas.business import BusinessProfileSchema
from app.schemas.campaign import CampaignIdeasRequest, CampaignIdeasResponse
from app.schemas.channel import ChannelProfileSchema, ChannelUpdateRequest
from app.schemas.content import (
    FORMAT_PAYLOAD_MODELS,
    ApprovalApproveRequest,
    ApprovalRejectRequest,
    ApprovalSubmitRequest,
    ContentGenerateRequest,
    ContentListResponse,
    ContentPackageResponse,
    ContentRegenerateSectionRequest,
    ContentUpdateRequest,
)
from app.schemas.media import (
    GeneratedImagePromptResponse,
    GenerateImagePromptRequest,
    GenerateVisualRequest,
    MediaAssetListResponse,
    MediaAssetResponse,
)
from app.schemas.research import ResearchRequest, ResearchResponse, SourceReference
from app.schemas.schedule import (
    ContentDeleteResponse,
    ScheduleCreateRequest,
    ScheduledPostListResponse,
    ScheduledPostResponse,
    ScheduleUpdateRequest,
)
from app.schemas.strategy import StrategyRequest, StrategyResponse
from app.schemas.topic import TopicValidationRequest, TopicValidationResponse
from app.services.exceptions import (
    InvalidStateTransitionError,
    ResourceNotFoundError,
    ValidationRoutingError,
)
from app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

_LANGUAGE_ALIASES: Dict[str, str] = {
    "english": "English",
    "en": "English",
    "hindi": "Hindi",
    "hi": "Hindi",
    "hinglish": "Hinglish",
    "hi-latn": "Hinglish",
    "roman hindi": "Hinglish",
}

_FORMAT_DEFAULT_ASPECT_RATIOS: Dict[str, str] = {
    "Reels": "9:16",
    "YouTube Shorts": "9:16",
    "Stories": "9:16",
    "Long-form videos": "16:9",
    "Static posts": "3:4",
    "Carousel posts": "3:4",
    "Community posts": "3:4",
}

_MAX_UPLOAD_BYTES = 10 * 1024 * 1024
_ALLOWED_BRAND_ASSET_KINDS = ("brand_logo", "speaker_photo", "background_template")
_ALLOWED_CONTENT_UPLOAD_ASSET_KINDS = (
    "generated_visual",
    "thumbnail",
    "brand_logo",
    "speaker_photo",
    "background_template",
)
_ALLOWED_UPLOAD_MIMES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}
_ALLOWED_UPLOAD_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
_PIL_FORMAT_TO_EXT_MIME = {
    "PNG": (".png", "image/png"),
    "JPEG": (".jpg", "image/jpeg"),
    "WEBP": (".webp", "image/webp"),
}


class _GeminiImagePromptSpec(BaseModel):
    image_prompt: str = Field(..., min_length=15)
    text_overlay_suggestion: str = Field(..., min_length=2)
    composition_notes: str = Field(..., min_length=10)
    avoid_elements: str = Field(..., min_length=5)


@dataclass(frozen=True)
class ValidatedContext:
    """Validated business, channel, and normalized language for an execution."""

    business: BusinessProfileSchema
    channel: ChannelProfileSchema
    language: str


class OrchestratorAgent:
    """Deterministic application router; never delegates brand/channel selection to an LLM."""

    def __init__(
        self,
        *,
        catalog_repo: CatalogRepository,
        campaign_repo: CampaignRepository,
        research_agent: ResearchAgent,
        strategy_agent: StrategyAgent,
        content_repo: Optional[ContentRepository] = None,
        instagram_agent: Optional[InstagramContentAgent] = None,
        youtube_agent: Optional[YouTubeContentAgent] = None,
        quality_control_agent: Optional[QualityControlAgent] = None,
        topic_validator: Optional[TopicValidator] = None,
        section_regenerator: Optional[SectionRegenerator] = None,
        media_repo: Optional[MediaRepository] = None,
        schedule_repo: Optional[ScheduleRepository] = None,
        analytics_repo: Optional[AnalyticsRepository] = None,
        gemini_service: Optional[GeminiService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self._catalog_repo = catalog_repo
        self._campaign_repo = campaign_repo
        self._research_agent = research_agent
        self._strategy_agent = strategy_agent
        self._content_repo = content_repo
        self._instagram_agent = instagram_agent
        self._youtube_agent = youtube_agent
        self._qc_agent = quality_control_agent
        self._topic_validator = topic_validator or TopicValidator()
        self._section_regenerator = section_regenerator
        self._media_repo = media_repo
        self._schedule_repo = schedule_repo
        self._analytics_repo = analytics_repo
        self._gemini_service = gemini_service
        self._settings = settings or get_settings()

    def validate_and_load_context(
        self,
        *,
        business_id: str,
        channel_id: str,
        language: str,
    ) -> ValidatedContext:
        """Strictly validate business, channel ownership, active status, and language."""
        business = self._catalog_repo.get_business(business_id.strip())
        if business is None:
            raise ValidationRoutingError(
                f"Unknown business_id '{business_id}'.",
                error_code="unknown_business",
                status_code=400,
            )

        channel = self._catalog_repo.get_channel(channel_id.strip())
        if channel is None:
            raise ValidationRoutingError(
                f"Unknown channel_id '{channel_id}'.",
                error_code="unknown_channel",
                status_code=400,
            )

        if channel.business_id != business.business_id:
            raise ValidationRoutingError(
                f"Channel '{channel.channel_id}' belongs to business '{channel.business_id}', "
                f"not '{business.business_id}'.",
                error_code="business_channel_mismatch",
                status_code=400,
            )

        if not channel.is_active:
            raise ValidationRoutingError(
                f"Channel '{channel.channel_id}' is currently inactive.",
                error_code="inactive_channel",
                status_code=400,
            )

        normalized_language = self.normalize_language(language)
        if (
            normalized_language not in business.supported_languages
            or normalized_language not in channel.supported_languages
        ):
            raise ValidationRoutingError(
                f"Language '{language}' is not supported for business '{business.business_id}' "
                f"and channel '{channel.channel_id}'. Supported: {channel.supported_languages}.",
                error_code="unsupported_language",
                status_code=400,
            )

        return ValidatedContext(
            business=business,
            channel=channel,
            language=normalized_language,
        )

    @staticmethod
    def normalize_language(language: str) -> str:
        """Normalize supported language names/codes or raise ValidationRoutingError."""
        key = language.strip().lower()
        if key not in _LANGUAGE_ALIASES:
            raise ValidationRoutingError(
                f"Unsupported language '{language}'. Supported languages are: English, Hindi, Hinglish.",
                error_code="unsupported_language",
                status_code=400,
            )
        return _LANGUAGE_ALIASES[key]

    def validate_topic(self, request: TopicValidationRequest) -> TopicValidationResponse:
        """Validate whether a topic fits the selected business and channel without mutating it."""
        if request.channel_id:
            context = self.validate_and_load_context(
                business_id=request.business_id,
                channel_id=request.channel_id,
                language=request.language,
            )
            business = context.business
            normalized_language = context.language
        else:
            business = self._catalog_repo.get_business(request.business_id.strip())
            if business is None:
                raise ValidationRoutingError(
                    f"Unknown business_id '{request.business_id}'.",
                    error_code="unknown_business",
                    status_code=400,
                )
            normalized_language = self.normalize_language(request.language)
            if normalized_language not in business.supported_languages:
                raise ValidationRoutingError(
                    f"Language '{request.language}' is not supported for business '{business.business_id}'.",
                    error_code="unsupported_language",
                    status_code=400,
                )

        return self._topic_validator.validate(
            business=business,
            topic=request.topic,
            language=normalized_language,
            objective=request.objective,
            use_llm=request.use_llm,
        )

    def _enforce_topic_relevance(
        self,
        *,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        topic: str,
        language: str,
        objective: Optional[str],
        topic_override_authorized: bool,
        topic_override_reason: Optional[str],
    ) -> Optional[str]:
        """Enforce business-topic alignment, blocking clear mismatches unless audited override is provided."""
        verdict = self._topic_validator.validate(
            business=business,
            topic=topic,
            language=language,
            objective=objective,
            use_llm=False,
        )
        if verdict.classification == "unrelated":
            if topic_override_authorized:
                reason = (topic_override_reason or "").strip()
                if not reason:
                    raise ValidationRoutingError(
                        "Authorized topic override requires a non-empty topic_override_reason.",
                        error_code="missing_override_reason",
                        status_code=400,
                    )
                logger.warning(
                    "Authorized topic override applied",
                    extra={
                        "business_id": business.business_id,
                        "channel_id": channel.channel_id,
                    },
                )
                return f"Audited topic override approved: {reason}"

            error_code = (
                "topic_business_mismatch"
                if verdict.is_cross_business_mismatch
                else "unrelated_topic"
            )
            raise ValidationRoutingError(
                verdict.reason,
                error_code=error_code,
                status_code=400,
                details=verdict.model_dump(),
            )

        if verdict.classification == "ambiguous":
            logger.info(
                "Proceeding with ambiguous topic warning",
                extra={
                    "business_id": business.business_id,
                    "channel_id": channel.channel_id,
                },
            )
            return f"Ambiguous topic relevance warning: {verdict.reason}"

        return None

    def generate_campaign_ideas(self, request: CampaignIdeasRequest) -> CampaignIdeasResponse:
        """Validate routing, generate AI campaign ideas, and optionally persist campaigns."""
        context = self.validate_and_load_context(
            business_id=request.business_id,
            channel_id=request.channel_id,
            language=request.language,
        )
        logger.info(
            "Routing campaign ideas generation",
            extra={
                "business_id": context.business.business_id,
                "channel_id": context.channel.channel_id,
            },
        )
        winning_insights = (
            self._analytics_repo.get_winning_insights(
                business_id=context.business.business_id,
                limit=5,
            )
            if self._analytics_repo is not None
            else []
        )
        ideas = self._strategy_agent.generate_ideas(
            business=context.business,
            channel=context.channel,
            language=context.language,
            count=request.count,
            focus_area=request.focus_area,
            winning_insights=winning_insights or None,
        )

        if request.save_campaigns:
            for idea in ideas:
                campaign = self._campaign_repo.create_campaign(
                    business_id=context.business.business_id,
                    channel_id=context.channel.channel_id,
                    topic=idea.topic,
                    objective=idea.objective,
                    language=context.language,
                    input_type="ai_suggested",
                    status="suggested",
                )
                idea.campaign_id = campaign.id

        return CampaignIdeasResponse(
            business_id=context.business.business_id,
            channel_id=context.channel.channel_id,
            language=context.language,
            ideas=ideas,
        )

    def run_research(self, request: ResearchRequest) -> ResearchResponse:
        """Validate routing, execute grounded research, and persist campaign + research."""
        context = self.validate_and_load_context(
            business_id=request.business_id,
            channel_id=request.channel_id,
            language=request.language,
        )
        logger.info(
            "Routing topic research",
            extra={
                "business_id": context.business.business_id,
                "channel_id": context.channel.channel_id,
            },
        )
        topic_audit_note = self._enforce_topic_relevance(
            business=context.business,
            channel=context.channel,
            topic=request.topic,
            language=context.language,
            objective=request.objective,
            topic_override_authorized=request.topic_override_authorized,
            topic_override_reason=request.topic_override_reason,
        )

        draft = self._research_agent.run(
            business=context.business,
            channel=context.channel,
            topic=request.topic,
            language=context.language,
            objective=request.objective,
        )

        verification_claims = list(draft.claims_requiring_company_verification)
        limitations = list(draft.research_limitations)
        if topic_audit_note:
            verification_claims.append(topic_audit_note)
            if "override" in topic_audit_note.lower():
                limitations.append(topic_audit_note)

        campaign = self._campaign_repo.create_campaign(
            business_id=context.business.business_id,
            channel_id=context.channel.channel_id,
            topic=request.topic,
            objective=request.objective,
            language=context.language,
            input_type="manual",
            status="researched",
        )
        research_row = self._campaign_repo.create_research_result(
            campaign=campaign,
            search_query=draft.search_query,
            research_summary=draft.research_summary,
            sources=draft.source_references,
            key_findings=draft.key_findings,
            potential_content_angles=draft.potential_content_angles,
            relevant_keywords=draft.relevant_keywords,
            claims_requiring_company_verification=verification_claims,
            research_limitations=limitations,
        )
        return self._campaign_repo.to_research_response(campaign, research_row)

    def run_strategy(self, request: StrategyRequest) -> StrategyResponse:
        """Validate routing + saved research ownership and generate Phase 1 strategy."""
        campaign = self._campaign_repo.get_campaign_entity(request.campaign_id)
        if campaign is None:
            raise ResourceNotFoundError(
                f"Campaign '{request.campaign_id}' was not found.",
                error_code="campaign_not_found",
            )

        requested_language = request.language or campaign.language
        context = self.validate_and_load_context(
            business_id=request.business_id,
            channel_id=request.channel_id,
            language=requested_language,
        )

        if campaign.business_id != context.business.business_id or campaign.channel_id != context.channel.channel_id:
            self._raise_campaign_ownership_error(
                campaign=campaign,
                business_id=context.business.business_id,
                channel_id=context.channel.channel_id,
            )

        if request.research_id:
            research_row = self._campaign_repo.get_research_entity(request.research_id)
            if research_row is None or research_row.campaign_id != campaign.id:
                raise ResourceNotFoundError(
                    f"Research result '{request.research_id}' was not found for campaign '{campaign.id}'.",
                    error_code="research_not_found",
                )
        elif campaign.research_results:
            research_row = campaign.research_results[0]
        else:
            raise ValidationRoutingError(
                f"Campaign '{campaign.id}' has no saved research yet. Run POST /research first.",
                error_code="missing_research",
                status_code=400,
            )

        research_schema = self._campaign_repo.to_research_response(campaign, research_row)
        logger.info(
            "Routing strategy generation",
            extra={
                "business_id": context.business.business_id,
                "channel_id": context.channel.channel_id,
                "campaign_id": campaign.id,
            },
        )
        winning_insights = (
            self._analytics_repo.get_winning_insights(
                business_id=context.business.business_id,
                limit=5,
            )
            if self._analytics_repo is not None
            else []
        )
        draft = self._strategy_agent.generate_strategy(
            business=context.business,
            channel=context.channel,
            research=research_schema,
            language=context.language,
            winning_insights=winning_insights or None,
        )
        strategy_row = self._campaign_repo.create_strategy_result(
            campaign=campaign,
            research_result=research_row,
            language=context.language,
            suggested_campaign_themes=draft.suggested_campaign_themes,
            suggested_target_audience=draft.suggested_target_audience,
            target_audience_is_hypothesis=draft.target_audience_is_hypothesis,
            campaign_objective=draft.campaign_objective,
            suggested_content_angles=draft.suggested_content_angles,
            recommended_formats=draft.recommended_formats,
            potential_cta=draft.potential_cta,
            suggested_keywords=draft.suggested_keywords,
            compliance_notes=draft.compliance_notes,
        )
        return self._campaign_repo.to_strategy_response(campaign, strategy_row)

    @staticmethod
    def _raise_campaign_ownership_error(
        *,
        campaign: Campaign,
        business_id: str,
        channel_id: str,
    ) -> None:
        if campaign.business_id != business_id:
            raise ValidationRoutingError(
                f"Campaign '{campaign.id}' belongs to business '{campaign.business_id}', "
                f"not '{business_id}'.",
                error_code="campaign_business_mismatch",
                status_code=400,
            )
        if campaign.channel_id != channel_id:
            raise ValidationRoutingError(
                f"Campaign '{campaign.id}' belongs to channel '{campaign.channel_id}', "
                f"not '{channel_id}'.",
                error_code="campaign_channel_mismatch",
                status_code=400,
            )

    @staticmethod
    def _normalize_channel_format(channel: ChannelProfileSchema, raw_format: str) -> str:
        allowed_map = {fmt.lower(): fmt for fmt in channel.content_formats}
        normalized = allowed_map.get(raw_format.strip().lower())
        if normalized is None:
            raise ValidationRoutingError(
                f"Content format '{raw_format}' is not supported for channel '{channel.channel_id}'. "
                f"Supported formats: {channel.content_formats}.",
                error_code="unsupported_content_format",
                status_code=400,
            )
        return normalized

    def _resolve_content_lineage(
        self,
        *,
        request: ContentGenerateRequest,
        context: ValidatedContext,
    ) -> Tuple[
        Optional[Campaign],
        Optional[ResearchResponse],
        List[SourceReference],
        List[str],
        Optional[StrategyResponse],
    ]:
        campaign: Optional[Campaign] = None
        if request.campaign_id:
            campaign = self._campaign_repo.get_campaign_entity(request.campaign_id)
            if campaign is None:
                raise ResourceNotFoundError(
                    f"Campaign '{request.campaign_id}' was not found.",
                    error_code="campaign_not_found",
                )
            self._raise_campaign_ownership_error(
                campaign=campaign,
                business_id=context.business.business_id,
                channel_id=context.channel.channel_id,
            )

        requested_research_ids: List[str] = []
        if request.research_id:
            requested_research_ids.append(request.research_id)
        for rid in request.research_ids:
            cleaned_rid = rid.strip()
            if cleaned_rid and cleaned_rid not in requested_research_ids:
                requested_research_ids.append(cleaned_rid)

        research_rows: List[Tuple[Campaign, ResearchResult]] = []
        for rid in requested_research_ids:
            row = self._campaign_repo.get_research_entity(rid)
            if row is None:
                raise ResourceNotFoundError(
                    f"Research result '{rid}' was not found.",
                    error_code="research_not_found",
                )
            parent_campaign = self._campaign_repo.get_campaign_entity(row.campaign_id)
            if parent_campaign is None:
                raise ResourceNotFoundError(
                    f"Parent campaign for research '{rid}' was not found.",
                    error_code="campaign_not_found",
                )
            self._raise_campaign_ownership_error(
                campaign=parent_campaign,
                business_id=context.business.business_id,
                channel_id=context.channel.channel_id,
            )
            if campaign is not None and row.campaign_id != campaign.id:
                raise ValidationRoutingError(
                    f"Research result '{rid}' belongs to campaign '{row.campaign_id}', "
                    f"not '{campaign.id}'.",
                    error_code="research_campaign_mismatch",
                    status_code=400,
                )
            if campaign is None:
                campaign = parent_campaign
            research_rows.append((parent_campaign, row))

        if not research_rows and campaign is not None and campaign.research_results:
            research_rows.append((campaign, campaign.research_results[0]))

        primary_research: Optional[ResearchResponse] = None
        extra_sources: List[SourceReference] = []
        resolved_research_ids: List[str] = []
        for idx, (parent_camp, res_row) in enumerate(research_rows):
            res_schema = self._campaign_repo.to_research_response(parent_camp, res_row)
            resolved_research_ids.append(res_row.id)
            if idx == 0:
                primary_research = res_schema
            else:
                extra_sources.extend(res_schema.source_references)

        strategy_schema: Optional[StrategyResponse] = None
        if request.strategy_id:
            strategy_row = self._campaign_repo.get_strategy_entity(request.strategy_id)
            if strategy_row is None:
                raise ResourceNotFoundError(
                    f"Strategy '{request.strategy_id}' was not found.",
                    error_code="strategy_not_found",
                )
            strat_campaign = self._campaign_repo.get_campaign_entity(strategy_row.campaign_id)
            if strat_campaign is None:
                raise ResourceNotFoundError(
                    f"Campaign for strategy '{request.strategy_id}' was not found.",
                    error_code="campaign_not_found",
                )
            self._raise_campaign_ownership_error(
                campaign=strat_campaign,
                business_id=context.business.business_id,
                channel_id=context.channel.channel_id,
            )
            if campaign is not None and strategy_row.campaign_id != campaign.id:
                raise ValidationRoutingError(
                    f"Strategy '{request.strategy_id}' belongs to campaign '{strategy_row.campaign_id}', "
                    f"not '{campaign.id}'.",
                    error_code="strategy_campaign_mismatch",
                    status_code=400,
                )
            strategy_schema = self._campaign_repo.to_strategy_response(strat_campaign, strategy_row)

        return campaign, primary_research, extra_sources, resolved_research_ids, strategy_schema

    def generate_content(self, request: ContentGenerateRequest) -> ContentPackageResponse:
        """Validate routing, generate platform content, and persist ContentPackage."""
        context = self.validate_and_load_context(
            business_id=request.business_id,
            channel_id=request.channel_id,
            language=request.language,
        )
        normalized_format = self._normalize_channel_format(
            context.channel,
            request.content_format,
        )

        platform_agents = {
            "instagram": self._instagram_agent,
            "youtube": self._youtube_agent,
        }
        platform_agent = platform_agents.get(context.channel.platform)
        if self._content_repo is None or platform_agent is None:
            raise ValidationRoutingError(
                f"Content generation for platform '{context.channel.platform}' is not configured.",
                error_code="unsupported_platform",
                status_code=400,
            )

        (
            campaign,
            primary_research,
            extra_sources,
            resolved_research_ids,
            strategy_schema,
        ) = self._resolve_content_lineage(request=request, context=context)

        topic = (request.topic or (campaign.topic if campaign else None) or "").strip()
        if not topic:
            raise ValidationRoutingError(
                "A topic is required when the linked campaign has no topic.",
                error_code="missing_topic",
                status_code=400,
            )
        objective = request.objective or (campaign.objective if campaign else None)

        topic_audit_note = self._enforce_topic_relevance(
            business=context.business,
            channel=context.channel,
            topic=topic,
            language=context.language,
            objective=objective,
            topic_override_authorized=request.topic_override_authorized,
            topic_override_reason=request.topic_override_reason,
        )

        logger.info(
            "Routing %s content generation",
            context.channel.platform,
            extra={
                "business_id": context.business.business_id,
                "channel_id": context.channel.channel_id,
                "campaign_id": campaign.id if campaign else None,
            },
        )
        verified_knowledge = self._catalog_repo.list_knowledge_items(
            context.business.business_id,
            active_only=True,
        )
        draft = platform_agent.generate(
            business=context.business,
            channel=context.channel,
            content_format=normalized_format,
            language=context.language,
            topic=topic,
            objective=objective,
            target_audience=request.target_audience,
            tone_style=request.tone_style,
            research=primary_research,
            extra_sources=extra_sources,
            strategy=strategy_schema,
            verified_knowledge=verified_knowledge,
        )

        claims = list(draft.claims_requiring_verification)
        if topic_audit_note and topic_audit_note not in claims:
            claims.append(topic_audit_note)

        return self._content_repo.create_content_package(
            business_id=context.business.business_id,
            channel_id=context.channel.channel_id,
            platform=context.channel.platform,
            content_format=normalized_format,
            language=context.language,
            topic=topic,
            objective=objective,
            hook=draft.hook,
            main_body=draft.main_body,
            format_payload=draft.format_payload,
            caption_or_description=draft.caption_or_description,
            cta=draft.cta,
            hashtags_or_keywords=draft.hashtags_or_keywords,
            visual_prompts=draft.visual_prompts,
            thumbnail_concept=draft.thumbnail_concept,
            campaign_id=campaign.id if campaign else None,
            research_id=resolved_research_ids[0] if resolved_research_ids else None,
            research_ids=resolved_research_ids,
            strategy_id=strategy_schema.strategy_id if strategy_schema else None,
            source_references=draft.source_references,
            claims_requiring_verification=claims,
        )

    def run_quality_check(self, content_id: str) -> ContentPackageResponse:
        """Load a persisted ContentPackage, run independent QC, and save results."""
        if self._content_repo is None or self._qc_agent is None:
            raise RuntimeError("Quality control dependencies are not configured on OrchestratorAgent.")

        package = self._content_repo.get_content_package(content_id)
        if package is None:
            raise ResourceNotFoundError(
                f"Content package '{content_id}' was not found.",
                error_code="content_not_found",
            )

        business = self._catalog_repo.get_business(package.business_id)
        channel = self._catalog_repo.get_channel(package.channel_id)

        linked_urls: Optional[Set[str]] = None
        research_ids = list(dict.fromkeys(package.research_ids or ([] if package.research_id is None else [package.research_id])))
        if research_ids:
            linked_urls = set()
            for rid in research_ids:
                res_row = self._campaign_repo.get_research_entity(rid)
                if res_row is not None:
                    for src in (res_row.sources or []):
                        if isinstance(src, dict) and src.get("url"):
                            linked_urls.add(str(src["url"]))

        logger.info(
            "Running independent quality control check",
            extra={
                "business_id": package.business_id,
                "channel_id": package.channel_id,
                "campaign_id": package.campaign_id,
            },
        )
        verified_knowledge = (
            self._catalog_repo.list_knowledge_items(
                business.business_id,
                active_only=True,
            )
            if business is not None
            else []
        )
        report = self._qc_agent.evaluate(
            package=package,
            business=business,
            channel=channel,
            linked_research_urls=linked_urls,
            verified_knowledge=verified_knowledge,
        )
        return self._content_repo.save_quality_control_result(package.id, report)

    def list_content(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        platform: Optional[str] = None,
        content_format: Optional[str] = None,
        language: Optional[str] = None,
        qc_status: Optional[str] = None,
        approval_status: Optional[str] = None,
        campaign_id: Optional[str] = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> ContentListResponse:
        """Validate list filters and return a paginated list of content packages."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")

        if business_id is not None:
            business = self._catalog_repo.get_business(business_id.strip())
            if business is None:
                raise ValidationRoutingError(
                    f"Unknown business_id '{business_id}'.",
                    error_code="unknown_business",
                    status_code=400,
                )
            business_id = business.business_id

        if channel_id is not None:
            channel = self._catalog_repo.get_channel(channel_id.strip())
            if channel is None:
                raise ValidationRoutingError(
                    f"Unknown channel_id '{channel_id}'.",
                    error_code="unknown_channel",
                    status_code=400,
                )
            if business_id is not None and channel.business_id != business_id:
                raise ValidationRoutingError(
                    f"Channel '{channel.channel_id}' belongs to business '{channel.business_id}', not '{business_id}'.",
                    error_code="business_channel_mismatch",
                    status_code=400,
                )
            if platform is not None and channel.platform != platform:
                raise ValidationRoutingError(
                    f"Channel '{channel.channel_id}' is on platform '{channel.platform}', not '{platform}'.",
                    error_code="platform_channel_mismatch",
                    status_code=400,
                )
            channel_id = channel.channel_id

        normalized_format: Optional[str] = None
        if content_format is not None:
            known_formats = {fmt.lower(): fmt for (_, fmt) in FORMAT_PAYLOAD_MODELS}
            normalized_format = known_formats.get(content_format.strip().lower())
            if normalized_format is None:
                raise ValidationRoutingError(
                    f"Unsupported content_format '{content_format}'.",
                    error_code="unsupported_content_format",
                    status_code=400,
                )

        normalized_language: Optional[str] = None
        if language is not None:
            normalized_language = self.normalize_language(language)

        if created_after is not None and created_before is not None and created_after > created_before:
            raise ValidationRoutingError(
                "created_after must be earlier than or equal to created_before.",
                error_code="invalid_date_range",
                status_code=400,
            )

        return self._content_repo.list_content_packages_paginated(
            business_id=business_id,
            channel_id=channel_id,
            platform=platform,
            campaign_id=campaign_id,
            content_format=normalized_format,
            language=normalized_language,
            approval_status=approval_status,
            qc_status=qc_status,
            created_after=created_after,
            created_before=created_before,
            page=page,
            page_size=page_size,
        )

    def get_content(self, content_id: str) -> ContentPackageResponse:
        """Retrieve a single persisted content package or raise 404."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")
        package = self._content_repo.get_content_package(content_id)
        if package is None:
            raise ResourceNotFoundError(
                f"Content package '{content_id}' was not found.",
                error_code="content_not_found",
            )
        return package

    def update_content(
        self,
        content_id: str,
        updates: ContentUpdateRequest,
    ) -> ContentPackageResponse:
        """Edit an eligible draft/revision content package via ContentRepository."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")
        return self._content_repo.update_content_package(content_id, updates)

    def regenerate_content_section(
        self,
        content_id: str,
        request: ContentRegenerateSectionRequest,
    ) -> ContentPackageResponse:
        """Safely regenerate one section, bumping version and resetting QC/approval."""
        if self._content_repo is None or self._section_regenerator is None:
            raise RuntimeError("Selective section regeneration is not configured on OrchestratorAgent.")

        package = self.get_content(content_id)
        if request.business_id and request.business_id != package.business_id:
            raise ValidationRoutingError(
                f"Content package '{content_id}' belongs to business '{package.business_id}', not '{request.business_id}'.",
                error_code="business_channel_mismatch",
                status_code=400,
            )

        context = self.validate_and_load_context(
            business_id=package.business_id,
            channel_id=package.channel_id,
            language=package.language,
        )
        if package.approval_status not in ("draft", "needs_revision", "rejected"):
            raise InvalidStateTransitionError(
                f"Cannot regenerate section while approval_status='{package.approval_status}'. "
                "Approved or pending_review content is edit-locked.",
                error_code="content_edit_locked",
            )

        target_language: Optional[str] = None
        if request.target_language:
            target_language = self.normalize_language(request.target_language)
            if target_language not in context.channel.supported_languages:
                raise ValidationRoutingError(
                    f"Language '{request.target_language}' is not supported for channel '{context.channel.channel_id}'.",
                    error_code="unsupported_language",
                    status_code=400,
                )

        updates = self._section_regenerator.regenerate_section(
            package=package,
            business=context.business,
            channel=context.channel,
            section=request.section,
            instruction=request.instruction,
            item_number=request.item_number,
            target_language=target_language,
        )
        return self._content_repo.update_content_package(content_id, updates)

    def submit_content_for_review(
        self,
        content_id: str,
        request: Optional[ApprovalSubmitRequest] = None,
    ) -> ContentPackageResponse:
        """Submit a QC-eligible content package for human review."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")
        notes = request.notes if request is not None else None
        return self._content_repo.submit_for_approval(content_id, notes=notes)

    def approve_content(
        self,
        content_id: str,
        request: ApprovalApproveRequest,
    ) -> ContentPackageResponse:
        """Approve a pending_review content package with human reviewer attribution."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")
        return self._content_repo.approve_content(
            content_id,
            reviewed_by=request.reviewed_by,
            reviewer_notes=request.reviewer_notes,
        )

    def push_to_air(self, content_id: str) -> ContentPackageResponse:
        """Directly mark content as ready to air without requiring QC or Approval Center."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")
        return self._content_repo.push_to_air(content_id)

    def reject_content(
        self,
        content_id: str,
        request: ApprovalRejectRequest,
    ) -> ContentPackageResponse:
        """Reject a pending_review content package into needs_revision with a required reason."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")
        return self._content_repo.reject_content(
            content_id,
            reviewed_by=request.reviewed_by,
            reviewer_notes=request.reviewer_notes or "",
            revision_requested=request.revision_requested,
        )

    def _require_business(self, business_id: str) -> BusinessProfileSchema:
        business = self._catalog_repo.get_business(business_id.strip())
        if business is None:
            raise ResourceNotFoundError(
                f"Business '{business_id}' was not found.",
                error_code="unknown_business",
            )
        return business

    def update_channel_guidelines(
        self,
        channel_id: str,
        updates: ChannelUpdateRequest,
    ) -> ChannelProfileSchema:
        """Update persistent editable brand/channel guidelines on a ChannelProfile."""
        channel = self._catalog_repo.update_channel_guidelines(channel_id.strip(), updates)
        if channel is None:
            raise ResourceNotFoundError(
                f"Channel '{channel_id}' was not found.",
                error_code="channel_not_found",
            )
        return channel

    def list_business_knowledge(
        self,
        business_id: str,
        *,
        active_only: bool = True,
    ) -> BrandKnowledgeListResponse:
        """List verified knowledge items scoped strictly to one business."""
        business = self._require_business(business_id)
        items = self._catalog_repo.list_knowledge_items(
            business.business_id,
            active_only=active_only,
        )
        return BrandKnowledgeListResponse(
            business_id=business.business_id,
            items=items,
            total=len(items),
        )

    def create_business_knowledge(
        self,
        business_id: str,
        payload: BrandKnowledgeCreateRequest,
    ) -> BrandKnowledgeResponse:
        """Create a verified knowledge item for a single business."""
        business = self._require_business(business_id)
        return self._catalog_repo.create_knowledge_item(business.business_id, payload)

    def delete_business_knowledge(
        self,
        business_id: str,
        item_id: str,
    ) -> DeleteConfirmationResponse:
        """Delete a verified knowledge item only if it belongs to the specified business."""
        business = self._require_business(business_id)
        deleted = self._catalog_repo.delete_knowledge_item(business.business_id, item_id.strip())
        if not deleted:
            raise ResourceNotFoundError(
                f"Knowledge item '{item_id}' was not found for business '{business.business_id}'.",
                error_code="knowledge_not_found",
            )
        return DeleteConfirmationResponse(
            deleted=True,
            id=item_id.strip(),
            business_id=business.business_id,
        )

    def list_templates(
        self,
        *,
        business_id: Optional[str] = None,
    ) -> ContentTemplateListResponse:
        """List reusable content templates, optionally scoped to one business."""
        normalized_business_id: Optional[str] = None
        if business_id is not None:
            business = self._catalog_repo.get_business(business_id.strip())
            if business is None:
                raise ValidationRoutingError(
                    f"Unknown business_id '{business_id}'.",
                    error_code="unknown_business",
                    status_code=400,
                )
            normalized_business_id = business.business_id
        templates = self._catalog_repo.list_templates(business_id=normalized_business_id)
        return ContentTemplateListResponse(templates=templates, total=len(templates))

    def create_template(
        self,
        payload: ContentTemplateCreateRequest,
    ) -> ContentTemplateResponse:
        """Validate business/channel/format/language ownership and persist a content template."""
        context = self.validate_and_load_context(
            business_id=payload.business_id,
            channel_id=payload.channel_id,
            language=payload.language,
        )
        normalized_format = self._normalize_channel_format(
            context.channel,
            payload.content_format,
        )
        normalized_payload = ContentTemplateCreateRequest(
            business_id=context.business.business_id,
            channel_id=context.channel.channel_id,
            content_format=normalized_format,
            language=context.language,
            name=payload.name,
            topic_prompt=payload.topic_prompt,
            objective=payload.objective,
            target_audience=payload.target_audience,
            tone_style=payload.tone_style,
            creation_mode=payload.creation_mode,
        )
        return self._catalog_repo.create_template(normalized_payload)

    def delete_template(self, template_id: str) -> DeleteConfirmationResponse:
        """Delete a reusable content template by ID."""
        deleted = self._catalog_repo.delete_template(template_id.strip())
        if not deleted:
            raise ResourceNotFoundError(
                f"Template '{template_id}' was not found.",
                error_code="template_not_found",
            )
        return DeleteConfirmationResponse(deleted=True, id=template_id.strip())

    def _safe_relative_to_data_dir(self, file_path: Path) -> str:
        data_root = self._settings.data_dir.resolve()
        resolved = file_path.resolve()
        if not resolved.is_relative_to(data_root):
            raise ValidationRoutingError(
                "Resolved media file path escapes the configured data directory.",
                error_code="invalid_media_path",
                status_code=400,
            )
        return resolved.relative_to(data_root).as_posix()

    def _build_safe_visual_prompt(
        self,
        *,
        package: ContentPackageResponse,
        business: Optional[BusinessProfileSchema],
        channel: Optional[ChannelProfileSchema],
        request: GenerateVisualRequest,
        aspect_ratio: str,
    ) -> str:
        if request.prompt_override:
            subject = request.prompt_override
        elif request.visual_type == "thumbnail":
            subject = (
                package.thumbnail_concept
                or (package.visual_prompts[0] if package.visual_prompts else None)
                or package.topic
            )
        else:
            subject = (
                (package.visual_prompts[0] if package.visual_prompts else None)
                or package.thumbnail_concept
                or package.topic
            )

        style_notes = ""
        if channel and channel.visual_guidelines and not channel.visual_guidelines.startswith("Pending"):
            style_notes = f" Channel visual style: {channel.visual_guidelines}."

        if package.business_id == "real_estate":
            safety = (
                "Brand safety: Real estate educational visual for Real Game Changer by Dr. Amol Mourya. "
                "Do NOT invent or render unverified property prices, rupee amounts, RERA numbers, or guaranteed ROI percentages."
            )
        elif package.business_id == "numerology":
            safety = (
                "Brand safety: Traditional and symbolic numerology aesthetic for Megha Maurya - Numerology & Astro. "
                "Do NOT depict scientific-proof claims or guaranteed financial, health, or life outcomes."
            )
        else:
            brand_name = business.company_name if business else package.business_id
            safety = f"Brand safety: Keep imagery clean, educational, and aligned with {brand_name}."

        role_desc = (
            "high-impact social media video thumbnail"
            if request.visual_type == "thumbnail"
            else f"{package.platform} {package.content_format} visual graphic"
        )
        return (
            f"Create a clean, modern {role_desc} ({aspect_ratio} composition) for: {subject}.{style_notes} "
            f"{safety} Avoid garbled text, watermarks, or cluttered overlays."
        )

    def generate_content_visual(
        self,
        content_id: str,
        request: GenerateVisualRequest,
    ) -> MediaAssetResponse:
        """Generate a Gemini native image asset for a content package and persist it."""
        if self._content_repo is None or self._media_repo is None or self._gemini_service is None:
            raise RuntimeError("Content repo, media repo, and GeminiService must be configured.")

        package = self._content_repo.get_content_package(content_id.strip())
        if package is None:
            raise ResourceNotFoundError(
                f"Content package '{content_id}' was not found.",
                error_code="content_not_found",
            )

        business = self._catalog_repo.get_business(package.business_id)
        channel = self._catalog_repo.get_channel(package.channel_id)
        default_ratio = _FORMAT_DEFAULT_ASPECT_RATIOS.get(package.content_format, "1:1")
        aspect_ratio = request.aspect_ratio or default_ratio

        full_prompt = self._build_safe_visual_prompt(
            package=package,
            business=business,
            channel=channel,
            request=request,
            aspect_ratio=aspect_ratio,
        )
        raw_bytes, _ = self._gemini_service.generate_image(
            full_prompt,
            aspect_ratio=aspect_ratio,
        )

        self._settings.ensure_media_directories((package.business_id,))
        asset_id = str(uuid.uuid4())
        file_name = f"{asset_id}.png"
        target_path = self._settings.generated_media_dir / package.business_id / file_name

        try:
            with Image.open(io.BytesIO(raw_bytes)) as img:
                img.load()
                width, height = img.size
                img.save(target_path, format="PNG")
        except (UnidentifiedImageError, OSError, Exception) as exc:
            raise ValidationRoutingError(
                f"Could not process generated image bytes: {exc}",
                error_code="invalid_generated_image",
                status_code=502,
            ) from exc

        rel_path = self._safe_relative_to_data_dir(target_path)
        title_suffix = "Thumbnail" if request.visual_type == "thumbnail" else "Visual"
        title = f"{package.topic[:150]} ({title_suffix})"
        return self._media_repo.create_asset(
            asset_id=asset_id,
            business_id=package.business_id,
            content_id=package.id,
            asset_kind=request.visual_type,
            title=title,
            prompt_used=full_prompt,
            aspect_ratio=aspect_ratio,
            file_name=file_name,
            relative_path=rel_path,
            mime_type="image/png",
            width=width,
            height=height,
        )

    def generate_content_image_prompt(
        self,
        content_id: str,
        request: GenerateImagePromptRequest,
    ) -> GeneratedImagePromptResponse:
        """Generate a free-tier-friendly Canva/Gemini image prompt and persist it on the package."""
        if self._content_repo is None or self._gemini_service is None:
            raise RuntimeError("Content repo and GeminiService must be configured.")

        package = self._content_repo.get_content_package(content_id.strip())
        if package is None:
            raise ResourceNotFoundError(
                f"Content package '{content_id}' was not found.",
                error_code="content_not_found",
            )
        business = self._catalog_repo.get_business(package.business_id)
        channel = self._catalog_repo.get_channel(package.channel_id)
        if business is None or channel is None:
            raise ResourceNotFoundError(
                f"Business or channel profile for content package '{content_id}' was not found.",
                error_code="profile_not_found",
            )

        default_ratio = _FORMAT_DEFAULT_ASPECT_RATIOS.get(package.content_format, "3:4")
        aspect_ratio = request.aspect_ratio or default_ratio
        guardrails = "\n".join(f"- {rule}" for rule in business.accuracy_guardrails)

        ref_image_bytes: Optional[bytes] = None
        ref_mime_type: Optional[str] = None
        if request.reference_image_base64:
            import base64
            import binascii

            raw_b64 = request.reference_image_base64
            if "," in raw_b64 and raw_b64.startswith("data:"):
                raw_b64 = raw_b64.split(",", 1)[1]
            try:
                ref_image_bytes = base64.b64decode(raw_b64, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise BusinessRuleError(
                    "Invalid base64 encoding for reference image.",
                    error_code="invalid_reference_image",
                ) from exc
            if len(ref_image_bytes) > _MAX_UPLOAD_BYTES:
                raise BusinessRuleError(
                    "Reference image exceeds the 10 MB maximum size.",
                    error_code="reference_image_too_large",
                )
            ref_mime_type = request.reference_image_mime_type or "image/png"

        domain_safety = (
            "NEVER include fabricated property prices, rupee figures, RERA registration numbers, or guaranteed ROI badges."
            if business.business_id == "real_estate"
            else (
                "Keep traditional/symbolic Indian numerology aesthetics; NEVER claim scientific proof or promise guaranteed health, wealth, or life outcomes."
                if business.business_id == "numerology"
                else "Keep all visual copy factual and aligned with brand safety."
            )
        )
        visual_style = (
            channel.visual_guidelines
            if channel.visual_guidelines and not channel.visual_guidelines.startswith("Pending")
            else "Modern, high-contrast editorial design with clean negative space for typography"
        )

        system_instruction = (
            "You are a senior social media art director crafting ready-to-paste image generation prompts "
            "for Google Gemini web app, Canva Magic Media, and Midjourney.\n"
            f"Brand: {business.company_name} ({business.business_id}) | Channel: {channel.channel_id} ({package.platform}).\n"
            f"Channel visual guidelines: {visual_style}.\n"
            f"Channel tone: {channel.brand_tone}.\n"
            f"Strict accuracy rules:\n{guardrails}\n- {domain_safety}"
        )

        prompt_parts = [
            f"Design a {request.visual_type} image brief for aspect ratio {aspect_ratio}.",
            f"Platform & Format: {package.platform.title()} — {package.content_format} ({package.language}).",
            f"Topic: {package.topic}",
            f"Opening Hook: {package.hook}",
        ]
        if package.language == "Hinglish":
            prompt_parts.append(
                "Language note: Keep text_overlay_suggestion in natural Hinglish or crisp English using Roman/English letters only (do NOT use Devanagari script)."
            )
        if package.thumbnail_concept:
            prompt_parts.append(f"Existing Thumbnail Concept: {package.thumbnail_concept}")
        if package.visual_prompts:
            prompt_parts.append(f"Existing Visual Cue: {package.visual_prompts[0]}")
        if request.custom_note:
            prompt_parts.append(f"User Custom Note: {request.custom_note}")
        if ref_image_bytes:
            prompt_parts.append(
                "REFERENCE IMAGE ATTACHED: Carefully analyze the attached reference image and ensure the generated "
                "image_prompt explicitly matches its visual style, composition, color palette, mood, lighting, and layout "
                f"while adapting it for the {aspect_ratio} aspect ratio and this post's topic."
            )
        prompt_parts.append(
            "Return JSON with: image_prompt (detailed scene, lighting, framing, style, aspect ratio ready to paste), "
            "text_overlay_suggestion (short 3-6 word headline), composition_notes (colors, lighting, safe text area), "
            "and avoid_elements (what to exclude for brand safety and visual quality)."
        )

        spec = self._gemini_service.generate_structured(
            "\n".join(prompt_parts),
            response_model=_GeminiImagePromptSpec,
            system_instruction=system_instruction,
            temperature=0.3,
            image_bytes=ref_image_bytes,
            image_mime_type=ref_mime_type,
        )

        saved_prompt = spec.image_prompt.strip()
        self._content_repo.save_visual_prompt_note(
            package.id,
            visual_type=request.visual_type,
            prompt_text=saved_prompt,
        )

        return GeneratedImagePromptResponse(
            content_id=package.id,
            business_id=package.business_id,
            visual_type=request.visual_type,
            aspect_ratio=aspect_ratio,
            image_prompt=saved_prompt,
            text_overlay_suggestion=spec.text_overlay_suggestion.strip(),
            composition_notes=spec.composition_notes.strip(),
            avoid_elements=spec.avoid_elements.strip(),
            used_reference_image=bool(ref_image_bytes),
        )

    def list_content_assets(self, content_id: str) -> MediaAssetListResponse:
        """List generated or linked media assets for one content package."""
        if self._content_repo is None or self._media_repo is None:
            raise RuntimeError("Content and media repositories must be configured.")
        package = self._content_repo.get_content_package(content_id.strip())
        if package is None:
            raise ResourceNotFoundError(
                f"Content package '{content_id}' was not found.",
                error_code="content_not_found",
            )
        assets = self._media_repo.list_content_assets(
            package.id,
            business_id=package.business_id,
        )
        return MediaAssetListResponse(
            assets=assets,
            total=len(assets),
            business_id=package.business_id,
            content_id=package.id,
        )

    def upload_business_asset(
        self,
        *,
        business_id: str,
        asset_kind: str,
        title: Optional[str],
        filename: Optional[str],
        content_type: Optional[str],
        file_bytes: bytes,
        content_id: Optional[str] = None,
    ) -> MediaAssetResponse:
        """Validate and persist an uploaded brand image or content package visual."""
        if self._media_repo is None:
            raise RuntimeError("MediaRepository is not configured on OrchestratorAgent.")
        business = self._require_business(business_id)

        clean_content_id: Optional[str] = (content_id or "").strip() or None
        if clean_content_id is not None:
            if self._content_repo is None:
                raise RuntimeError("ContentRepository is not configured on OrchestratorAgent.")
            package = self._content_repo.get_content_package(clean_content_id)
            if package is None:
                raise ResourceNotFoundError(
                    f"Content package '{clean_content_id}' was not found.",
                    error_code="content_not_found",
                )
            if package.business_id != business.business_id:
                raise ValidationRoutingError(
                    f"Content package '{clean_content_id}' belongs to business '{package.business_id}', "
                    f"not '{business.business_id}'.",
                    error_code="business_content_mismatch",
                    status_code=400,
                )

        clean_kind = asset_kind.strip()
        allowed_kinds = (
            _ALLOWED_CONTENT_UPLOAD_ASSET_KINDS
            if clean_content_id is not None
            else _ALLOWED_BRAND_ASSET_KINDS
        )
        if clean_kind not in allowed_kinds:
            raise ValidationRoutingError(
                f"Unsupported asset_kind '{asset_kind}'. Must be one of: {', '.join(allowed_kinds)}.",
                error_code="invalid_asset_kind",
                status_code=400,
            )

        if len(file_bytes) > _MAX_UPLOAD_BYTES:
            raise ValidationRoutingError(
                "Uploaded file exceeds the 10 MB maximum size limit.",
                error_code="file_too_large",
                status_code=413,
            )
        if not file_bytes:
            raise ValidationRoutingError(
                "Uploaded file is empty.",
                error_code="invalid_media_file",
                status_code=400,
            )

        if filename:
            suffix = Path(filename).suffix.lower()
            if suffix and suffix not in _ALLOWED_UPLOAD_EXTS:
                raise ValidationRoutingError(
                    f"Unsupported image extension '{suffix}'. Allowed: .png, .jpg, .jpeg, .webp.",
                    error_code="invalid_media_file",
                    status_code=400,
                )

        if content_type:
            cleaned_mime = content_type.lower().split(";")[0].strip()
            if cleaned_mime not in _ALLOWED_UPLOAD_MIMES and cleaned_mime != "application/octet-stream":
                raise ValidationRoutingError(
                    f"Unsupported file type '{cleaned_mime}'. Only PNG, JPEG, and WebP images are allowed.",
                    error_code="invalid_media_file",
                    status_code=400,
                )

        try:
            with Image.open(io.BytesIO(file_bytes)) as img:
                img.load()
                fmt = (img.format or "").upper()
                width, height = img.size
        except (UnidentifiedImageError, OSError, Exception) as exc:
            raise ValidationRoutingError(
                "Uploaded file is not a valid PNG, JPEG, or WebP image.",
                error_code="invalid_media_file",
                status_code=400,
            ) from exc

        if fmt not in _PIL_FORMAT_TO_EXT_MIME:
            raise ValidationRoutingError(
                f"Unsupported image format '{fmt}'. Only PNG, JPEG, and WebP images are allowed.",
                error_code="invalid_media_file",
                status_code=400,
            )
        canonical_ext, canonical_mime = _PIL_FORMAT_TO_EXT_MIME[fmt]

        self._settings.ensure_media_directories((business.business_id,))
        asset_id = str(uuid.uuid4())
        stored_name = f"{asset_id}{canonical_ext}"
        dest_dir = (
            self._settings.generated_media_dir
            if clean_content_id is not None
            else self._settings.brand_assets_dir
        )
        target_path = dest_dir / business.business_id / stored_name
        target_path.write_bytes(file_bytes)

        rel_path = self._safe_relative_to_data_dir(target_path)
        clean_title = (title or "").strip() or (Path(filename).stem if filename else "") or clean_kind
        return self._media_repo.create_asset(
            asset_id=asset_id,
            business_id=business.business_id,
            content_id=clean_content_id,
            asset_kind=clean_kind,
            title=clean_title[:200],
            prompt_used=None,
            aspect_ratio=None,
            file_name=stored_name,
            relative_path=rel_path,
            mime_type=canonical_mime,
            width=width,
            height=height,
        )

    def list_business_assets(
        self,
        business_id: str,
        *,
        asset_kind: Optional[str] = None,
    ) -> MediaAssetListResponse:
        """List media assets belonging strictly to the specified business."""
        if self._media_repo is None:
            raise RuntimeError("MediaRepository is not configured on OrchestratorAgent.")
        business = self._require_business(business_id)
        assets = self._media_repo.list_business_assets(
            business.business_id,
            asset_kind=asset_kind.strip() if asset_kind else None,
        )
        return MediaAssetListResponse(
            assets=assets,
            total=len(assets),
            business_id=business.business_id,
        )

    def resolve_media_file(self, asset_id: str) -> Tuple[MediaAssetResponse, Path]:
        """Resolve an asset's disk path safely inside DATA_DIR or raise 404."""
        if self._media_repo is None:
            raise RuntimeError("MediaRepository is not configured on OrchestratorAgent.")
        asset = self._media_repo.get_asset(asset_id.strip())
        if asset is None:
            raise ResourceNotFoundError(
                f"Media asset '{asset_id}' was not found.",
                error_code="media_not_found",
            )
        data_root = self._settings.data_dir.resolve()
        resolved_path = (data_root / asset.relative_path).resolve()
        if not resolved_path.is_relative_to(data_root) or not resolved_path.is_file():
            raise ResourceNotFoundError(
                f"Media file for asset '{asset_id}' was not found on disk.",
                error_code="media_file_not_found",
            )
        return asset, resolved_path

    def delete_media_asset(
        self,
        asset_id: str,
        *,
        business_id: str,
    ) -> DeleteConfirmationResponse:
        """Delete a media asset record and disk file only if it belongs to business_id."""
        if self._media_repo is None:
            raise RuntimeError("MediaRepository is not configured on OrchestratorAgent.")
        business = self._require_business(business_id)
        deleted = self._media_repo.delete_asset(
            asset_id.strip(),
            business_id=business.business_id,
        )
        if deleted is None:
            raise ResourceNotFoundError(
                f"Media asset '{asset_id}' was not found for business '{business.business_id}'.",
                error_code="media_not_found",
            )
        data_root = self._settings.data_dir.resolve()
        resolved_path = (data_root / deleted.relative_path).resolve()
        if resolved_path.is_relative_to(data_root):
            resolved_path.unlink(missing_ok=True)
        return DeleteConfirmationResponse(
            deleted=True,
            id=deleted.id,
            business_id=business.business_id,
        )

    def delete_package(
        self,
        content_id: str,
        business_id: str,
    ) -> ContentDeleteResponse:
        """Delete a ContentPackage and clean up linked schedules and media files safely."""
        if self._content_repo is None:
            raise RuntimeError("Content repository is not configured on OrchestratorAgent.")
        clean_id = content_id.strip()
        business = self._require_business(business_id)
        linked_assets = (
            self._media_repo.list_content_assets(clean_id, business_id=business.business_id)
            if self._media_repo is not None
            else []
        )
        self._content_repo.delete_package(clean_id, business.business_id)

        data_root = self._settings.data_dir.resolve()
        for asset in linked_assets:
            resolved = (data_root / asset.relative_path).resolve()
            if resolved.is_relative_to(data_root):
                resolved.unlink(missing_ok=True)
        return ContentDeleteResponse(status="deleted", content_id=clean_id)

    def create_schedule(
        self,
        request: ScheduleCreateRequest,
    ) -> ScheduledPostResponse:
        """Schedule an approved ContentPackage onto its channel calendar."""
        if self._content_repo is None or self._schedule_repo is None:
            raise RuntimeError("Content and schedule repositories must be configured.")

        business = self._catalog_repo.get_business(request.business_id)
        if business is None:
            raise ValidationRoutingError(
                f"Unknown business_id '{request.business_id}'.",
                error_code="unknown_business",
                status_code=400,
            )
        channel = self._catalog_repo.get_channel(request.channel_id)
        if channel is None:
            raise ValidationRoutingError(
                f"Unknown channel_id '{request.channel_id}'.",
                error_code="unknown_channel",
                status_code=400,
            )
        if channel.business_id != business.business_id:
            raise ValidationRoutingError(
                f"Channel '{channel.channel_id}' belongs to business '{channel.business_id}', not '{business.business_id}'.",
                error_code="business_channel_mismatch",
                status_code=400,
            )

        package = self._content_repo.get_content_package(request.content_id)
        if package is None:
            raise ResourceNotFoundError(
                f"Content package '{request.content_id}' was not found.",
                error_code="content_not_found",
            )
        if package.business_id != business.business_id:
            raise ValidationRoutingError(
                f"Content package '{package.id}' belongs to business '{package.business_id}', not '{business.business_id}'.",
                error_code="business_content_mismatch",
                status_code=400,
            )
        if package.channel_id != channel.channel_id:
            raise ValidationRoutingError(
                f"Content package '{package.id}' belongs to channel '{package.channel_id}', not '{channel.channel_id}'.",
                error_code="channel_content_mismatch",
                status_code=400,
            )
        if package.approval_status != "approved":
            raise ValidationRoutingError(
                "Content must pass Quality Control and receive human approval before scheduling.",
                error_code="approval_required_before_scheduling",
                status_code=400,
            )

        return self._schedule_repo.upsert_active_schedule(
            business_id=business.business_id,
            channel_id=channel.channel_id,
            content_id=package.id,
            scheduled_for=request.scheduled_for,
            timezone_label=request.timezone_label,
            schedule_note=request.schedule_note,
            created_by=request.created_by,
        )

    def list_schedules(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        status: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
    ) -> ScheduledPostListResponse:
        """List scheduled posts chronologically, optionally scoped by business_id or date range."""
        if self._schedule_repo is None:
            raise RuntimeError("ScheduleRepository is not configured on OrchestratorAgent.")
        clean_biz: Optional[str] = None
        if business_id is not None and business_id.strip():
            biz = self._catalog_repo.get_business(business_id.strip())
            if biz is None:
                raise ValidationRoutingError(
                    f"Unknown business_id '{business_id}'.",
                    error_code="unknown_business",
                    status_code=400,
                )
            clean_biz = biz.business_id
        rows = self._schedule_repo.list_schedules(
            business_id=clean_biz,
            channel_id=channel_id.strip() if channel_id else None,
            status=status.strip() if status else None,
            date_from=date_from,
            date_to=date_to,
        )
        return ScheduledPostListResponse(schedules=rows, total=len(rows))

    def update_schedule(
        self,
        schedule_id: str,
        payload: ScheduleUpdateRequest,
        *,
        query_business_id: Optional[str] = None,
    ) -> ScheduledPostResponse:
        """Reschedule, annotate, mark aired, or cancel a ScheduledPost owned by business_id."""
        if self._schedule_repo is None:
            raise RuntimeError("ScheduleRepository is not configured on OrchestratorAgent.")
        effective_biz = (payload.business_id or query_business_id or "").strip()
        if not effective_biz:
            raise ValidationRoutingError(
                "business_id is required to update a scheduled post.",
                error_code="missing_business_id",
                status_code=400,
            )
        updated = self._schedule_repo.update_schedule(
            schedule_id.strip(),
            business_id=effective_biz,
            scheduled_for=payload.scheduled_for,
            timezone_label=payload.timezone_label,
            schedule_note=payload.schedule_note,
            update_note="schedule_note" in payload.model_fields_set,
            status=payload.status,
        )
        if updated is None:
            raise ResourceNotFoundError(
                f"Scheduled post '{schedule_id}' was not found for business '{effective_biz}'.",
                error_code="schedule_not_found",
            )
        return updated

    def delete_schedule(
        self,
        schedule_id: str,
        *,
        business_id: str,
    ) -> DeleteConfirmationResponse:
        """Delete a ScheduledPost only if owned by business_id."""
        if self._schedule_repo is None:
            raise RuntimeError("ScheduleRepository is not configured on OrchestratorAgent.")
        clean_biz = business_id.strip()
        deleted = self._schedule_repo.delete_schedule(schedule_id.strip(), business_id=clean_biz)
        if not deleted:
            raise ResourceNotFoundError(
                f"Scheduled post '{schedule_id}' was not found for business '{clean_biz}'.",
                error_code="schedule_not_found",
            )
        return DeleteConfirmationResponse(
            deleted=True,
            id=schedule_id.strip(),
            business_id=clean_biz,
        )

    def record_performance_metric(
        self,
        request: PerformanceMetricUpsertRequest,
    ) -> PerformanceMetricResponse:
        """Record or update post performance metrics after validating strict business & channel ownership."""
        if self._content_repo is None or self._analytics_repo is None:
            raise RuntimeError("Content and analytics repositories must be configured.")

        business = self._catalog_repo.get_business(request.business_id)
        if business is None:
            raise ResourceNotFoundError(
                f"Business '{request.business_id}' was not found.",
                error_code="unknown_business",
            )
        channel = self._catalog_repo.get_channel(request.channel_id)
        if channel is None:
            raise ResourceNotFoundError(
                f"Channel '{request.channel_id}' was not found.",
                error_code="unknown_channel",
            )
        if channel.business_id != business.business_id:
            raise ValidationRoutingError(
                f"Channel '{channel.channel_id}' belongs to business '{channel.business_id}', not '{business.business_id}'.",
                error_code="business_channel_mismatch",
                status_code=400,
            )

        package = self._content_repo.get_content_package(request.content_id)
        if package is None:
            raise ResourceNotFoundError(
                f"Content package '{request.content_id}' was not found.",
                error_code="content_not_found",
            )
        if package.business_id != business.business_id:
            raise ValidationRoutingError(
                f"Content package '{package.id}' belongs to business '{package.business_id}', not '{business.business_id}'.",
                error_code="business_content_mismatch",
                status_code=400,
            )
        if package.channel_id != channel.channel_id:
            raise ValidationRoutingError(
                f"Content package '{package.id}' belongs to channel '{package.channel_id}', not '{channel.channel_id}'.",
                error_code="channel_content_mismatch",
                status_code=400,
            )

        return self._analytics_repo.upsert_metric(
            content_id=package.id,
            business_id=business.business_id,
            channel_id=channel.channel_id,
            platform=channel.platform,
            views=request.views,
            reach=request.reach,
            likes=request.likes,
            comments=request.comments,
            saves=request.saves,
            shares=request.shares,
            watch_time_minutes=request.watch_time_minutes,
            avg_view_duration_seconds=request.avg_view_duration_seconds,
            performance_note=request.performance_note,
        )

    def list_performance_metrics(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
    ) -> PerformanceMetricListResponse:
        """List recorded post metrics optionally filtered by business_id and channel_id."""
        if self._analytics_repo is None:
            raise RuntimeError("AnalyticsRepository is not configured on OrchestratorAgent.")
        clean_biz: Optional[str] = None
        if business_id is not None and business_id.strip():
            biz = self._catalog_repo.get_business(business_id.strip())
            if biz is None:
                raise ValidationRoutingError(
                    f"Unknown business_id '{business_id}'.",
                    error_code="unknown_business",
                    status_code=400,
                )
            clean_biz = biz.business_id
        rows = self._analytics_repo.list_metrics(
            business_id=clean_biz,
            channel_id=channel_id.strip() if channel_id else None,
        )
        return PerformanceMetricListResponse(metrics=rows, total=len(rows))

    def get_analytics_overview(
        self,
        *,
        business_id: Optional[str] = None,
    ) -> AnalyticsOverviewResponse:
        """Aggregate channel performance, winning topics, and strategy feedback summary."""
        if self._analytics_repo is None:
            raise RuntimeError("AnalyticsRepository is not configured on OrchestratorAgent.")
        clean_biz: Optional[str] = None
        if business_id is not None and business_id.strip():
            biz = self._catalog_repo.get_business(business_id.strip())
            if biz is None:
                raise ValidationRoutingError(
                    f"Unknown business_id '{business_id}'.",
                    error_code="unknown_business",
                    status_code=400,
                )
            clean_biz = biz.business_id
        channels = self._catalog_repo.list_channels(business_id=clean_biz)
        return self._analytics_repo.build_overview(
            business_id=clean_biz,
            configured_channels=channels,
        )

    def delete_performance_metric(
        self,
        metric_id: str,
        *,
        business_id: str,
    ) -> DeleteConfirmationResponse:
        """Delete a recorded metric entry only if owned by business_id."""
        if self._analytics_repo is None:
            raise RuntimeError("AnalyticsRepository is not configured on OrchestratorAgent.")
        clean_biz = business_id.strip()
        deleted = self._analytics_repo.delete_metric(metric_id.strip(), business_id=clean_biz)
        if not deleted:
            raise ResourceNotFoundError(
                f"Metric '{metric_id}' was not found for business '{clean_biz}'.",
                error_code="metric_not_found",
            )
        return DeleteConfirmationResponse(
            deleted=True,
            id=metric_id.strip(),
            business_id=clean_biz,
        )
