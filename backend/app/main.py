"""FastAPI application entrypoint for Phase 1 Multi-Agent AI Marketing Studio."""

from contextlib import asynccontextmanager
from datetime import datetime
import logging
import os
from typing import Literal, Optional

from fastapi import Body, Depends, FastAPI, File, Form, Query, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.agents import (
    InstagramContentAgent,
    OrchestratorAgent,
    QualityControlAgent,
    ResearchAgent,
    SectionRegenerator,
    StrategyAgent,
    TopicValidator,
    YouTubeContentAgent,
)
from app.config import Settings, get_settings
from app.database import get_db, init_db
from app.logging_config import configure_logging
from app.repositories import (
    AnalyticsRepository,
    CampaignRepository,
    CatalogRepository,
    ContentRepository,
    MediaRepository,
    ScheduleRepository,
)
from app.schemas import (
    AnalyticsOverviewResponse,
    ApprovalApproveRequest,
    ApprovalRejectRequest,
    ApprovalSubmitRequest,
    BrandKnowledgeCreateRequest,
    BrandKnowledgeListResponse,
    BrandKnowledgeResponse,
    BusinessListResponse,
    CampaignDetailResponse,
    CampaignIdeasRequest,
    CampaignIdeasResponse,
    CampaignListResponse,
    ChannelListResponse,
    ChannelProfileSchema,
    ChannelUpdateRequest,
    ContentDeleteResponse,
    ContentGenerateRequest,
    ContentListResponse,
    ContentPackageResponse,
    ContentRegenerateSectionRequest,
    ContentTemplateCreateRequest,
    ContentTemplateListResponse,
    ContentTemplateResponse,
    ContentUpdateRequest,
    DeleteConfirmationResponse,
    GeneratedImagePromptResponse,
    GenerateImagePromptRequest,
    GenerateVisualRequest,
    MediaAssetListResponse,
    MediaAssetResponse,
    PerformanceMetricListResponse,
    PerformanceMetricResponse,
    PerformanceMetricUpsertRequest,
    ResearchRequest,
    ResearchResponse,
    ScheduleCreateRequest,
    ScheduleStatusLiteral,
    ScheduleUpdateRequest,
    ScheduledPostListResponse,
    ScheduledPostResponse,
    StrategyRequest,
    StrategyResponse,
    TopicValidationRequest,
    TopicValidationResponse,
)
from app.services import (
    ExternalServiceError,
    GeminiService,
    MarketingStudioError,
    ResourceNotFoundError,
    TavilyService,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Configure structured logging and initialize SQLite schema on startup."""
    settings = get_settings()
    secrets = [
        secret
        for secret in (settings.get_gemini_api_key(), settings.get_tavily_api_key())
        if secret
    ]
    configure_logging(log_level=settings.log_level, secrets=secrets)
    settings.ensure_media_directories()
    init_db()
    logger.info("Application startup complete")
    yield


def get_gemini_service(settings: Settings = Depends(get_settings)) -> GeminiService:
    return GeminiService(settings=settings)


def get_tavily_service(settings: Settings = Depends(get_settings)) -> TavilyService:
    return TavilyService(settings=settings)


def get_orchestrator(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    gemini_service: GeminiService = Depends(get_gemini_service),
    tavily_service: TavilyService = Depends(get_tavily_service),
) -> OrchestratorAgent:
    return OrchestratorAgent(
        catalog_repo=CatalogRepository(db),
        campaign_repo=CampaignRepository(db),
        research_agent=ResearchAgent(
            tavily_service=tavily_service,
            gemini_service=gemini_service,
        ),
        strategy_agent=StrategyAgent(gemini_service=gemini_service),
        content_repo=ContentRepository(db),
        instagram_agent=InstagramContentAgent(gemini_service=gemini_service),
        youtube_agent=YouTubeContentAgent(gemini_service=gemini_service),
        quality_control_agent=QualityControlAgent(gemini_service=gemini_service),
        topic_validator=TopicValidator(gemini_service=gemini_service),
        section_regenerator=SectionRegenerator(gemini_service=gemini_service),
        media_repo=MediaRepository(db),
        schedule_repo=ScheduleRepository(db),
        analytics_repo=AnalyticsRepository(db),
        gemini_service=gemini_service,
        settings=settings,
    )


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Phase 1 backend for Multi-Agent AI Marketing Studio supporting two businesses, "
            "four social media channels, and English/Hindi research & strategy."
        ),
        lifespan=lifespan,
    )

    env_origins = [
        origin.strip()
        for origin in os.getenv("CORS_ORIGINS", "").split(",")
        if origin.strip()
    ]
    allow_origins = list(
        dict.fromkeys(
            [
                "http://localhost:5173",
                "http://127.0.0.1:5173",
                *env_origins,
            ]
        )
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_origin_regex=r"^https://.*\.vercel\.app$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(ExternalServiceError)
    async def handle_external_service_error(
        _request: Request,
        exc: ExternalServiceError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error_code": exc.error_code,
                "service": exc.service,
                "message": exc.message,
                "retryable": exc.retryable,
                "detail": exc.detail,
            },
        )

    @application.exception_handler(MarketingStudioError)
    async def handle_domain_error(
        _request: Request,
        exc: MarketingStudioError,
    ) -> JSONResponse:
        body: dict = {
            "error_code": exc.error_code,
            "message": exc.message,
        }
        if exc.details is not None:
            body["details"] = exc.details
        return JSONResponse(
            status_code=exc.status_code,
            content=body,
        )

    @application.exception_handler(RequestValidationError)
    async def handle_validation_error(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error_code": "validation_error",
                "message": "Request payload validation failed.",
                "errors": jsonable_encoder(exc.errors()),
            },
        )

    @application.middleware("http")
    async def strip_api_prefix_middleware(request: Request, call_next):
        path = request.scope.get("path", "")
        if path == "/api":
            request.scope["path"] = "/"
        elif path.startswith("/api/"):
            request.scope["path"] = path[4:]
        return await call_next(request)

    @application.get("/health", tags=["System"])
    def health_check(
        db: Session = Depends(get_db),
        app_settings: Settings = Depends(get_settings),
    ) -> dict:
        """Verify backend health, database connectivity, and integration readiness."""
        db_status = "connected"
        db_error: Optional[str] = None
        try:
            db.execute(text("SELECT 1"))
        except Exception as exc:
            db_status = "error"
            db_error = str(exc)
        payload = {
            "status": "ok" if db_status == "connected" else "degraded",
            "app_name": app_settings.app_name,
            "version": app_settings.app_version,
            "database": db_status,
            "gemini_configured": app_settings.is_gemini_configured,
            "gemini_model": app_settings.gemini_model,
            "tavily_configured": app_settings.is_tavily_configured,
        }
        if db_error:
            payload["database_error"] = db_error
        return payload

    @application.get("/businesses", response_model=BusinessListResponse, tags=["Profiles"])
    def list_businesses(db: Session = Depends(get_db)) -> BusinessListResponse:
        """Return both configured business profiles."""
        businesses = CatalogRepository(db).list_businesses()
        return BusinessListResponse(businesses=businesses, total=len(businesses))

    @application.get("/channels", response_model=ChannelListResponse, tags=["Profiles"])
    def list_channels(
        business_id: Optional[str] = Query(default=None),
        db: Session = Depends(get_db),
    ) -> ChannelListResponse:
        """Return all configured channel profiles, optionally filtered by business_id."""
        channels = CatalogRepository(db).list_channels(business_id=business_id)
        return ChannelListResponse(channels=channels, total=len(channels))

    @application.get(
        "/channels/{channel_id}",
        response_model=ChannelProfileSchema,
        tags=["Profiles"],
    )
    def get_channel(
        channel_id: str,
        db: Session = Depends(get_db),
    ) -> ChannelProfileSchema:
        """Return one channel profile by channel_id."""
        channel = CatalogRepository(db).get_channel(channel_id)
        if channel is None:
            raise ResourceNotFoundError(
                f"Channel '{channel_id}' was not found.",
                error_code="channel_not_found",
            )
        return channel

    @application.patch(
        "/channels/{channel_id}",
        response_model=ChannelProfileSchema,
        tags=["Profiles"],
    )
    def update_channel_guidelines(
        channel_id: str,
        payload: ChannelUpdateRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ChannelProfileSchema:
        """Update persistent brand tone, target audience, posting cadence, visual, or hashtag guidelines."""
        return orchestrator.update_channel_guidelines(channel_id, payload)

    @application.get(
        "/businesses/{business_id}/knowledge",
        response_model=BrandKnowledgeListResponse,
        tags=["Brand Knowledge"],
    )
    def list_business_knowledge(
        business_id: str,
        active_only: bool = Query(default=True),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> BrandKnowledgeListResponse:
        """List verified business knowledge items strictly isolated by business_id."""
        return orchestrator.list_business_knowledge(business_id, active_only=active_only)

    @application.post(
        "/businesses/{business_id}/knowledge",
        response_model=BrandKnowledgeResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Brand Knowledge"],
    )
    def create_business_knowledge(
        business_id: str,
        payload: BrandKnowledgeCreateRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> BrandKnowledgeResponse:
        """Add an approved company knowledge item for one business."""
        return orchestrator.create_business_knowledge(business_id, payload)

    @application.delete(
        "/businesses/{business_id}/knowledge/{item_id}",
        response_model=DeleteConfirmationResponse,
        tags=["Brand Knowledge"],
    )
    def delete_business_knowledge(
        business_id: str,
        item_id: str,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> DeleteConfirmationResponse:
        """Delete a verified knowledge item belonging to the specified business."""
        return orchestrator.delete_business_knowledge(business_id, item_id)

    @application.get(
        "/templates",
        response_model=ContentTemplateListResponse,
        tags=["Templates"],
    )
    def list_templates(
        business_id: Optional[str] = Query(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentTemplateListResponse:
        """List reusable content templates, optionally filtered by business_id."""
        return orchestrator.list_templates(business_id=business_id)

    @application.post(
        "/templates",
        response_model=ContentTemplateResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Templates"],
    )
    def create_template(
        payload: ContentTemplateCreateRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentTemplateResponse:
        """Create a reusable content template validated against business and channel ownership."""
        return orchestrator.create_template(payload)

    @application.delete(
        "/templates/{template_id}",
        response_model=DeleteConfirmationResponse,
        tags=["Templates"],
    )
    def delete_template(
        template_id: str,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> DeleteConfirmationResponse:
        """Delete a reusable content template by ID."""
        return orchestrator.delete_template(template_id)

    @application.post(
        "/topics/validate",
        response_model=TopicValidationResponse,
        tags=["Validation"],
    )
    def validate_topic(
        payload: TopicValidationRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> TopicValidationResponse:
        """Validate whether a proposed topic fits the selected business without modifying it."""
        return orchestrator.validate_topic(payload)

    @application.post(
        "/campaigns/ideas",
        response_model=CampaignIdeasResponse,
        tags=["Campaigns"],
    )
    def create_campaign_ideas(
        payload: CampaignIdeasRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> CampaignIdeasResponse:
        """Generate AI-suggested campaign ideas for a validated business and channel."""
        return orchestrator.generate_campaign_ideas(payload)

    @application.post(
        "/research",
        response_model=ResearchResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Research"],
    )
    def run_research(
        payload: ResearchRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ResearchResponse:
        """Research a manual topic with Tavily + Gemini and persist campaign & research."""
        return orchestrator.run_research(payload)

    @application.post(
        "/strategy",
        response_model=StrategyResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Strategy"],
    )
    def generate_strategy(
        payload: StrategyRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> StrategyResponse:
        """Generate a Phase 1 campaign strategy from saved research."""
        return orchestrator.run_strategy(payload)

    @application.get("/campaigns", response_model=CampaignListResponse, tags=["Campaigns"])
    def list_campaigns(
        business_id: Optional[str] = Query(default=None),
        channel_id: Optional[str] = Query(default=None),
        db: Session = Depends(get_db),
    ) -> CampaignListResponse:
        """List saved campaigns with optional business_id and channel_id filters."""
        campaigns = CampaignRepository(db).list_campaigns(
            business_id=business_id,
            channel_id=channel_id,
        )
        return CampaignListResponse(campaigns=campaigns, total=len(campaigns))

    @application.get(
        "/campaigns/{campaign_id}",
        response_model=CampaignDetailResponse,
        tags=["Campaigns"],
    )
    def get_campaign_detail(
        campaign_id: str,
        db: Session = Depends(get_db),
    ) -> CampaignDetailResponse:
        """Retrieve a saved campaign along with its research results and strategies."""
        detail = CampaignRepository(db).get_campaign_detail(campaign_id)
        if detail is None:
            raise ResourceNotFoundError(
                f"Campaign '{campaign_id}' was not found.",
                error_code="campaign_not_found",
            )
        return detail

    @application.delete(
        "/campaigns/{campaign_id}",
        tags=["Campaigns"],
    )
    def delete_campaign(
        campaign_id: str,
        business_id: str = Query(..., min_length=1),
        db: Session = Depends(get_db),
    ) -> dict:
        """Safely delete a saved campaign and its research/strategy rows for its owning business."""
        deleted = CampaignRepository(db).delete_campaign(campaign_id, business_id=business_id)
        if not deleted:
            raise ResourceNotFoundError(
                f"Campaign '{campaign_id}' was not found for business '{business_id}'.",
                error_code="campaign_not_found",
            )
        return {"status": "deleted", "campaign_id": campaign_id}

    @application.post(
        "/content/generate",
        response_model=ContentPackageResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Content"],
    )
    def generate_content(
        payload: ContentGenerateRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Generate and persist a format-specific content package."""
        return orchestrator.generate_content(payload)

    @application.get("/content", response_model=ContentListResponse, tags=["Content"])
    def list_content(
        business_id: Optional[str] = Query(default=None),
        channel_id: Optional[str] = Query(default=None),
        platform: Optional[Literal["instagram", "youtube"]] = Query(default=None),
        content_format: Optional[str] = Query(default=None),
        language: Optional[str] = Query(default=None),
        qc_status: Optional[Literal["NOT_RUN", "PASS", "WARNING", "FAIL"]] = Query(default=None),
        approval_status: Optional[
            Literal["draft", "pending_review", "approved", "rejected", "needs_revision"]
        ] = Query(default=None),
        campaign_id: Optional[str] = Query(default=None),
        created_after: Optional[datetime] = Query(default=None),
        created_before: Optional[datetime] = Query(default=None),
        page: int = Query(default=1, ge=1),
        page_size: int = Query(default=20, ge=1, le=100),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentListResponse:
        """List saved content packages with pagination, filtering, and newest-first ordering."""
        return orchestrator.list_content(
            business_id=business_id,
            channel_id=channel_id,
            platform=platform,
            content_format=content_format,
            language=language,
            qc_status=qc_status,
            approval_status=approval_status,
            campaign_id=campaign_id,
            created_after=created_after,
            created_before=created_before,
            page=page,
            page_size=page_size,
        )

    @application.get(
        "/content/{content_id}",
        response_model=ContentPackageResponse,
        tags=["Content"],
    )
    def get_content(
        content_id: str,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Retrieve a single content package with current QC report and version metadata."""
        return orchestrator.get_content(content_id)

    @application.patch(
        "/content/{content_id}",
        response_model=ContentPackageResponse,
        tags=["Content"],
    )
    def update_content(
        content_id: str,
        payload: ContentUpdateRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Edit draft or revision-state content, incrementing version and resetting QC/approval."""
        return orchestrator.update_content(content_id, payload)

    @application.delete(
        "/content/{content_id}",
        response_model=ContentDeleteResponse,
        tags=["Content"],
    )
    def delete_content(
        content_id: str,
        business_id: str = Query(..., min_length=1),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentDeleteResponse:
        """Safely delete a content package and its linked media/schedule records for its owning business."""
        return orchestrator.delete_package(content_id, business_id)

    @application.post(
        "/content/{content_id}/regenerate-section",
        response_model=ContentPackageResponse,
        tags=["Content"],
    )
    def regenerate_content_section(
        content_id: str,
        payload: ContentRegenerateSectionRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Safely regenerate a single section while preserving other fields and bumping version."""
        return orchestrator.regenerate_content_section(content_id, payload)

    @application.post(
        "/content/{content_id}/quality-check",
        response_model=ContentPackageResponse,
        tags=["Quality Control"],
    )
    def run_quality_check(
        content_id: str,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Run independent deterministic and Gemini quality checks on a saved content package."""
        return orchestrator.run_quality_check(content_id)

    @application.post(
        "/content/{content_id}/submit",
        response_model=ContentPackageResponse,
        tags=["Approval"],
    )
    def submit_content(
        content_id: str,
        payload: Optional[ApprovalSubmitRequest] = Body(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Submit a QC-passing or QC-warning package for human approval."""
        return orchestrator.submit_content_for_review(content_id, payload)

    @application.post(
        "/content/{content_id}/approve",
        response_model=ContentPackageResponse,
        tags=["Approval"],
    )
    def approve_content(
        content_id: str,
        payload: ApprovalApproveRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Approve a pending_review content package (human decision required)."""
        return orchestrator.approve_content(content_id, payload)

    @application.post(
        "/content/{content_id}/push-to-air",
        response_model=ContentPackageResponse,
        tags=["Content"],
    )
    def push_to_air(
        content_id: str,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Directly mark a content package as ready to air (bypassing QC/Approval gates)."""
        return orchestrator.push_to_air(content_id)

    @application.post(
        "/content/{content_id}/reject",
        response_model=ContentPackageResponse,
        tags=["Approval"],
    )
    def reject_content(
        content_id: str,
        payload: ApprovalRejectRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ContentPackageResponse:
        """Reject a pending_review content package into needs_revision with a required reason."""
        return orchestrator.reject_content(content_id, payload)

    @application.post(
        "/content/{content_id}/generate-visual",
        response_model=MediaAssetResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Media & Visuals"],
    )
    def generate_content_visual(
        content_id: str,
        payload: Optional[GenerateVisualRequest] = Body(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> MediaAssetResponse:
        """Generate and store a visual or thumbnail image for a content package."""
        return orchestrator.generate_content_visual(
            content_id,
            payload or GenerateVisualRequest(),
        )

    @application.post(
        "/content/{content_id}/generate-image-prompt",
        response_model=GeneratedImagePromptResponse,
        tags=["Media & Visuals"],
    )
    def generate_content_image_prompt(
        content_id: str,
        payload: Optional[GenerateImagePromptRequest] = Body(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> GeneratedImagePromptResponse:
        """Generate a free-tier-friendly, copy-ready Canva/Gemini image prompt and persist it on the package."""
        return orchestrator.generate_content_image_prompt(
            content_id,
            payload or GenerateImagePromptRequest(),
        )

    @application.get(
        "/content/{content_id}/assets",
        response_model=MediaAssetListResponse,
        tags=["Media & Visuals"],
    )
    def list_content_assets(
        content_id: str,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> MediaAssetListResponse:
        """List all visual assets linked to a content package."""
        return orchestrator.list_content_assets(content_id)

    @application.post(
        "/businesses/{business_id}/assets",
        response_model=MediaAssetResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Media & Visuals"],
    )
    async def upload_business_asset(
        business_id: str,
        file: UploadFile = File(...),
        asset_kind: str = Form("brand_logo"),
        title: Optional[str] = Form(default=None),
        content_id: Optional[str] = Form(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> MediaAssetResponse:
        """Upload a brand asset or attach an image directly to a business's content package."""
        file_bytes = await file.read()
        return orchestrator.upload_business_asset(
            business_id=business_id,
            asset_kind=asset_kind,
            title=title,
            filename=file.filename,
            content_type=file.content_type,
            file_bytes=file_bytes,
            content_id=content_id,
        )

    @application.get(
        "/businesses/{business_id}/assets",
        response_model=MediaAssetListResponse,
        tags=["Media & Visuals"],
    )
    def list_business_assets(
        business_id: str,
        asset_kind: Optional[str] = Query(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> MediaAssetListResponse:
        """List brand media assets strictly isolated to the specified business."""
        return orchestrator.list_business_assets(business_id, asset_kind=asset_kind)

    @application.get(
        "/media/{asset_id}/file",
        tags=["Media & Visuals"],
    )
    def serve_media_file(
        asset_id: str,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> FileResponse:
        """Serve a persisted visual asset safely from inside the data directory."""
        asset, resolved_path = orchestrator.resolve_media_file(asset_id)
        return FileResponse(
            path=str(resolved_path),
            media_type=asset.mime_type,
            filename=asset.file_name,
        )

    @application.delete(
        "/media/{asset_id}",
        response_model=DeleteConfirmationResponse,
        tags=["Media & Visuals"],
    )
    def delete_media_asset(
        asset_id: str,
        business_id: str = Query(..., min_length=1),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> DeleteConfirmationResponse:
        """Delete a media asset record and disk file with strict business_id verification."""
        return orchestrator.delete_media_asset(asset_id, business_id=business_id)

    @application.post(
        "/schedules",
        response_model=ScheduledPostResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Scheduling & Calendar"],
    )
    def create_schedule(
        payload: ScheduleCreateRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ScheduledPostResponse:
        """Schedule an approved content package onto its channel calendar."""
        return orchestrator.create_schedule(payload)

    @application.get(
        "/schedules",
        response_model=ScheduledPostListResponse,
        tags=["Scheduling & Calendar"],
    )
    def list_schedules(
        business_id: Optional[str] = Query(default=None),
        channel_id: Optional[str] = Query(default=None),
        schedule_status: Optional[ScheduleStatusLiteral] = Query(default=None, alias="status"),
        date_from: Optional[datetime] = Query(default=None),
        date_to: Optional[datetime] = Query(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ScheduledPostListResponse:
        """List scheduled calendar posts chronologically, strictly isolated when business_id is set."""
        return orchestrator.list_schedules(
            business_id=business_id,
            channel_id=channel_id,
            status=schedule_status,
            date_from=date_from,
            date_to=date_to,
        )

    @application.patch(
        "/schedules/{schedule_id}",
        response_model=ScheduledPostResponse,
        tags=["Scheduling & Calendar"],
    )
    def update_schedule(
        schedule_id: str,
        payload: ScheduleUpdateRequest,
        business_id: Optional[str] = Query(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> ScheduledPostResponse:
        """Update scheduled_for, schedule_note, or status while enforcing business_id ownership."""
        return orchestrator.update_schedule(
            schedule_id,
            payload,
            query_business_id=business_id,
        )

    @application.delete(
        "/schedules/{schedule_id}",
        response_model=DeleteConfirmationResponse,
        tags=["Scheduling & Calendar"],
    )
    def delete_schedule(
        schedule_id: str,
        business_id: str = Query(..., min_length=1),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> DeleteConfirmationResponse:
        """Remove a schedule entry only if owned by business_id."""
        return orchestrator.delete_schedule(schedule_id, business_id=business_id)

    @application.post(
        "/analytics/metrics",
        response_model=PerformanceMetricResponse,
        status_code=status.HTTP_201_CREATED,
        tags=["Analytics & Feedback"],
    )
    def record_performance_metric(
        payload: PerformanceMetricUpsertRequest,
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> PerformanceMetricResponse:
        """Record or update audience performance metrics for a content package."""
        return orchestrator.record_performance_metric(payload)

    @application.get(
        "/analytics/metrics",
        response_model=PerformanceMetricListResponse,
        tags=["Analytics & Feedback"],
    )
    def list_performance_metrics(
        business_id: Optional[str] = Query(default=None),
        channel_id: Optional[str] = Query(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> PerformanceMetricListResponse:
        """List recorded post performance metrics strictly isolated by business_id when specified."""
        return orchestrator.list_performance_metrics(
            business_id=business_id,
            channel_id=channel_id,
        )

    @application.get(
        "/analytics/overview",
        response_model=AnalyticsOverviewResponse,
        tags=["Analytics & Feedback"],
    )
    def get_analytics_overview(
        business_id: Optional[str] = Query(default=None),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> AnalyticsOverviewResponse:
        """Aggregate channel performance, top topics, winning formats, and strategy summary."""
        return orchestrator.get_analytics_overview(business_id=business_id)

    @application.delete(
        "/analytics/metrics/{metric_id}",
        response_model=DeleteConfirmationResponse,
        tags=["Analytics & Feedback"],
    )
    def delete_performance_metric(
        metric_id: str,
        business_id: str = Query(..., min_length=1),
        orchestrator: OrchestratorAgent = Depends(get_orchestrator),
    ) -> DeleteConfirmationResponse:
        """Delete a performance metric entry only if owned by business_id."""
        return orchestrator.delete_performance_metric(metric_id, business_id=business_id)

    return application


app = create_app()
