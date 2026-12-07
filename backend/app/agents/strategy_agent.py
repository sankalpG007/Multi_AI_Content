"""Strategy agent for Phase 1 campaign ideas and research-backed strategy."""

from dataclasses import dataclass
import json
from typing import List, Optional

from pydantic import BaseModel, Field

from app.schemas.analytics import WinningTopicInsight
from app.schemas.business import BusinessProfileSchema
from app.schemas.campaign import CampaignIdeaItem
from app.schemas.channel import ChannelProfileSchema
from app.schemas.research import ResearchResponse
from app.services.gemini_service import GeminiService


class _GeminiIdeaItem(BaseModel):
    topic: str = Field(..., min_length=4)
    objective: str = Field(..., min_length=4)
    content_category: str = Field(..., min_length=2)
    suggested_format: str = Field(..., min_length=2)
    rationale: str = Field(..., min_length=10)
    verification_requirements: List[str] = Field(default_factory=list)


class _GeminiIdeasPayload(BaseModel):
    ideas: List[_GeminiIdeaItem] = Field(..., min_length=1)


class _GeminiStrategyPayload(BaseModel):
    suggested_campaign_themes: List[str] = Field(..., min_length=1)
    suggested_target_audience: str = Field(..., min_length=5)
    campaign_objective: str = Field(..., min_length=5)
    suggested_content_angles: List[str] = Field(..., min_length=1)
    recommended_formats: List[str] = Field(..., min_length=1)
    potential_cta: str = Field(..., min_length=4)
    suggested_keywords: List[str] = Field(..., min_length=1)
    compliance_notes: List[str] = Field(default_factory=list)


@dataclass(frozen=True)
class StrategyDraft:
    """Validated Phase 1 strategy output ready for persistence."""

    suggested_campaign_themes: List[str]
    suggested_target_audience: str
    target_audience_is_hypothesis: bool
    campaign_objective: str
    suggested_content_angles: List[str]
    recommended_formats: List[str]
    potential_cta: str
    suggested_keywords: List[str]
    compliance_notes: List[str]


def _format_winning_insights_block(
    winning_insights: Optional[List[WinningTopicInsight]],
) -> Optional[str]:
    if not winning_insights:
        return None
    lines = [
        "HISTORICAL PERFORMANCE & WINNING TOPICS (Real Audience Data for This Brand):",
        "Prioritize proven high-engagement topics, hooks, and formats below, and explicitly note when a recommendation builds on a top-performing post:",
    ]
    for item in winning_insights:
        lines.append(
            f"- Topic: '{item.topic}' | Format: {item.content_format} | Channel: {item.channel_id} ({item.platform}) | "
            f"Views: {item.views}, Reach: {item.reach}, Engagement: {item.engagement_rate:.2f}% ({item.win_reason})"
        )
    return "\n".join(lines)


class StrategyAgent:
    """Generates Phase 1 campaign ideas and channel-aligned campaign strategies."""

    def __init__(self, gemini_service: GeminiService) -> None:
        self._gemini = gemini_service

    def generate_ideas(
        self,
        *,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        language: str,
        count: int,
        focus_area: Optional[str] = None,
        winning_insights: Optional[List[WinningTopicInsight]] = None,
    ) -> List[CampaignIdeaItem]:
        """Generate AI-suggested campaign ideas constrained to business & channel rules."""
        guardrails = "\n".join(f"- {rule}" for rule in business.accuracy_guardrails)
        lang_guidance = (
            "Write all outputs in Hinglish (conversational spoken Hindi written strictly in Roman/English letters, NEVER Devanagari script; keep technical terms like RERA, ROI, EMI, Mulank, Life Path clear)."
            if language == "Hinglish"
            else f"Write all outputs in {language}."
        )
        system_instruction = (
            "You are a senior social media marketing strategist for Phase 1 planning. "
            "Generate campaign ideas ONLY (no full scripts, captions, or finished posts). "
            f"{lang_guidance} "
            f"Restrict `suggested_format` strictly to one of: {', '.join(channel.content_formats)}.\n"
            f"Mandatory guardrails:\n{guardrails}"
        )

        payload = {
            "business_id": business.business_id,
            "company_name": business.company_name,
            "business_types": business.business_types,
            "target_market": business.target_market,
            "business_goals": business.business_goals,
            "content_categories": business.content_categories,
            "channel_id": channel.channel_id,
            "platform": channel.platform,
            "allowed_formats": channel.content_formats,
            "language": language,
            "requested_count": count,
            "focus_area": focus_area or "General brand growth aligned with business goals",
        }
        prompt = (
            f"Suggest exactly {count} high-value, compliant campaign ideas for the following profile:\n\n"
            f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
        )
        insights_block = _format_winning_insights_block(winning_insights)
        if insights_block:
            prompt = f"{prompt}\n\n{insights_block}"

        generated = self._gemini.generate_structured(
            prompt,
            response_model=_GeminiIdeasPayload,
            system_instruction=system_instruction,
            temperature=0.4,
        )

        allowed_formats_map = {fmt.lower(): fmt for fmt in channel.content_formats}
        default_format = channel.content_formats[0]

        ideas: List[CampaignIdeaItem] = []
        for item in generated.ideas[:count]:
            normalized_fmt = allowed_formats_map.get(
                item.suggested_format.strip().lower(),
                default_format,
            )
            ideas.append(
                CampaignIdeaItem(
                    campaign_id=None,
                    topic=item.topic.strip(),
                    objective=item.objective.strip(),
                    content_category=item.content_category.strip(),
                    suggested_format=normalized_fmt,
                    rationale=item.rationale.strip(),
                    verification_requirements=[
                        req.strip() for req in item.verification_requirements if req.strip()
                    ],
                )
            )
        return ideas

    def generate_strategy(
        self,
        *,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        research: ResearchResponse,
        language: str,
        winning_insights: Optional[List[WinningTopicInsight]] = None,
    ) -> StrategyDraft:
        """Generate a Phase 1 campaign strategy grounded in saved research."""
        audience_pending = "pending" in channel.target_audience.lower()
        guardrails = "\n".join(f"- {rule}" for rule in business.accuracy_guardrails)

        lang_guidance = (
            "Write all outputs in Hinglish (conversational spoken Hindi written strictly in Roman/English letters, NEVER Devanagari script; keep technical terms clear)."
            if language == "Hinglish"
            else f"Write all outputs in {language}."
        )
        system_instruction = (
            "You are a senior social media strategy architect for Phase 1 campaign planning. "
            "Do NOT generate full finished content packages, full video scripts, or final captions (Phase 2). "
            f"{lang_guidance} "
            f"Restrict `recommended_formats` strictly to: {', '.join(channel.content_formats)}. "
            "Do not invent unverified company claims, pricing, credentials, or guaranteed outcomes.\n"
            f"Mandatory guardrails:\n{guardrails}"
        )

        payload = {
            "business_id": business.business_id,
            "company_name": business.company_name,
            "business_goals": business.business_goals,
            "channel_id": channel.channel_id,
            "platform": channel.platform,
            "allowed_formats": channel.content_formats,
            "channel_target_audience_status": channel.target_audience,
            "channel_brand_tone_status": channel.brand_tone,
            "channel_posting_frequency_status": channel.posting_frequency,
            "channel_visual_guidelines_status": channel.visual_guidelines,
            "language": language,
            "campaign_topic": research.topic,
            "campaign_objective": research.objective or "Not specified",
            "research_summary": research.research_summary,
            "key_findings": research.key_findings,
            "potential_content_angles": research.potential_content_angles,
            "relevant_keywords": research.relevant_keywords,
            "claims_requiring_company_verification": research.claims_requiring_company_verification,
        }
        prompt = (
            "Based on the saved research below, produce a structured Phase 1 campaign strategy:\n\n"
            f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
        )
        insights_block = _format_winning_insights_block(winning_insights)
        if insights_block:
            prompt = f"{prompt}\n\n{insights_block}"

        generated = self._gemini.generate_structured(
            prompt,
            response_model=_GeminiStrategyPayload,
            system_instruction=system_instruction,
            temperature=0.3,
        )

        audience_text = generated.suggested_target_audience.strip()
        if audience_pending and "hypothesis" not in audience_text.lower():
            audience_text = f"Hypothesis (pending company confirmation): {audience_text}"

        allowed_map = {fmt.lower(): fmt for fmt in channel.content_formats}
        valid_formats = [
            allowed_map[fmt.strip().lower()]
            for fmt in generated.recommended_formats
            if fmt.strip().lower() in allowed_map
        ]
        if not valid_formats:
            valid_formats = [channel.content_formats[0]]

        compliance_notes = [note.strip() for note in generated.compliance_notes if note.strip()]
        if "pending" in channel.brand_tone.lower():
            compliance_notes.append(
                f"Channel brand tone ({channel.brand_tone}) and visual guidelines ({channel.visual_guidelines}) must be reviewed before Phase 2 production."
            )

        return StrategyDraft(
            suggested_campaign_themes=[
                item.strip() for item in generated.suggested_campaign_themes if item.strip()
            ],
            suggested_target_audience=audience_text,
            target_audience_is_hypothesis=audience_pending,
            campaign_objective=generated.campaign_objective.strip(),
            suggested_content_angles=[
                item.strip() for item in generated.suggested_content_angles if item.strip()
            ],
            recommended_formats=list(dict.fromkeys(valid_formats)),
            potential_cta=generated.potential_cta.strip(),
            suggested_keywords=[
                item.strip() for item in generated.suggested_keywords if item.strip()
            ],
            compliance_notes=list(dict.fromkeys(compliance_notes)),
        )
