"""Repository for Phase 2 content package persistence, QC state, and approval workflow."""

from datetime import datetime, timezone
import math
from typing import Any, Dict, List, Optional, Tuple

from pydantic import ValidationError
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.models.entities import ContentPackage, MediaAsset, PostPerformanceMetric, ScheduledPost
from app.schemas.content import (
    ContentListResponse,
    ContentPackageResponse,
    ContentUpdateRequest,
    QualityControlReport,
    validate_format_payload,
)
from app.schemas.research import SourceReference
from app.services.exceptions import (
    InvalidStateTransitionError,
    ResourceNotFoundError,
    ValidationRoutingError,
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ContentRepository:
    """Data-access and lifecycle state repository for ContentPackage records."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create_content_package(
        self,
        *,
        business_id: str,
        channel_id: str,
        platform: str,
        content_format: str,
        language: str,
        topic: str,
        objective: Optional[str],
        hook: str,
        main_body: str,
        format_payload: Dict[str, Any],
        caption_or_description: str,
        cta: str,
        hashtags_or_keywords: List[str],
        visual_prompts: List[str],
        thumbnail_concept: Optional[str] = None,
        campaign_id: Optional[str] = None,
        research_id: Optional[str] = None,
        research_ids: Optional[List[str]] = None,
        strategy_id: Optional[str] = None,
        source_references: Optional[List[SourceReference]] = None,
        claims_requiring_verification: Optional[List[str]] = None,
    ) -> ContentPackageResponse:
        validated_payload = validate_format_payload(
            platform=platform,
            content_format=content_format,
            raw_payload=format_payload,
        )
        normalized_research_ids = list(dict.fromkeys(research_ids or ([] if research_id is None else [research_id])))
        if research_id and research_id not in normalized_research_ids:
            normalized_research_ids.insert(0, research_id)

        entity = ContentPackage(
            business_id=business_id,
            channel_id=channel_id,
            campaign_id=campaign_id,
            research_id=research_id,
            research_ids=normalized_research_ids,
            strategy_id=strategy_id,
            topic=topic,
            objective=objective,
            language=language,
            platform=platform,
            content_format=content_format,
            hook=hook,
            main_body=main_body,
            format_payload=validated_payload.model_dump(),
            caption_or_description=caption_or_description,
            cta=cta,
            hashtags_or_keywords=hashtags_or_keywords,
            visual_prompts=visual_prompts,
            thumbnail_concept=thumbnail_concept,
            source_references=[src.model_dump() for src in (source_references or [])],
            claims_requiring_verification=claims_requiring_verification or [],
            qc_status="NOT_RUN",
            qc_results=None,
            approval_status="draft",
            version=1,
        )
        self._db.add(entity)
        self._db.commit()
        self._db.refresh(entity)
        return self.to_response(entity)

    def get_content_entity(self, content_id: str) -> Optional[ContentPackage]:
        return self._db.get(ContentPackage, content_id)

    def get_content_package(self, content_id: str) -> Optional[ContentPackageResponse]:
        entity = self.get_content_entity(content_id)
        if entity is None:
            return None
        return self.to_response(entity)

    def _require_entity(self, content_id: str) -> ContentPackage:
        entity = self.get_content_entity(content_id)
        if entity is None:
            raise ResourceNotFoundError(
                f"Content package '{content_id}' was not found.",
                error_code="content_not_found",
            )
        return entity

    @staticmethod
    def _build_filter_conditions(
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        platform: Optional[str] = None,
        campaign_id: Optional[str] = None,
        content_format: Optional[str] = None,
        language: Optional[str] = None,
        approval_status: Optional[str] = None,
        qc_status: Optional[str] = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
    ) -> List[Any]:
        conditions: List[Any] = []
        if business_id is not None:
            conditions.append(ContentPackage.business_id == business_id)
        if channel_id is not None:
            conditions.append(ContentPackage.channel_id == channel_id)
        if platform is not None:
            conditions.append(ContentPackage.platform == platform)
        if campaign_id is not None:
            conditions.append(ContentPackage.campaign_id == campaign_id)
        if content_format is not None:
            conditions.append(ContentPackage.content_format == content_format)
        if language is not None:
            conditions.append(func.lower(ContentPackage.language) == language.strip().lower())
        if approval_status is not None:
            conditions.append(ContentPackage.approval_status == approval_status)
        if qc_status is not None:
            conditions.append(ContentPackage.qc_status == qc_status)
        if created_after is not None:
            conditions.append(ContentPackage.created_at >= created_after)
        if created_before is not None:
            conditions.append(ContentPackage.created_at <= created_before)
        return conditions

    def list_content_packages(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        platform: Optional[str] = None,
        campaign_id: Optional[str] = None,
        content_format: Optional[str] = None,
        language: Optional[str] = None,
        approval_status: Optional[str] = None,
        qc_status: Optional[str] = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
    ) -> List[ContentPackageResponse]:
        conditions = self._build_filter_conditions(
            business_id=business_id,
            channel_id=channel_id,
            platform=platform,
            campaign_id=campaign_id,
            content_format=content_format,
            language=language,
            approval_status=approval_status,
            qc_status=qc_status,
            created_after=created_after,
            created_before=created_before,
        )
        stmt = (
            select(ContentPackage)
            .where(*conditions)
            .order_by(ContentPackage.created_at.desc(), ContentPackage.id.desc())
        )
        rows = self._db.scalars(stmt).all()
        return [self.to_response(row) for row in rows]

    def list_content_packages_paginated(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
        platform: Optional[str] = None,
        campaign_id: Optional[str] = None,
        content_format: Optional[str] = None,
        language: Optional[str] = None,
        approval_status: Optional[str] = None,
        qc_status: Optional[str] = None,
        created_after: Optional[datetime] = None,
        created_before: Optional[datetime] = None,
        page: int = 1,
        page_size: int = 20,
    ) -> ContentListResponse:
        """Query a single page of content packages using SQL LIMIT/OFFSET and COUNT."""
        conditions = self._build_filter_conditions(
            business_id=business_id,
            channel_id=channel_id,
            platform=platform,
            campaign_id=campaign_id,
            content_format=content_format,
            language=language,
            approval_status=approval_status,
            qc_status=qc_status,
            created_after=created_after,
            created_before=created_before,
        )
        count_stmt = select(func.count(ContentPackage.id)).where(*conditions)
        total = int(self._db.scalar(count_stmt) or 0)
        total_pages = math.ceil(total / page_size) if total > 0 else 0
        offset = (page - 1) * page_size

        stmt = (
            select(ContentPackage)
            .where(*conditions)
            .order_by(ContentPackage.created_at.desc(), ContentPackage.id.desc())
            .limit(page_size)
            .offset(offset)
        )
        rows = self._db.scalars(stmt).all()
        return ContentListResponse(
            packages=[self.to_response(row) for row in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def update_content_package(
        self,
        content_id: str,
        updates: ContentUpdateRequest,
    ) -> ContentPackageResponse:
        """Edit fields on draft/revision-state packages, bumping version and resetting QC/approval."""
        entity = self._require_entity(content_id)
        if entity.approval_status not in ("draft", "needs_revision", "rejected"):
            raise InvalidStateTransitionError(
                f"Cannot edit content package in approval_status='{entity.approval_status}'. "
                "Approved or pending_review content cannot be silently modified.",
                error_code="content_edit_locked",
            )

        payload_data = updates.model_dump(exclude_unset=True)

        if "format_payload" in payload_data and payload_data["format_payload"] is not None:
            try:
                validated_payload = validate_format_payload(
                    platform=entity.platform,
                    content_format=entity.content_format,
                    raw_payload=payload_data["format_payload"],
                )
            except (ValidationError, ValueError) as exc:
                raise ValidationRoutingError(
                    f"Edited format_payload failed validation for {entity.platform}/{entity.content_format}: {exc}",
                    error_code="invalid_format_payload",
                    status_code=422,
                ) from exc
            entity.format_payload = validated_payload.model_dump()

        for field_name in (
            "topic",
            "objective",
            "hook",
            "main_body",
            "caption_or_description",
            "cta",
            "hashtags_or_keywords",
            "visual_prompts",
            "thumbnail_concept",
            "claims_requiring_verification",
        ):
            if field_name in payload_data:
                setattr(entity, field_name, payload_data[field_name])

        entity.version += 1
        entity.approval_status = "draft"
        entity.qc_status = "NOT_RUN"
        entity.qc_results = None
        entity.reviewed_by = None
        entity.reviewed_at = None
        entity.reviewer_notes = None
        entity.updated_at = _utc_now()

        self._db.commit()
        self._db.refresh(entity)
        return self.to_response(entity)

    def save_quality_control_result(
        self,
        content_id: str,
        report: QualityControlReport,
    ) -> ContentPackageResponse:
        entity = self._require_entity(content_id)
        if report.reviewed_version is not None and report.reviewed_version != entity.version:
            raise InvalidStateTransitionError(
                f"QC report targets version {report.reviewed_version}, "
                f"but package '{content_id}' is at version {entity.version}.",
                error_code="qc_version_mismatch",
            )
        stamped_report = (
            report
            if report.reviewed_version == entity.version
            else report.model_copy(update={"reviewed_version": entity.version})
        )
        entity.qc_status = stamped_report.overall_status
        entity.qc_results = stamped_report.model_dump(mode="json")
        entity.updated_at = _utc_now()

        self._db.commit()
        self._db.refresh(entity)
        return self.to_response(entity)

    @staticmethod
    def _assert_valid_qc_for_current_version(entity: ContentPackage) -> None:
        if entity.qc_status not in ("PASS", "WARNING"):
            raise InvalidStateTransitionError(
                f"Cannot transition content with qc_status='{entity.qc_status}'. "
                "Quality control must be run and result in 'PASS' or 'WARNING' before review/approval.",
                error_code="qc_gate_blocked",
            )
        if entity.qc_results is None:
            raise InvalidStateTransitionError(
                "No valid quality control report is present for the current content version.",
                error_code="stale_qc_report",
            )
        report = QualityControlReport.model_validate(entity.qc_results)
        if report.reviewed_version != entity.version:
            raise InvalidStateTransitionError(
                f"QC report is stale (reviewed version {report.reviewed_version} != current version {entity.version}).",
                error_code="stale_qc_report",
            )

    def submit_for_approval(
        self,
        content_id: str,
        *,
        notes: Optional[str] = None,
    ) -> ContentPackageResponse:
        """Transition draft/needs_revision/rejected -> pending_review if current-version QC is PASS or WARNING."""
        entity = self._require_entity(content_id)
        if entity.approval_status not in ("draft", "needs_revision", "rejected"):
            raise InvalidStateTransitionError(
                f"Cannot submit content in approval_status='{entity.approval_status}'. "
                "Only 'draft', 'needs_revision', or 'rejected' packages can be submitted.",
                error_code="invalid_approval_transition",
            )
        self._assert_valid_qc_for_current_version(entity)

        entity.approval_status = "pending_review"
        if notes is not None and notes.strip():
            entity.reviewer_notes = notes.strip()
        entity.updated_at = _utc_now()

        self._db.commit()
        self._db.refresh(entity)
        return self.to_response(entity)

    def approve_content(
        self,
        content_id: str,
        *,
        reviewed_by: str,
        reviewer_notes: Optional[str] = None,
    ) -> ContentPackageResponse:
        """Human approval transition: pending_review -> approved."""
        entity = self._require_entity(content_id)
        if entity.approval_status != "pending_review":
            raise InvalidStateTransitionError(
                f"Cannot approve content in approval_status='{entity.approval_status}'. "
                "Package must be in 'pending_review' status.",
                error_code="invalid_approval_transition",
            )
        self._assert_valid_qc_for_current_version(entity)

        entity.approval_status = "approved"
        entity.reviewed_by = reviewed_by.strip()
        if reviewer_notes is not None:
            entity.reviewer_notes = reviewer_notes.strip() or None
        entity.reviewed_at = _utc_now()
        entity.updated_at = _utc_now()

        self._db.commit()
        self._db.refresh(entity)
        return self.to_response(entity)

    def push_to_air(self, content_id: str, *, actor: str = "Studio User") -> ContentPackageResponse:
        """Directly mark a content package as ready to air (approved) without QC/approval gates."""
        entity = self._require_entity(content_id)
        entity.approval_status = "approved"
        entity.reviewed_by = actor.strip() or "Studio User"
        entity.reviewer_notes = "Pushed directly to AIR from simplified Studio flow."
        entity.reviewed_at = _utc_now()
        entity.updated_at = _utc_now()

        self._db.commit()
        self._db.refresh(entity)
        return self.to_response(entity)

    def reject_content(
        self,
        content_id: str,
        *,
        reviewed_by: str,
        reviewer_notes: str,
        revision_requested: bool = True,
    ) -> ContentPackageResponse:
        """Human rejection transition: pending_review -> needs_revision (or rejected)."""
        entity = self._require_entity(content_id)
        if entity.approval_status != "pending_review":
            raise InvalidStateTransitionError(
                f"Cannot reject content in approval_status='{entity.approval_status}'. "
                "Package must be in 'pending_review' status.",
                error_code="invalid_approval_transition",
            )
        cleaned_notes = reviewer_notes.strip()
        if not cleaned_notes:
            raise ValidationRoutingError(
                "A non-empty rejection reason is required.",
                error_code="missing_rejection_reason",
                status_code=422,
            )

        entity.approval_status = "needs_revision" if revision_requested else "rejected"
        entity.reviewed_by = reviewed_by.strip()
        entity.reviewer_notes = cleaned_notes
        entity.reviewed_at = _utc_now()
        entity.updated_at = _utc_now()

        self._db.commit()
        self._db.refresh(entity)
        return self.to_response(entity)

    def save_visual_prompt_note(
        self,
        content_id: str,
        *,
        visual_type: str,
        prompt_text: str,
    ) -> ContentPackageResponse:
        """Persist a generated image/thumbnail prompt on the package without resetting QC/approval."""
        entity = self._require_entity(content_id)
        cleaned = prompt_text.strip()
        if cleaned:
            if visual_type == "thumbnail":
                entity.thumbnail_concept = cleaned
            else:
                existing = [str(p) for p in (entity.visual_prompts or []) if str(p).strip()]
                entity.visual_prompts = [cleaned] + [p for p in existing if p != cleaned]
            entity.updated_at = _utc_now()
            self._db.commit()
            self._db.refresh(entity)
        return self.to_response(entity)

    def delete_package(self, content_id: str, business_id: str) -> bool:
        """Delete a ContentPackage and linked media/schedule records only if owned by business_id."""
        entity = self._db.get(ContentPackage, content_id)
        if entity is None:
            raise ResourceNotFoundError(
                f"Content package '{content_id}' was not found.",
                error_code="content_not_found",
            )
        if entity.business_id != business_id:
            raise ValidationRoutingError(
                f"Content package '{content_id}' belongs to business '{entity.business_id}', "
                f"not '{business_id}'.",
                error_code="business_content_mismatch",
                status_code=400,
            )
        self._db.execute(delete(PostPerformanceMetric).where(PostPerformanceMetric.content_id == entity.id))
        self._db.execute(delete(ScheduledPost).where(ScheduledPost.content_id == entity.id))
        self._db.execute(delete(MediaAsset).where(MediaAsset.content_id == entity.id))
        self._db.delete(entity)
        self._db.commit()
        return True

    @staticmethod
    def to_response(entity: ContentPackage) -> ContentPackageResponse:
        sources = [
            SourceReference.model_validate(item)
            for item in (entity.source_references or [])
        ]
        qc_report = None
        if entity.qc_results is not None and entity.qc_status != "NOT_RUN":
            candidate = QualityControlReport.model_validate(entity.qc_results)
            if candidate.reviewed_version is None or candidate.reviewed_version == entity.version:
                qc_report = candidate
        return ContentPackageResponse(
            id=entity.id,
            business_id=entity.business_id,
            channel_id=entity.channel_id,
            campaign_id=entity.campaign_id,
            research_id=entity.research_id,
            research_ids=entity.research_ids or [],
            strategy_id=entity.strategy_id,
            topic=entity.topic,
            objective=entity.objective,
            language=entity.language,
            platform=entity.platform,
            content_format=entity.content_format,
            hook=entity.hook,
            main_body=entity.main_body,
            format_payload=entity.format_payload or {},
            caption_or_description=entity.caption_or_description,
            cta=entity.cta,
            hashtags_or_keywords=entity.hashtags_or_keywords or [],
            visual_prompts=entity.visual_prompts or [],
            thumbnail_concept=entity.thumbnail_concept,
            source_references=sources,
            claims_requiring_verification=entity.claims_requiring_verification or [],
            qc_status=entity.qc_status,  # type: ignore[arg-type]
            qc_results=qc_report,
            approval_status=entity.approval_status,  # type: ignore[arg-type]
            reviewer_notes=entity.reviewer_notes,
            reviewed_by=entity.reviewed_by,
            reviewed_at=entity.reviewed_at,
            version=entity.version,
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )
