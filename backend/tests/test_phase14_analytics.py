"""Phase 14 Stage A tests: Analytics & Performance Tracking + Strategy Winning-Insights Loop."""

from typing import Any, List

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.research_agent import _GeminiResearchSynthesis
from app.agents.strategy_agent import _GeminiStrategyPayload
from app.agents.youtube_content_agent import _GeminiYouTubeLongFormOutput
from app.config import Settings
from app.schemas.content import (
    InstagramReelScene,
    YouTubeChapter,
    YouTubeScriptSection,
)
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def _sample_re_reel() -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook="Check RERA before paying a flat booking token",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Verify official state RERA portal records first.",
                on_screen_text="1. State Portal",
                visual_direction="Homebuyer checklist visual",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Compare carpet area and project timelines.",
                on_screen_text="2. Carpet Area",
                visual_direction="Floor plan comparison",
            ),
        ],
        caption="Educational homebuyer guide for Real Game Changer by Dr. Amol Mourya.",
        cta="Save this reel before visiting any project.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Modern Pune residential facade"],
        thumbnail_concept="Minimal slate buyer brief",
        claims_requiring_verification=["Confirm site details."],
    )


def _sample_re_youtube() -> _GeminiYouTubeLongFormOutput:
    return _GeminiYouTubeLongFormOutput(
        title_options=[
            "Complete Maharashtra Stamp Duty Guide",
            "How Stamp Duty Works for Homebuyers",
            "Closing Costs Explained for First-Time Buyers",
        ],
        recommended_title="Complete Maharashtra Stamp Duty Guide",
        hook="Know every closing cost before signing your agreement.",
        chapters=[
            YouTubeChapter(
                chapter_number=1,
                timestamp_hint="00:00",
                title="Stamp Duty Overview",
                key_points=["Registration basics", "Budget planning"],
            ),
            YouTubeChapter(
                chapter_number=2,
                timestamp_hint="02:30",
                title="Document Preparation",
                key_points=["Sale agreement", "Identity verification"],
            ),
            YouTubeChapter(
                chapter_number=3,
                timestamp_hint="05:00",
                title="Portal Payment Steps",
                key_points=["Official e-registration", "Receipt storage"],
            ),
        ],
        structured_script=[
            YouTubeScriptSection(
                section="Hook & Intro",
                spoken_script="Understanding registration and stamp duty protects your homebuying budget.",
                b_roll_or_visual_note="Clean studio walkthrough",
                on_screen_text="Budget Checklist",
            ),
            YouTubeScriptSection(
                section="Core Concepts",
                spoken_script="Review state calculation rules carefully before signing.",
                b_roll_or_visual_note="Graphic breakdown card",
                on_screen_text="State Rules",
            ),
            YouTubeScriptSection(
                section="Documents Needed",
                spoken_script="Keep identity and title paperwork verified ahead of time.",
                b_roll_or_visual_note="Document folder closeup",
                on_screen_text="Paperwork Prep",
            ),
            YouTubeScriptSection(
                section="Closing Summary",
                spoken_script="Always confirm official rates directly with your legal advisor.",
                b_roll_or_visual_note="Presenter direct to camera",
                on_screen_text="Final Check",
            ),
        ],
        description="Educational property finance breakdown for Real Game Changer by Dr. Amol Mourya.",
        keywords=["stamp duty india", "homebuying checklist", "property registration"],
        hashtags=["#RealEstateIndia"],
        cta="Subscribe for clear homebuyer walkthroughs.",
        visual_prompts=["Modern studio desk with legal checklist binder"],
        thumbnail_concept="Clean white typography card",
        thumbnail_text="STAMP DUTY GUIDE",
        claims_requiring_verification=["Confirm current state rates."],
    )


def _sample_num_reel() -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook="Traditional Mulank 7 insights in Indian numerology",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="In traditional symbolic numerology, number 7 represents reflection.",
                on_screen_text="Traditional View",
                visual_direction="Warm minimalist brass card",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Explore traditional symbolic perspectives with Megha Maurya - Numerology & Astro.",
                on_screen_text="Symbolic Study",
                visual_direction="Studio table aesthetic",
            ),
        ],
        caption="Traditional numerology reflection.",
        cta="Save for study.",
        hashtags=["#Numerology", "#Mulank7"],
        visual_prompts=["Brass compass on slate"],
        thumbnail_concept="Number 7 editorial card",
        claims_requiring_verification=["Educational framing note."],
    )


def _sample_research(topic: str) -> _GeminiResearchSynthesis:
    return _GeminiResearchSynthesis(
        search_query=f"{topic} India guide",
        research_summary="Educational overview grounded in verified articles.",
        key_findings=["Verified buyers inspect public portal records first."],
        potential_content_angles=["Step-by-step checklist walkthrough"],
        relevant_keywords=["buyer checklist", "due diligence"],
        claims_requiring_company_verification=["Verify project-specific terms."],
        research_limitations=["General educational overview only."],
    )


def _sample_strategy(objective: str) -> _GeminiStrategyPayload:
    return _GeminiStrategyPayload(
        suggested_campaign_themes=["Winning Buyer Trust Series"],
        suggested_target_audience="First-time residential flat buyers in India",
        campaign_objective=objective,
        suggested_content_angles=["Actionable RERA & legal due diligence Reels building on top engagement"],
        recommended_formats=["Reels"],
        potential_cta="Save this guide before your next site visit.",
        suggested_keywords=["RERA verification", "homebuyer checklist"],
        compliance_notes=["Avoid unverified pricing or return promises."],
    )


def test_analytics_metrics_upsert_overview_and_business_isolation(
    make_test_client,
    test_settings: Settings,
) -> None:
    fake_gemini = FakeGeminiClient(
        payloads=[
            _sample_re_reel(),
            _sample_re_youtube(),
            _sample_num_reel(),
        ]
    )
    client = make_test_client(gemini_service=GeminiService(settings=test_settings, client=fake_gemini))

    re_ig = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune 5 RERA verification checks",
        },
    ).json()
    re_yt = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "content_format": "Long-form videos",
            "language": "English",
            "topic": "Maharashtra stamp duty homebuyer guide",
        },
    ).json()
    num_ig = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Traditional Mulank 7 symbolism overview",
        },
    ).json()

    # Validation & isolation errors
    assert (
        client.post(
            "/analytics/metrics",
            json={
                "content_id": "missing-id",
                "business_id": "real_estate",
                "channel_id": "real_estate_instagram",
                "views": 100,
            },
        ).status_code
        == 404
    )
    assert (
        client.post(
            "/analytics/metrics",
            json={
                "content_id": re_ig["id"],
                "business_id": "numerology",
                "channel_id": "numerology_instagram",
                "views": 100,
            },
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/analytics/metrics",
            json={
                "content_id": re_ig["id"],
                "business_id": "real_estate",
                "channel_id": "real_estate_instagram",
                "views": -5,
            },
        ).status_code
        == 422
    )

    # Record Instagram Reels metric: (120 + 18 + 45 + 17) / max(2000, 2500, 1) * 100 = 8.0%
    m_re_ig = client.post(
        "/analytics/metrics",
        json={
            "content_id": re_ig["id"],
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "views": 2000,
            "reach": 2500,
            "likes": 120,
            "comments": 18,
            "saves": 45,
            "shares": 17,
            "performance_note": "High saves from Pune homebuyers",
        },
    )
    assert m_re_ig.status_code == 201
    re_ig_data = m_re_ig.json()
    assert re_ig_data["engagement_rate"] == 8.0
    assert re_ig_data["topic"] == "Pune 5 RERA verification checks"

    # Upsert same content_id updates values without creating duplicate row
    m_re_ig_updated = client.post(
        "/analytics/metrics",
        json={
            "content_id": re_ig["id"],
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "views": 4000,
            "reach": 5000,
            "likes": 250,
            "comments": 30,
            "saves": 90,
            "shares": 30,
        },
    )
    assert m_re_ig_updated.status_code == 201
    assert m_re_ig_updated.json()["id"] == re_ig_data["id"]
    assert m_re_ig_updated.json()["engagement_rate"] == 8.0

    # Record YouTube metric for real_estate + Instagram metric for numerology
    m_re_yt = client.post(
        "/analytics/metrics",
        json={
            "content_id": re_yt["id"],
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "views": 1000,
            "likes": 40,
            "comments": 5,
            "shares": 5,
            "watch_time_minutes": 420.5,
            "avg_view_duration_seconds": 185.0,
        },
    )
    assert m_re_yt.status_code == 201
    assert m_re_yt.json()["engagement_rate"] == 5.0

    m_num = client.post(
        "/analytics/metrics",
        json={
            "content_id": num_ig["id"],
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "views": 1200,
            "reach": 1500,
            "likes": 90,
            "comments": 15,
            "saves": 30,
            "shares": 15,
        },
    )
    assert m_num.status_code == 201
    assert m_num.json()["engagement_rate"] == 10.0

    # Business-isolated overview for real_estate
    re_overview = client.get("/analytics/overview?business_id=real_estate")
    assert re_overview.status_code == 200
    ov = re_overview.json()
    assert ov["business_id"] == "real_estate"
    assert ov["total_posts_tracked"] == 2
    assert ov["total_views"] == 5000
    assert ov["total_reach"] == 5000
    assert ov["total_engagements"] == 450
    assert ov["avg_engagement_rate"] == 6.5
    assert [c["channel_id"] for c in ov["channel_breakdown"]] == [
        "real_estate_instagram",
        "real_estate_youtube",
    ]
    assert ov["top_performing_posts"][0]["topic"] == "Pune 5 RERA verification checks"
    assert ov["winning_formats"][0]["content_format"] == "Reels"
    assert "numerology" not in ov["strategy_feedback_summary"].lower()

    # Numerology overview never mixes Real Estate posts
    num_overview = client.get("/analytics/overview?business_id=numerology").json()
    assert num_overview["total_posts_tracked"] == 1
    assert num_overview["top_performing_posts"][0]["topic"] == "Traditional Mulank 7 symbolism overview"

    # Cross-business DELETE blocked with 404; owner DELETE succeeds
    assert client.delete(f"/analytics/metrics/{m_num.json()['id']}?business_id=real_estate").status_code == 404
    assert client.delete(f"/analytics/metrics/{m_num.json()['id']}?business_id=numerology").status_code == 200
    assert client.get("/analytics/metrics?business_id=numerology").json()["total"] == 0


def test_strategy_agent_injects_business_isolated_winning_insights(
    make_test_client,
    test_settings: Settings,
) -> None:
    payloads: List[Any] = [
        _sample_re_reel(),
        _sample_research("Pune RERA compliance checklist"),
        _sample_strategy("Educate homebuyers building on winning RERA reel"),
        _sample_research("Traditional Mulank 7 insights"),
        _sample_strategy("Educate traditional numerology audience"),
    ]
    fake_gemini = FakeGeminiClient(payloads=payloads)
    fake_tavily = FakeTavilyClient()
    client = make_test_client(
        tavily_service=TavilyService(settings=test_settings, client=fake_tavily),
        gemini_service=GeminiService(settings=test_settings, client=fake_gemini),
    )

    # 1. Create & record high-performing Real Estate post
    re_pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune 5 RERA verification checks",
        },
    ).json()
    assert (
        client.post(
            "/analytics/metrics",
            json={
                "content_id": re_pkg["id"],
                "business_id": "real_estate",
                "channel_id": "real_estate_instagram",
                "views": 5000,
                "reach": 6000,
                "likes": 400,
                "comments": 50,
                "saves": 120,
                "shares": 30,
            },
        ).status_code
        == 201
    )

    # 2. Run Research + Strategy for real_estate -> StrategyAgent prompt receives winning insight
    re_res = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "Pune RERA compliance checklist",
            "language": "English",
        },
    ).json()
    re_strat = client.post(
        "/strategy",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "campaign_id": re_res["campaign_id"],
            "research_id": re_res["research_id"],
            "language": "English",
        },
    )
    assert re_strat.status_code == 201

    # Call index: 0=content_gen, 1=re_research, 2=re_strategy
    re_strategy_prompt = fake_gemini.models.calls[2]["contents"]
    assert "HISTORICAL PERFORMANCE & WINNING TOPICS" in re_strategy_prompt
    assert "Pune 5 RERA verification checks" in re_strategy_prompt
    assert "10.00%" in re_strategy_prompt

    # 3. Run Research + Strategy for numerology -> ZERO Real Estate metrics leak into Numerology prompt
    num_res = client.post(
        "/research",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "topic": "Traditional Mulank 7 insights",
            "language": "English",
        },
    ).json()
    num_strat = client.post(
        "/strategy",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "campaign_id": num_res["campaign_id"],
            "research_id": num_res["research_id"],
            "language": "English",
        },
    )
    assert num_strat.status_code == 201

    # Call index: 3=num_research, 4=num_strategy
    num_strategy_prompt = fake_gemini.models.calls[4]["contents"]
    assert "HISTORICAL PERFORMANCE & WINNING TOPICS" not in num_strategy_prompt
    assert "Pune 5 RERA verification checks" not in num_strategy_prompt
