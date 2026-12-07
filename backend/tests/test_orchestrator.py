"""Tests for deterministic orchestrator routing, matching, and validation."""

import pytest

from app.agents import OrchestratorAgent, ResearchAgent, StrategyAgent
from app.models.entities import ChannelProfile
from app.repositories import CampaignRepository, CatalogRepository
from app.services.exceptions import ValidationRoutingError
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def _build_orchestrator(db_session, test_settings) -> OrchestratorAgent:
    tavily = TavilyService(settings=test_settings, client=FakeTavilyClient())
    gemini = GeminiService(settings=test_settings, client=FakeGeminiClient())
    return OrchestratorAgent(
        catalog_repo=CatalogRepository(db_session),
        campaign_repo=CampaignRepository(db_session),
        research_agent=ResearchAgent(tavily_service=tavily, gemini_service=gemini),
        strategy_agent=StrategyAgent(gemini_service=gemini),
    )


@pytest.mark.parametrize(
    ("business_id", "channel_id", "raw_lang", "expected_lang"),
    [
        ("real_estate", "real_estate_instagram", "English", "English"),
        ("real_estate", "real_estate_youtube", "hindi", "Hindi"),
        ("numerology", "numerology_instagram", "hi", "Hindi"),
        ("numerology", "numerology_youtube", "en", "English"),
        ("real_estate", "real_estate_instagram", "hinglish", "Hinglish"),
        ("numerology", "numerology_youtube", "Hinglish", "Hinglish"),
    ],
)
def test_valid_business_channel_language_combinations(
    db_session,
    test_settings,
    business_id: str,
    channel_id: str,
    raw_lang: str,
    expected_lang: str,
) -> None:
    orchestrator = _build_orchestrator(db_session, test_settings)
    context = orchestrator.validate_and_load_context(
        business_id=business_id,
        channel_id=channel_id,
        language=raw_lang,
    )
    assert context.business.business_id == business_id
    assert context.channel.channel_id == channel_id
    assert context.language == expected_lang


@pytest.mark.parametrize(
    ("business_id", "channel_id"),
    [
        ("real_estate", "numerology_instagram"),
        ("real_estate", "numerology_youtube"),
        ("numerology", "real_estate_instagram"),
        ("numerology", "real_estate_youtube"),
    ],
)
def test_mismatched_business_and_channel_rejected(
    db_session,
    test_settings,
    business_id: str,
    channel_id: str,
) -> None:
    orchestrator = _build_orchestrator(db_session, test_settings)
    with pytest.raises(ValidationRoutingError) as exc_info:
        orchestrator.validate_and_load_context(
            business_id=business_id,
            channel_id=channel_id,
            language="English",
        )
    assert exc_info.value.error_code == "business_channel_mismatch"


def test_unknown_channel_rejected(db_session, test_settings) -> None:
    orchestrator = _build_orchestrator(db_session, test_settings)
    with pytest.raises(ValidationRoutingError) as exc_info:
        orchestrator.validate_and_load_context(
            business_id="real_estate",
            channel_id="real_estate_tiktok",
            language="English",
        )
    assert exc_info.value.error_code == "unknown_channel"


def test_unknown_business_rejected(db_session, test_settings) -> None:
    orchestrator = _build_orchestrator(db_session, test_settings)
    with pytest.raises(ValidationRoutingError) as exc_info:
        orchestrator.validate_and_load_context(
            business_id="ecommerce",
            channel_id="real_estate_instagram",
            language="English",
        )
    assert exc_info.value.error_code == "unknown_business"


def test_unsupported_language_rejected(db_session, test_settings) -> None:
    orchestrator = _build_orchestrator(db_session, test_settings)
    with pytest.raises(ValidationRoutingError) as exc_info:
        orchestrator.validate_and_load_context(
            business_id="numerology",
            channel_id="numerology_instagram",
            language="French",
        )
    assert exc_info.value.error_code == "unsupported_language"


def test_inactive_channel_rejected(db_session, test_settings) -> None:
    channel_row = db_session.get(ChannelProfile, "real_estate_instagram")
    assert channel_row is not None
    channel_row.is_active = False
    db_session.commit()

    orchestrator = _build_orchestrator(db_session, test_settings)
    with pytest.raises(ValidationRoutingError) as exc_info:
        orchestrator.validate_and_load_context(
            business_id="real_estate",
            channel_id="real_estate_instagram",
            language="English",
        )
    assert exc_info.value.error_code == "inactive_channel"
