"""Repository for persisting and querying campaigns, research results, and strategies."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.entities import Campaign, ResearchResult, StrategyResult
from app.schemas.campaign import CampaignDetailResponse, CampaignSummarySchema
from app.schemas.research import ResearchResponse, SourceReference
from app.schemas.strategy import StrategyResponse


class CampaignRepository:
    """Data-access layer for Campaign, ResearchResult, and StrategyResult."""

    def __init__(self, db: Session) -> None:
        self._db = db

    def create_campaign(
        self,
        *,
        business_id: str,
        channel_id: str,
        topic: str,
        objective: Optional[str],
        language: str,
        input_type: str,
        status: str = "created",
    ) -> Campaign:
        campaign = Campaign(
            business_id=business_id,
            channel_id=channel_id,
            topic=topic,
            objective=objective,
            language=language,
            input_type=input_type,
            status=status,
        )
        self._db.add(campaign)
        self._db.commit()
        self._db.refresh(campaign)
        return campaign

    def create_research_result(
        self,
        *,
        campaign: Campaign,
        search_query: str,
        research_summary: str,
        sources: List[SourceReference],
        key_findings: List[str],
        potential_content_angles: List[str],
        relevant_keywords: List[str],
        claims_requiring_company_verification: List[str],
        research_limitations: List[str],
    ) -> ResearchResult:
        result = ResearchResult(
            campaign_id=campaign.id,
            search_query=search_query,
            research_summary=research_summary,
            sources=[src.model_dump() for src in sources],
            key_findings=key_findings,
            potential_content_angles=potential_content_angles,
            relevant_keywords=relevant_keywords,
            claims_requiring_company_verification=claims_requiring_company_verification,
            research_limitations=research_limitations,
        )
        campaign.status = "researched"
        self._db.add(result)
        self._db.commit()
        self._db.refresh(result)
        return result

    def create_strategy_result(
        self,
        *,
        campaign: Campaign,
        research_result: ResearchResult,
        language: str,
        suggested_campaign_themes: List[str],
        suggested_target_audience: str,
        target_audience_is_hypothesis: bool,
        campaign_objective: str,
        suggested_content_angles: List[str],
        recommended_formats: List[str],
        potential_cta: str,
        suggested_keywords: List[str],
        compliance_notes: List[str],
    ) -> StrategyResult:
        strategy = StrategyResult(
            campaign_id=campaign.id,
            research_id=research_result.id,
            language=language,
            suggested_campaign_themes=suggested_campaign_themes,
            suggested_target_audience=suggested_target_audience,
            target_audience_is_hypothesis=target_audience_is_hypothesis,
            campaign_objective=campaign_objective,
            suggested_content_angles=suggested_content_angles,
            recommended_formats=recommended_formats,
            potential_cta=potential_cta,
            suggested_keywords=suggested_keywords,
            compliance_notes=compliance_notes,
        )
        campaign.status = "strategized"
        self._db.add(strategy)
        self._db.commit()
        self._db.refresh(strategy)
        return strategy

    def list_campaigns(
        self,
        *,
        business_id: Optional[str] = None,
        channel_id: Optional[str] = None,
    ) -> List[CampaignSummarySchema]:
        stmt = select(Campaign).order_by(Campaign.created_at.desc())
        if business_id is not None:
            stmt = stmt.where(Campaign.business_id == business_id)
        if channel_id is not None:
            stmt = stmt.where(Campaign.channel_id == channel_id)
        rows = self._db.scalars(stmt).all()
        return [self.to_campaign_summary(row) for row in rows]

    def get_campaign_entity(self, campaign_id: str) -> Optional[Campaign]:
        stmt = (
            select(Campaign)
            .where(Campaign.id == campaign_id)
            .options(
                selectinload(Campaign.research_results),
                selectinload(Campaign.strategies),
            )
        )
        return self._db.scalars(stmt).first()

    def get_research_entity(self, research_id: str) -> Optional[ResearchResult]:
        return self._db.get(ResearchResult, research_id)

    def get_strategy_entity(self, strategy_id: str) -> Optional[StrategyResult]:
        return self._db.get(StrategyResult, strategy_id)

    def get_campaign_detail(self, campaign_id: str) -> Optional[CampaignDetailResponse]:
        campaign = self.get_campaign_entity(campaign_id)
        if campaign is None:
            return None
        return CampaignDetailResponse(
            campaign=self.to_campaign_summary(campaign),
            research_results=[
                self.to_research_response(campaign, r) for r in campaign.research_results
            ],
            strategies=[
                self.to_strategy_response(campaign, s) for s in campaign.strategies
            ],
        )

    def delete_campaign(self, campaign_id: str, *, business_id: str) -> bool:
        """Delete a campaign (and its cascaded research/strategy rows) only if owned by business_id."""
        campaign = self._db.get(Campaign, campaign_id)
        if campaign is None or campaign.business_id != business_id:
            return False
        self._db.delete(campaign)
        self._db.commit()
        return True

    @staticmethod
    def to_campaign_summary(campaign: Campaign) -> CampaignSummarySchema:
        return CampaignSummarySchema(
            id=campaign.id,
            business_id=campaign.business_id,
            channel_id=campaign.channel_id,
            topic=campaign.topic,
            objective=campaign.objective,
            language=campaign.language,
            input_type=campaign.input_type,  # type: ignore[arg-type]
            status=campaign.status,
            created_at=campaign.created_at,
        )

    @staticmethod
    def to_research_response(campaign: Campaign, research: ResearchResult) -> ResearchResponse:
        sources = [SourceReference.model_validate(item) for item in (research.sources or [])]
        return ResearchResponse(
            campaign_id=campaign.id,
            research_id=research.id,
            business_id=campaign.business_id,
            channel_id=campaign.channel_id,
            topic=campaign.topic,
            objective=campaign.objective,
            language=campaign.language,
            search_query=research.search_query,
            research_summary=research.research_summary,
            key_findings=research.key_findings or [],
            potential_content_angles=research.potential_content_angles or [],
            relevant_keywords=research.relevant_keywords or [],
            source_references=sources,
            claims_requiring_company_verification=research.claims_requiring_company_verification or [],
            research_limitations=research.research_limitations or [],
            created_at=research.created_at,
        )

    @staticmethod
    def to_strategy_response(campaign: Campaign, strategy: StrategyResult) -> StrategyResponse:
        return StrategyResponse(
            strategy_id=strategy.id,
            campaign_id=campaign.id,
            research_id=strategy.research_id,
            business_id=campaign.business_id,
            channel_id=campaign.channel_id,
            language=strategy.language,
            suggested_campaign_themes=strategy.suggested_campaign_themes or [],
            suggested_target_audience=strategy.suggested_target_audience,
            target_audience_is_hypothesis=strategy.target_audience_is_hypothesis,
            campaign_objective=strategy.campaign_objective,
            suggested_content_angles=strategy.suggested_content_angles or [],
            recommended_formats=strategy.recommended_formats or [],
            potential_cta=strategy.potential_cta,
            suggested_keywords=strategy.suggested_keywords or [],
            compliance_notes=strategy.compliance_notes or [],
            created_at=strategy.created_at,
        )
