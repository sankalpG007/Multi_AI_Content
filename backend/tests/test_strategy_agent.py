"""Tests for StrategyAgent output constraints and guardrails."""

from datetime import datetime, timezone

from app.agents.strategy_agent import (
    StrategyAgent,
    _GeminiIdeaItem,
    _GeminiIdeasPayload,
    _GeminiStrategyPayload,
)
from app.businesses import get_business_profile
from app.channels import get_channel_profile
from app.config import Settings
from app.schemas.research import ResearchResponse, SourceReference
from app.services.gemini_service import GeminiService
from tests.conftest import FakeGeminiClient


def test_strategy_agent_marks_pending_audience_as_hypothesis_and_filters_formats(
    test_settings: Settings,
) -> None:
    gemini_payload = _GeminiStrategyPayload(
        suggested_campaign_themes=["Homebuyer Literacy Series"],
        suggested_target_audience="First-time urban salaried homebuyers in India",
        campaign_objective="Build trust through educational property checklists",
        suggested_content_angles=["How to verify RERA registration online"],
        recommended_formats=["Reels", "TikTok Dance", "Carousel posts"],
        potential_cta="Save this checklist and message for verified project information",
        suggested_keywords=["RERA India", "home buying checklist"],
        compliance_notes=["Avoid promising fixed property appreciation."],
    )
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[gemini_payload]),
    )
    agent = StrategyAgent(gemini_service=gemini)

    research = ResearchResponse(
        campaign_id="camp-1",
        research_id="res-1",
        business_id="real_estate",
        channel_id="real_estate_instagram",
        topic="RERA verification checklist",
        objective="Home-buying awareness",
        language="English",
        search_query="RERA verification checklist India real estate property market guide",
        research_summary="RERA portals provide public registration data for buyers.",
        key_findings=["Buyers can check project timelines on state RERA portals."],
        potential_content_angles=["3-minute RERA portal walkthrough"],
        relevant_keywords=["RERA check", "home buying India"],
        source_references=[
            SourceReference(
                title="RERA Buyer Guide",
                url="https://example.com/rera-guide",
                snippet="State RERA portals list approved project records.",
            )
        ],
        claims_requiring_company_verification=["Company-specific RERA numbers"],
        research_limitations=["General market overview only."],
        created_at=datetime.now(timezone.utc),
    )

    draft = agent.generate_strategy(
        business=get_business_profile("real_estate"),
        channel=get_channel_profile("real_estate_instagram"),
        research=research,
        language="English",
    )

    assert draft.target_audience_is_hypothesis is True
    assert draft.suggested_target_audience.startswith("Hypothesis (pending company confirmation):")
    assert draft.recommended_formats == ["Reels", "Carousel posts"]
    assert "TikTok Dance" not in draft.recommended_formats
    assert any("brand tone" in note.lower() for note in draft.compliance_notes)


def test_strategy_agent_generate_ideas_normalizes_formats(test_settings: Settings) -> None:
    ideas_payload = _GeminiIdeasPayload(
        ideas=[
            _GeminiIdeaItem(
                topic="Life Path Number Basics",
                objective="Numerology education",
                content_category="Number meanings and interpretations",
                suggested_format="YouTube Shorts",
                rationale="Short educational explainers introduce core numerology traditions.",
                verification_requirements=["Confirm practitioner bio before linking consultation CTA"],
            ),
            _GeminiIdeaItem(
                topic="Choosing a Course Workshop",
                objective="Courses and workshops",
                content_category="Courses and workshops",
                suggested_format="InvalidFormat",
                rationale="Clarify curriculum structure using approved details only.",
                verification_requirements=["Confirm approved workshop syllabus and pricing"],
            ),
        ]
    )
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[ideas_payload]),
    )
    agent = StrategyAgent(gemini_service=gemini)

    ideas = agent.generate_ideas(
        business=get_business_profile("numerology"),
        channel=get_channel_profile("numerology_youtube"),
        language="English",
        count=2,
    )

    assert len(ideas) == 2
    assert ideas[0].suggested_format == "YouTube Shorts"
    assert ideas[1].suggested_format == "Long-form videos"
