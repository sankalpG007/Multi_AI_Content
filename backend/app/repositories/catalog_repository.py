"""Repository for persisted business profiles, channels, verified knowledge, and templates."""

from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.entities import (
    BrandKnowledgeItem,
    BusinessProfile,
    ChannelProfile,
    ContentTemplate,
)
from app.schemas.brand_studio import (
    BrandKnowledgeCreateRequest,
    BrandKnowledgeResponse,
    ContentTemplateCreateRequest,
    ContentTemplateResponse,
)
from app.schemas.business import BusinessProfileSchema
from app.schemas.channel import ChannelProfileSchema, ChannelUpdateRequest


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class CatalogRepository:
    """Data-access layer for BusinessProfile, ChannelProfile, BrandKnowledgeItem, and ContentTemplate."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def list_businesses(self) -> List[BusinessProfileSchema]:
        rows = self._db.scalars(select(BusinessProfile).order_by(BusinessProfile.id)).all()
        return [
            BusinessProfileSchema(
                business_id=row.id,
                company_name=row.company_name,
                business_types=row.business_types,
                social_accounts=row.social_accounts,
                target_market=row.target_market,
                supported_languages=row.supported_languages,
                business_goals=row.business_goals,
                content_categories=row.content_categories,
                accuracy_guardrails=row.accuracy_guardrails,
                verified_knowledge_status=row.verified_knowledge_status,
            )
            for row in rows
        ]

    def get_business(self, business_id: str) -> Optional[BusinessProfileSchema]:
        row = self._db.get(BusinessProfile, business_id)
        if row is None:
            return None
        return BusinessProfileSchema(
            business_id=row.id,
            company_name=row.company_name,
            business_types=row.business_types,
            social_accounts=row.social_accounts,
            target_market=row.target_market,
            supported_languages=row.supported_languages,
            business_goals=row.business_goals,
            content_categories=row.content_categories,
            accuracy_guardrails=row.accuracy_guardrails,
            verified_knowledge_status=row.verified_knowledge_status,
        )

    def list_channels(self, business_id: Optional[str] = None) -> List[ChannelProfileSchema]:
        stmt = select(ChannelProfile).order_by(ChannelProfile.id)
        if business_id is not None:
            stmt = stmt.where(ChannelProfile.business_id == business_id)
        rows = self._db.scalars(stmt).all()
        return [self._to_channel_schema(row) for row in rows]

    def get_channel(self, channel_id: str) -> Optional[ChannelProfileSchema]:
        row = self._db.get(ChannelProfile, channel_id)
        if row is None:
            return None
        return self._to_channel_schema(row)

    def update_channel_guidelines(
        self,
        channel_id: str,
        updates: ChannelUpdateRequest,
    ) -> Optional[ChannelProfileSchema]:
        """Update persistent brand guideline fields on an existing ChannelProfile."""
        row = self._db.get(ChannelProfile, channel_id)
        if row is None:
            return None
        payload = updates.model_dump(exclude_unset=True)
        for field_name in (
            "target_audience",
            "brand_tone",
            "posting_frequency",
            "visual_guidelines",
            "hashtag_and_keyword_guidelines",
        ):
            if field_name in payload and payload[field_name] is not None:
                setattr(row, field_name, payload[field_name])
        self._db.commit()
        self._db.refresh(row)
        return self._to_channel_schema(row)

    # ------------------------------------------------------------------
    # Verified Business Knowledge Base (strictly business-isolated)
    # ------------------------------------------------------------------

    def _sync_verified_knowledge_status(self, business_id: str) -> None:
        biz = self._db.get(BusinessProfile, business_id)
        if biz is None:
            return
        active_count = int(
            self._db.scalar(
                select(func.count(BrandKnowledgeItem.id)).where(
                    BrandKnowledgeItem.business_id == business_id,
                    BrandKnowledgeItem.is_active.is_(True),
                )
            )
            or 0
        )
        if active_count > 0:
            biz.verified_knowledge_status = (
                f"Verified ({active_count} approved company knowledge item(s) active)"
            )
        else:
            biz.verified_knowledge_status = (
                f"Pending verified company documents in data/business_knowledge/{business_id}/"
            )

    def list_knowledge_items(
        self,
        business_id: str,
        *,
        active_only: bool = True,
    ) -> List[BrandKnowledgeResponse]:
        stmt = select(BrandKnowledgeItem).where(
            BrandKnowledgeItem.business_id == business_id
        )
        if active_only:
            stmt = stmt.where(BrandKnowledgeItem.is_active.is_(True))
        stmt = stmt.order_by(BrandKnowledgeItem.created_at.desc(), BrandKnowledgeItem.id.desc())
        rows = self._db.scalars(stmt).all()
        return [self._to_knowledge_schema(row) for row in rows]

    def create_knowledge_item(
        self,
        business_id: str,
        payload: BrandKnowledgeCreateRequest,
    ) -> BrandKnowledgeResponse:
        entity = BrandKnowledgeItem(
            business_id=business_id,
            category=payload.category,
            title=payload.title,
            content=payload.content,
            source_label=payload.source_label,
            is_active=True,
        )
        self._db.add(entity)
        self._db.flush()
        self._sync_verified_knowledge_status(business_id)
        self._db.commit()
        self._db.refresh(entity)
        return self._to_knowledge_schema(entity)

    def delete_knowledge_item(self, business_id: str, item_id: str) -> bool:
        """Deactivate a knowledge item only if it exists AND belongs to business_id."""
        entity = self._db.get(BrandKnowledgeItem, item_id)
        if entity is None or entity.business_id != business_id or not entity.is_active:
            return False
        entity.is_active = False
        entity.updated_at = _utc_now()
        self._db.flush()
        self._sync_verified_knowledge_status(business_id)
        self._db.commit()
        return True

    # ------------------------------------------------------------------
    # Reusable Content Templates
    # ------------------------------------------------------------------

    def list_templates(self, business_id: Optional[str] = None) -> List[ContentTemplateResponse]:
        stmt = select(ContentTemplate)
        if business_id is not None:
            stmt = stmt.where(ContentTemplate.business_id == business_id)
        stmt = stmt.order_by(ContentTemplate.created_at.desc(), ContentTemplate.id.desc())
        rows = self._db.scalars(stmt).all()
        return [self._to_template_schema(row) for row in rows]

    def create_template(self, payload: ContentTemplateCreateRequest) -> ContentTemplateResponse:
        entity = ContentTemplate(
            business_id=payload.business_id,
            channel_id=payload.channel_id,
            content_format=payload.content_format,
            language=payload.language,
            name=payload.name,
            topic_prompt=payload.topic_prompt,
            objective=payload.objective,
            target_audience=payload.target_audience,
            tone_style=payload.tone_style,
            creation_mode=payload.creation_mode,
        )
        self._db.add(entity)
        self._db.commit()
        self._db.refresh(entity)
        return self._to_template_schema(entity)

    def delete_template(self, template_id: str) -> bool:
        entity = self._db.get(ContentTemplate, template_id)
        if entity is None:
            return False
        self._db.delete(entity)
        self._db.commit()
        return True

    @staticmethod
    def _to_channel_schema(row: ChannelProfile) -> ChannelProfileSchema:
        return ChannelProfileSchema(
            channel_id=row.id,
            business_id=row.business_id,
            business_name=row.business_name,
            platform=row.platform,  # type: ignore[arg-type]
            account_url=row.account_url,  # type: ignore[arg-type]
            supported_languages=row.supported_languages,
            target_market=row.target_market,
            business_goals=row.business_goals,
            content_formats=row.content_formats,
            target_audience=row.target_audience,
            brand_tone=row.brand_tone,
            posting_frequency=row.posting_frequency,
            visual_guidelines=row.visual_guidelines,
            hashtag_and_keyword_guidelines=row.hashtag_and_keyword_guidelines,
            is_active=row.is_active,
        )

    @staticmethod
    def _to_knowledge_schema(row: BrandKnowledgeItem) -> BrandKnowledgeResponse:
        return BrandKnowledgeResponse(
            id=row.id,
            business_id=row.business_id,
            category=row.category,
            title=row.title,
            content=row.content,
            source_label=row.source_label,
            is_active=row.is_active,
            created_at=row.created_at,
            updated_at=row.updated_at,
        )

    @staticmethod
    def _to_template_schema(row: ContentTemplate) -> ContentTemplateResponse:
        return ContentTemplateResponse(
            id=row.id,
            business_id=row.business_id,
            channel_id=row.channel_id,
            content_format=row.content_format,
            language=row.language,
            name=row.name,
            topic_prompt=row.topic_prompt,
            objective=row.objective,
            target_audience=row.target_audience,
            tone_style=row.tone_style,
            creation_mode=row.creation_mode,
            created_at=row.created_at,
        )
