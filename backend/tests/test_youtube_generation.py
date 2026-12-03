"""Stage 4 tests for YouTubeContentAgent and YouTube routing on POST /content/generate."""

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.research_agent import _GeminiResearchSynthesis
from app.agents.youtube_content_agent import (
    YouTubeContentAgent,
    _GeminiYouTubeCommunityOutput,
    _GeminiYouTubeLongFormOutput,
    _GeminiYouTubeShortsOutput,
)
from app.businesses import get_business_profile
from app.channels import get_channel_profile
from app.config import Settings
from app.repositories import ContentRepository
from app.schemas.content import (
    InstagramReelScene,
    YouTubeChapter,
    YouTubeScriptSection,
    YouTubeShortScene,
)
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def _sample_long_form_english() -> _GeminiYouTubeLongFormOutput:
    return _GeminiYouTubeLongFormOutput(
        title_options=[
            "5 Legal Checks Before Buying Property in India (RERA Guide)",
            "Homebuyer Checklist India: Avoid Costly Real Estate Mistakes",
            "How to Verify Residential Property Documents in India",
        ],
        recommended_title="5 Legal Checks Before Buying Property in India (RERA Guide)",
        hook="Before paying a booking token on any flat in India, inspect these five public records first.",
        chapters=[
            YouTubeChapter(
                chapter_number=1,
                timestamp_hint="00:00",
                title="Why Due Diligence Matters",
                key_points=["Protects buyer capital", "Separates verified facts from marketing"],
            ),
            YouTubeChapter(
                chapter_number=2,
                timestamp_hint="01:45",
                title="RERA & Title Chain Checks",
                key_points=["State RERA lookup", "30-year title verification"],
            ),
            YouTubeChapter(
                chapter_number=3,
                timestamp_hint="04:30",
                title="Summary & Next Steps",
                key_points=["Confirm project approvals directly", "Consult qualified legal counsel"],
            ),
        ],
        structured_script=[
            YouTubeScriptSection(
                section="Introduction",
                spoken_script="Welcome to Real Game Changer by Dr. Amol Mourya. Today we break down five general due-diligence checks for Indian homebuyers.",
                b_roll_or_visual_note="Host in studio with clean RERA checklist title card",
                on_screen_text="5 Legal Checks for Indian Homebuyers",
            ),
            YouTubeScriptSection(
                section="Main Section 1: State RERA Registration",
                spoken_script="First, visit your state RERA portal and verify the official registration ID, sanctioned layout, and completion timeline.",
                b_roll_or_visual_note="Screen recording mockup of state RERA search portal",
                on_screen_text="Check 1: State RERA Portal",
            ),
            YouTubeScriptSection(
                section="Examples and Explanations: Company vs General Claims",
                spoken_script="Always review project-specific pricing, availability, and RERA approvals from official documents: [COMPANY CONFIRMATION REQUIRED: verified project brochure and RERA number].",
                b_roll_or_visual_note="Split-screen checklist highlighting document verification",
                on_screen_text="Verify Official Documents",
            ),
            YouTubeScriptSection(
                section="Conclusion",
                spoken_script="Use this checklist on every site visit so you buy with clarity. Subscribe for more Pan-India property education.",
                b_roll_or_visual_note="Host closing shot with end-screen subscribe card",
                on_screen_text="Subscribe for Buyer Guides",
            ),
        ],
        description=(
            "Educational guide covering general legal checks for residential property buyers across India. "
            "Project-specific pricing and approvals: [COMPANY CONFIRMATION REQUIRED: approved company documents]."
        ),
        keywords=["RERA verification India", "home buying checklist India", "property legal checks"],
        hashtags=["#RealEstateIndia", "#RERA", "#HomeBuyingGuide"],
        cta="Subscribe and message our team for verified company project documents.",
        thumbnail_concept="Host pointing to a bold 5-item legal verification folder with clean high-contrast background.",
        thumbnail_text="5 LEGAL CHECKS",
        visual_prompts=["Clean studio frame of Indian homebuyer reviewing property legal folder"],
        claims_requiring_verification=[
            "[COMPANY CONFIRMATION REQUIRED: specific project RERA ID, pricing, and availability]"
        ],
    )


def _sample_shorts_hindi() -> _GeminiYouTubeShortsOutput:
    return _GeminiYouTubeShortsOutput(
        hook_options=[
            "क्या आपका मूलांक आपके स्वभाव के बारे में कुछ कहता है?",
            "अंकशास्त्र में मूलांक को पारंपरिक रूप से कैसे समझा जाता है?",
        ],
        short_hook="अंकशास्त्र में मूलांक को पारंपरिक रूप से कैसे समझा जाता है?",
        scenes=[
            YouTubeShortScene(
                scene_number=1,
                duration_seconds=8,
                spoken_line="पारंपरिक अंकशास्त्र (Numerology) में जन्म तिथि से मूलांक निकालकर प्रतीकात्मक अर्थ समझे जाते हैं।",
                on_screen_text="पारंपरिक अंकशास्त्र और मूलांक",
                visual_direction="Vertical graphic showing birth date calculation into digits 1-9",
            ),
            YouTubeShortScene(
                scene_number=2,
                duration_seconds=10,
                spoken_line="यह एक आध्यात्मिक और पारंपरिक दृष्टिकोण है, कोई वैज्ञानिक तथ्य या गारंटीड भविष्यवाणी नहीं।",
                on_screen_text="पारंपरिक मान्यता, वैज्ञानिक तथ्य नहीं",
                visual_direction="Calm gold typography disclaimer card with Megha Maurya - Numerology & Astro",
            ),
        ],
        caption_or_description=(
            "Megha Maurya - Numerology & Astro की ओर से पारंपरिक अंकशास्त्र का संक्षिप्त परिचय। "
            "परामर्श शुल्क और विवरण के लिए: [COMPANY CONFIRMATION REQUIRED: approved consultation fee]."
        ),
        cta="शैक्षिक अंकशास्त्र वीडियो के लिए चैनल को सब्सक्राइब करें।",
        hashtags=["#Shorts", "#अंकशास्त्र", "#NumerologyIndia"],
        keywords=["मूलांक", "अंकशास्त्र परिचय", "traditional numerology"],
        visual_prompts=["Vertical minimal mandala animation with digits 1 to 9"],
        thumbnail_concept="मूलांक की पारंपरिक समझ",
        claims_requiring_verification=[
            "[COMPANY CONFIRMATION REQUIRED: consultation fee and booking schedule]"
        ],
    )


def _sample_community_english() -> _GeminiYouTubeCommunityOutput:
    return _GeminiYouTubeCommunityOutput(
        post_text=(
            "In traditional numerology perspectives at Megha Maurya - Numerology & Astro, numbers are explored as symbolic tools for self-reflection rather than scientific proof or guaranteed outcomes."
        ),
        engagement_question="Which traditional numerology concept would you like us to explain in our next educational video?",
        poll_concept="Topic preference poll for upcoming educational YouTube video",
        poll_options=[
            "Basics of Mulank (Birth Number)",
            "Basics of Bhagyank (Life Path)",
            "Traditional Name Number Concepts",
        ],
        cta="Vote above and comment your questions below (no personal birth data required).",
        visual_prompt="Warm editorial banner showing symbolic numbers 1-9 on cream parchment",
        claims_requiring_verification=[
            "[COMPANY CONFIRMATION REQUIRED: approved workshop and consultation offerings]"
        ],
    )


def test_youtube_agent_rejects_english_output_for_hindi_request(
    test_settings: Settings,
) -> None:
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[_sample_long_form_english()]),
    )
    agent = YouTubeContentAgent(gemini_service=gemini)

    try:
        agent.generate(
            business=get_business_profile("real_estate"),
            channel=get_channel_profile("real_estate_youtube"),
            content_format="Long-form videos",
            language="Hindi",
            topic="भारत में संपत्ति खरीद की जांच",
        )
        raise AssertionError("Expected gemini_language_mismatch")
    except Exception as exc:
        assert getattr(exc, "error_code", None) == "gemini_language_mismatch"


def test_all_three_youtube_formats_and_both_businesses_via_api(
    make_test_client,
    db_session,
    test_settings: Settings,
) -> None:
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                _sample_long_form_english(),
                _sample_shorts_hindi(),
                _sample_community_english(),
            ]
        ),
    )
    client = make_test_client(gemini_service=gemini_service)

    # 1. Real Estate Long-form video (English, standalone)
    r1 = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "language": "English",
            "content_format": "Long-form videos",
            "topic": "Important checks before buying property in India",
            "objective": "Homebuyer awareness",
        },
    )
    assert r1.status_code == 201, r1.text
    d1 = r1.json()
    assert d1["platform"] == "youtube"
    assert d1["content_format"] == "Long-form videos"
    assert len(d1["format_payload"]["title_options"]) == 3
    assert d1["format_payload"]["recommended_title"]
    assert len(d1["format_payload"]["chapters"]) >= 3
    assert len(d1["format_payload"]["structured_script"]) >= 4
    assert d1["format_payload"]["thumbnail_text"] == "5 LEGAL CHECKS"
    assert d1["source_references"] == []
    assert any("Standalone generation" in c for c in d1["claims_requiring_verification"])

    # 2. Numerology YouTube Shorts (Hindi, standalone)
    r2 = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_youtube",
            "language": "Hindi",
            "content_format": "YouTube Shorts",
            "topic": "पारंपरिक अंकशास्त्र में मूलांक",
        },
    )
    assert r2.status_code == 201, r2.text
    d2 = r2.json()
    assert d2["content_format"] == "YouTube Shorts"
    assert len(d2["format_payload"]["hook_options"]) >= 2
    assert len(d2["format_payload"]["scenes"]) >= 2
    assert all(s["duration_seconds"] <= 60 for s in d2["format_payload"]["scenes"])
    assert any("Megha Maurya - Numerology & Astro" in c for c in d2["claims_requiring_verification"])

    # 3. Numerology Community post (English, standalone - no video script fields)
    r3 = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_youtube",
            "language": "English",
            "content_format": "Community posts",
            "topic": "Upcoming numerology education topics",
        },
    )
    assert r3.status_code == 201, r3.text
    d3 = r3.json()
    assert d3["content_format"] == "Community posts"
    assert d3["format_payload"]["engagement_question"]
    assert len(d3["format_payload"]["poll_options"]) == 3
    assert "chapters" not in d3["format_payload"]
    assert "structured_script" not in d3["format_payload"]
    assert "scenes" not in d3["format_payload"]

    # Persistence check
    repo = ContentRepository(db_session)
    assert len(repo.list_content_packages()) == 3
    assert len(repo.list_content_packages(business_id="real_estate")) == 1
    assert len(repo.list_content_packages(business_id="numerology")) == 2


def test_youtube_research_backed_mismatch_malformed_and_instagram_regression(
    make_test_client,
    test_settings: Settings,
) -> None:
    research_synthesis = _GeminiResearchSynthesis(
        research_summary="Pan-India residential buyers verify RERA ID and title deed before booking.",
        key_findings=["State RERA portals publish project registrations."],
        potential_content_angles=["5 legal checks walkthrough video"],
        relevant_keywords=["RERA India", "property legal check"],
        cited_source_urls=["https://example.com/india-real-estate-guide"],
        claims_requiring_company_verification=["Company project RERA registration ID"],
        research_limitations=["General regulatory overview only."],
    )
    ig_reel = _GeminiReelOutput(
        hook="3 RERA checks in 30 seconds",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=5,
                voiceover="Check RERA registration before paying.",
                on_screen_text="1. RERA ID",
                visual_direction="Host pointing to checklist",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=5,
                voiceover="Verify title documents.",
                on_screen_text="2. Title Deed",
                visual_direction="Document visual",
            ),
        ],
        caption="Quick RERA awareness Reel.",
        cta="Save for later.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Modern apartment reel frame"],
        thumbnail_concept="3 RERA Checks",
        claims_requiring_verification=[],
    )

    tavily_service = TavilyService(settings=test_settings, client=FakeTavilyClient())
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                research_synthesis,
                _sample_long_form_english(),
                ig_reel,
                "invalid json payload",
            ]
        ),
    )
    client = make_test_client(tavily_service=tavily_service, gemini_service=gemini_service)

    # Create real_estate research on YouTube channel
    res_resp = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "topic": "Important legal checks before buying property in India",
            "language": "English",
        },
    )
    assert res_resp.status_code == 201
    res_data = res_resp.json()

    # Research-backed YouTube Long-form generation preserves Tavily sources
    yt_resp = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "language": "English",
            "content_format": "Long-form videos",
            "campaign_id": res_data["campaign_id"],
            "research_id": res_data["research_id"],
        },
    )
    assert yt_resp.status_code == 201, yt_resp.text
    yt_pkg = yt_resp.json()
    assert yt_pkg["research_id"] == res_data["research_id"]
    assert len(yt_pkg["source_references"]) == 1
    assert yt_pkg["source_references"][0]["url"] == "https://example.com/india-real-estate-guide"
    assert not any("Standalone generation" in c for c in yt_pkg["claims_requiring_verification"])

    # Instagram regression still works cleanly
    ig_resp = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "3 RERA checks",
        },
    )
    assert ig_resp.status_code == 201
    assert ig_resp.json()["platform"] == "instagram"

    # Business/channel mismatch rejected
    mismatch = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "numerology_youtube",
            "language": "English",
            "content_format": "Long-form videos",
            "topic": "Property checks",
        },
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error_code"] == "business_channel_mismatch"

    # Malformed Gemini JSON handled safely
    malformed = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_youtube",
            "language": "English",
            "content_format": "Community posts",
            "topic": "Numerology Q&A",
        },
    )
    assert malformed.status_code == 502
    assert malformed.json()["error_code"] == "gemini_invalid_json"
