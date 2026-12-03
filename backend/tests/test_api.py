"""End-to-end FastAPI endpoint tests with isolated SQLite and mocked external APIs."""

from app.agents.research_agent import _GeminiResearchSynthesis
from app.agents.strategy_agent import (
    _GeminiIdeaItem,
    _GeminiIdeasPayload,
    _GeminiStrategyPayload,
)
from app.config import Settings
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def test_health_businesses_and_channels_endpoints(make_test_client) -> None:
    client = make_test_client()

    health = client.get("/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"

    businesses = client.get("/businesses")
    assert businesses.status_code == 200
    biz_data = businesses.json()
    assert biz_data["total"] == 2
    assert {b["business_id"] for b in biz_data["businesses"]} == {"real_estate", "numerology"}

    channels = client.get("/channels")
    assert channels.status_code == 200
    ch_data = channels.json()
    assert ch_data["total"] == 4

    filtered = client.get("/channels", params={"business_id": "numerology"})
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 2

    single = client.get("/channels/real_estate_instagram")
    assert single.status_code == 200
    assert single.json()["platform"] == "instagram"

    missing = client.get("/channels/nonexistent")
    assert missing.status_code == 404


def test_campaign_ideas_persistence(make_test_client, test_settings: Settings) -> None:
    ideas_payload = _GeminiIdeasPayload(
        ideas=[
            _GeminiIdeaItem(
                topic="Stamp Duty and Registration Basics in India",
                objective="Property education",
                content_category="Property education",
                suggested_format="Carousel posts",
                rationale="Educates Pan-India homebuyers without inventing project pricing.",
                verification_requirements=["Cite official state registration rules only"],
            )
        ]
    )
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[ideas_payload]),
    )
    client = make_test_client(gemini_service=gemini_service)

    resp = client.post(
        "/campaigns/ideas",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "count": 1,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["ideas"]) == 1
    campaign_id = data["ideas"][0]["campaign_id"]
    assert campaign_id is not None

    campaigns = client.get("/campaigns", params={"business_id": "real_estate"})
    assert campaigns.status_code == 200
    assert campaigns.json()["total"] == 1
    assert campaigns.json()["campaigns"][0]["input_type"] == "ai_suggested"


def test_research_strategy_and_campaign_detail_persistence(
    make_test_client,
    test_settings: Settings,
) -> None:
    research_synthesis = _GeminiResearchSynthesis(
        research_summary="Homebuyers in India verify RERA registration and occupancy certificates.",
        key_findings=["RERA disclosures protect buyer transparency."],
        potential_content_angles=["How to read a RERA project status page"],
        relevant_keywords=["RERA India", "occupancy certificate"],
        cited_source_urls=["https://example.com/india-real-estate-guide"],
        claims_requiring_company_verification=["Project RERA ID and price sheet"],
        research_limitations=["General regulatory overview only."],
    )
    strategy_payload = _GeminiStrategyPayload(
        suggested_campaign_themes=["Transparent Home Buying"],
        suggested_target_audience="Prospective residential buyers in Indian metro cities",
        campaign_objective="Property education and buyer trust",
        suggested_content_angles=["RERA checklist carousel"],
        recommended_formats=["Carousel posts", "Reels"],
        potential_cta="DM for verified brochure details",
        suggested_keywords=["RERA checklist", "Pan India real estate"],
        compliance_notes=["Do not publish unverified pricing."],
    )

    tavily_service = TavilyService(settings=test_settings, client=FakeTavilyClient())
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[research_synthesis, strategy_payload]),
    )
    client = make_test_client(tavily_service=tavily_service, gemini_service=gemini_service)

    research_resp = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "RERA verification checklist",
            "language": "English",
            "objective": "Home-buying awareness",
        },
    )
    assert research_resp.status_code == 201
    research_data = research_resp.json()
    campaign_id = research_data["campaign_id"]
    assert research_data["source_references"][0]["url"] == "https://example.com/india-real-estate-guide"

    strategy_resp = client.post(
        "/strategy",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "campaign_id": campaign_id,
        },
    )
    assert strategy_resp.status_code == 201
    strategy_data = strategy_resp.json()
    assert strategy_data["target_audience_is_hypothesis"] is True
    assert strategy_data["recommended_formats"] == ["Carousel posts", "Reels"]

    detail_resp = client.get(f"/campaigns/{campaign_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["campaign"]["status"] == "strategized"
    assert detail["campaign"]["input_type"] == "manual"
    assert len(detail["research_results"]) == 1
    assert len(detail["strategies"]) == 1


def test_api_rejects_mismatched_channel_and_handles_external_failures(
    make_test_client,
    test_settings: Settings,
) -> None:
    failing_tavily = TavilyService(
        settings=test_settings,
        client=FakeTavilyClient(error=RuntimeError("Tavily upstream down")),
    )
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(error=RuntimeError("Gemini upstream down")),
    )
    client = make_test_client(tavily_service=failing_tavily, gemini_service=gemini_service)

    mismatch = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "numerology_instagram",
            "topic": "Property investment basics",
            "language": "English",
        },
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error_code"] == "business_channel_mismatch"

    tavily_fail = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "Property investment basics",
            "language": "English",
        },
    )
    assert tavily_fail.status_code == 502
    assert tavily_fail.json()["service"] == "tavily"

    gemini_fail = client.post(
        "/campaigns/ideas",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_youtube",
            "language": "Hindi",
        },
    )
    assert gemini_fail.status_code == 502
    assert gemini_fail.json()["service"] == "gemini"

    # Failed research must not persist partial campaign rows
    assert client.get("/campaigns").json()["total"] == 0
