"""Tests for ResearchAgent with mocked Tavily/Gemini and failure handling."""

import pytest

from app.agents.research_agent import ResearchAgent, _GeminiResearchSynthesis
from app.businesses import get_business_profile
from app.channels import get_channel_profile
from app.config import Settings
from app.services.exceptions import ExternalServiceError
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def test_research_agent_real_estate_filters_hallucinated_urls(test_settings: Settings) -> None:
    tavily_client = FakeTavilyClient()
    gemini_payload = _GeminiResearchSynthesis(
        research_summary="Pan-India homebuyer due diligence centers on RERA verification and title checks.",
        key_findings=["Verify RERA registration before booking."],
        potential_content_angles=["5-step RERA check before visiting a site"],
        relevant_keywords=["RERA verification India", "home buying checklist"],
        cited_source_urls=[
            "https://example.com/india-real-estate-guide",
            "https://fabricated-site.example/fake-link",
        ],
        claims_requiring_company_verification=["Specific project RERA IDs"],
        research_limitations=["General market sources only."],
    )
    gemini_client = FakeGeminiClient(payloads=[gemini_payload])

    agent = ResearchAgent(
        tavily_service=TavilyService(settings=test_settings, client=tavily_client),
        gemini_service=GeminiService(settings=test_settings, client=gemini_client),
    )

    draft = agent.run(
        business=get_business_profile("real_estate"),
        channel=get_channel_profile("real_estate_instagram"),
        topic="RERA checklist for first-time buyers",
        language="English",
        objective="Home-buying awareness",
    )

    assert len(tavily_client.queries) == 1
    assert "India real estate" in tavily_client.queries[0]
    urls = [src.url for src in draft.source_references]
    assert urls == ["https://example.com/india-real-estate-guide"]
    assert "https://fabricated-site.example/fake-link" not in urls
    assert any("Real Game Changer by Dr. Amol Mourya" in c for c in draft.claims_requiring_company_verification)


def test_research_agent_numerology_adds_epistemic_limitations_in_hindi(test_settings: Settings) -> None:
    tavily_client = FakeTavilyClient(
        results=[
            {
                "title": "Chaldean Numerology Overview",
                "url": "https://example.com/numerology-traditions",
                "content": "Traditional numerology associates life path numbers with personality themes.",
                "score": 0.9,
            }
        ]
    )
    gemini_payload = _GeminiResearchSynthesis(
        research_summary="पारंपरिक अंक ज्योतिष में मूलांक को व्यक्तित्व की व्याख्या से जोड़ा जाता है।",
        key_findings=["अंक ज्योतिष एक पारंपरिक विश्वास प्रणाली है।"],
        potential_content_angles=["मूलांक 1 से 9 का पारंपरिक परिचय"],
        relevant_keywords=["अंक ज्योतिष", "मूलांक"],
        cited_source_urls=["https://example.com/numerology-traditions"],
        claims_requiring_company_verification=[],
        research_limitations=[],
    )
    gemini_client = FakeGeminiClient(payloads=[gemini_payload])

    agent = ResearchAgent(
        tavily_service=TavilyService(settings=test_settings, client=tavily_client),
        gemini_service=GeminiService(settings=test_settings, client=gemini_client),
    )

    draft = agent.run(
        business=get_business_profile("numerology"),
        channel=get_channel_profile("numerology_youtube"),
        topic="मूलांक और अंक ज्योतिष",
        language="Hindi",
    )

    assert len(draft.source_references) == 1
    assert any("traditional belief systems" in note.lower() for note in draft.research_limitations)
    assert any("Megha Maurya - Numerology & Astro" in c for c in draft.claims_requiring_company_verification)


def test_tavily_missing_api_key_fails_safely(tmp_path) -> None:
    unconfigured = Settings(
        database_url=f"sqlite:///{(tmp_path / 'unconf.db').as_posix()}",
        tavily_api_key="your_tavily_api_key_here",
        gemini_api_key="your_gemini_api_key_here",
    )
    tavily_service = TavilyService(settings=unconfigured)
    with pytest.raises(ExternalServiceError) as exc_info:
        tavily_service.search("India housing market")
    assert exc_info.value.service == "tavily"
    assert exc_info.value.status_code == 503
    assert exc_info.value.error_code == "tavily_not_configured"


def test_tavily_timeout_and_error_handled_safely(test_settings: Settings) -> None:
    tavily_service = TavilyService(
        settings=test_settings,
        client=FakeTavilyClient(error=TimeoutError("Timed out")),
    )
    with pytest.raises(ExternalServiceError) as exc_info:
        tavily_service.search("India housing market")
    assert exc_info.value.service == "tavily"
    assert exc_info.value.status_code == 504
    assert exc_info.value.error_code == "tavily_timeout"


def test_gemini_missing_api_key_and_invalid_json_handled_safely(tmp_path, test_settings: Settings) -> None:
    unconfigured = Settings(
        database_url=f"sqlite:///{(tmp_path / 'unconf2.db').as_posix()}",
        gemini_api_key=None,
    )
    gemini_unconf = GeminiService(settings=unconfigured)
    with pytest.raises(ExternalServiceError) as exc_info:
        gemini_unconf.generate_structured(
            "hello",
            response_model=_GeminiResearchSynthesis,
            system_instruction="sys",
        )
    assert exc_info.value.service == "gemini"
    assert exc_info.value.status_code == 503

    bad_json_client = FakeGeminiClient(payloads=["not-valid-json"])
    gemini_bad = GeminiService(settings=test_settings, client=bad_json_client)
    with pytest.raises(ExternalServiceError) as bad_exc:
        gemini_bad.generate_structured(
            "hello",
            response_model=_GeminiResearchSynthesis,
            system_instruction="sys",
        )
    assert bad_exc.value.service == "gemini"
    assert bad_exc.value.status_code == 502
    assert bad_exc.value.error_code == "gemini_invalid_json"
