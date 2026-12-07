"""Stage 3 tests for LanguageAdapter, InstagramContentAgent, and POST /content/generate."""

from app.agents.instagram_content_agent import (
    InstagramContentAgent,
    _GeminiCarouselOutput,
    _GeminiReelOutput,
    _GeminiStaticOutput,
    _GeminiStoryOutput,
)
from app.agents.language_adapter import LanguageAdapter
from app.agents.research_agent import _GeminiResearchSynthesis
from app.businesses import get_business_profile
from app.channels import get_channel_profile
from app.config import Settings
from app.repositories import ContentRepository
from app.schemas.content import (
    InstagramCarouselSlide,
    InstagramReelScene,
    InstagramStoryFrame,
)
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def _sample_reel_gemini_english() -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook="3 legal checks every Indian homebuyer should verify first",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Start with RERA registration verification on your state portal.",
                on_screen_text="1. Verify State RERA ID",
                visual_direction="Host pointing to RERA checklist graphic",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Confirm title chain and approved layout [COMPANY CONFIRMATION REQUIRED: project specifics].",
                on_screen_text="2. Title Deed & Approvals",
                visual_direction="Clean document verification animation",
            ),
        ],
        caption="Before booking any residential property in India, review these general legal checks. For project-specific approvals or pricing: [COMPANY CONFIRMATION REQUIRED: verified brochure details].",
        cta="Save this Reel and DM for general homebuyer education.",
        hashtags=["#RealEstateIndia", "#RERA", "#HomeBuyingChecklist"],
        visual_prompts=["Modern Indian apartment exterior with clean checklist overlay"],
        thumbnail_concept="Bold text: 3 Legal Checks Before Booking",
        claims_requiring_verification=[
            "[COMPANY CONFIRMATION REQUIRED: specific project RERA registration number and pricing]"
        ],
    )


def _sample_carousel_gemini_hindi() -> _GeminiCarouselOutput:
    return _GeminiCarouselOutput(
        cover_headline="पारंपरिक अंकशास्त्र (Numerology) में मूलांक की समझ",
        slides=[
            InstagramCarouselSlide(
                slide_number=1,
                headline="अंकशास्त्र क्या है?",
                body_text="अंकशास्त्र एक पारंपरिक और प्रतीकात्मक विश्वास प्रणाली है, न कि वैज्ञानिक तथ्य।",
                visual_direction="Minimalist gold-and-navy mandala typography card",
            ),
            InstagramCarouselSlide(
                slide_number=2,
                headline="मूलांक की भूमिका",
                body_text="पारंपरिक दृष्टिकोण में जन्म तिथि से जुड़ा मूलांक व्यक्तित्व के प्रतीकात्मक पहलुओं को दर्शाता है।",
                visual_direction="Clean number 1-9 symbolic wheel graphic",
            ),
            InstagramCarouselSlide(
                slide_number=3,
                headline="महत्वपूर्ण स्पष्टता",
                body_text="यह मार्गदर्शन किसी भी वित्तीय, स्वास्थ्य या जीवन परिणाम की गारंटी नहीं देता।",
                visual_direction="Soft disclaimer card with Megha Maurya branding",
            ),
        ],
        caption="पारंपरिक अंकशास्त्र और संख्याओं के प्रतीकात्मक अर्थ को समझें। परामर्श शुल्क या समय के लिए: [COMPANY CONFIRMATION REQUIRED: approved consultation fee & slot details].",
        cta="यदि आप पारंपरिक अंकशास्त्र के बारे में जानना चाहते हैं तो DM करें।",
        hashtags=["#NumerologyIndia", "#अंकशास्त्र", "#MeghaMaurya"],
        visual_prompts=["Serene Indian spiritual typography slide deck"],
        thumbnail_concept="मूलांक और पारंपरिक अंकशास्त्र",
        claims_requiring_verification=[
            "[COMPANY CONFIRMATION REQUIRED: consultation fee and booking process]"
        ],
    )


def _sample_story_gemini_hindi() -> _GeminiStoryOutput:
    return _GeminiStoryOutput(
        frames=[
            InstagramStoryFrame(
                frame_number=1,
                text_overlay="क्या आप पहली बार घर खरीदने से पहले रेरा (RERA) जांच के बारे में जानते हैं?",
                visual_direction="Warm vertical background with poll sticker space",
                sticker_or_poll_idea="Poll: हाँ, पूरी जानकारी है / और जानना है",
            ),
            InstagramStoryFrame(
                frame_number=2,
                text_overlay="संपत्ति के दाम और उपलब्धता हमेशा आधिकारिक दस्तावेजों से सत्यापित करें।",
                visual_direction="Checklist graphic card",
                sticker_or_poll_idea="Question sticker: आपका सवाल पूछें",
            ),
        ],
        interactive_engagement_idea="रेरा (RERA) जागरूकता पर 2-विकल्प वाला स्टोरी पोल चलाएं",
        cta="सामान्य होमबायर गाइड के लिए स्टोरी पर रिप्लाई करें।",
        visual_prompts=["Vertical Instagram story frames with RERA poll UI"],
        claims_requiring_verification=[
            "[COMPANY CONFIRMATION REQUIRED: project-specific RERA ID and price sheet]"
        ],
    )


def _sample_static_gemini_english() -> _GeminiStaticOutput:
    return _GeminiStaticOutput(
        headline="Traditional Numerology: Understanding Symbolic Number Meanings",
        post_copy="In traditional numerology beliefs, numbers are studied as symbolic patterns rather than scientifically proven predictions.",
        visual_composition="Calm cream backdrop with geometric number grid and brand footer",
        caption="An educational overview of traditional numerology perspectives by Megha Maurya - Numerology & Astro.",
        cta="Comment your questions for general educational posts.",
        hashtags=["#NumerologyEducation", "#TraditionalBeliefs"],
        visual_prompts=["Minimal editorial static card featuring numbers 1 to 9"],
        claims_requiring_verification=[
            "[COMPANY CONFIRMATION REQUIRED: verified course schedule and practitioner credentials]"
        ],
    )


def test_language_adapter_validates_nested_fields_for_hindi() -> None:
    adapter = LanguageAdapter()

    valid_hindi = adapter.validate_nested_content(
        language="Hindi",
        content_fields={
            "hook": "रेरा (RERA) जांच क्यों जरूरी है?",
            "main_body": "संपत्ति खरीदने से पहले टाइटल डीड जांचें।",
            "caption_or_description": "भारतीय घर खरीदारों के लिए सामान्य गाइड।",
            "cta": "अधिक जानकारी के लिए सहेजें।",
            "format_payload": {
                "format_type": "Reels",
                "scenes": [
                    {
                        "scene_number": 1,
                        "voiceover": "सबसे पहले राज्य रेरा पोर्टल पर प्रोजेक्ट की जांच करें।",
                        "on_screen_text": "1. रेरा (RERA) जांच",
                        "visual_direction": "Host reviewing checklist",
                    }
                ],
                "hashtags": ["#RealEstateIndia"],
            },
        },
    )
    assert valid_hindi.is_valid is True
    assert valid_hindi.missing_devanagari_paths == []

    # Top-level hook is Hindi, but nested scene voiceover/on_screen_text slipped into English
    broken_nested = adapter.validate_nested_content(
        language="Hindi",
        content_fields={
            "hook": "रेरा जांच क्यों जरूरी है?",
            "main_body": "संपत्ति खरीदने से पहले जांचें।",
            "caption_or_description": "सामान्य जानकारी।",
            "cta": "सहेजें।",
            "format_payload": {
                "format_type": "Reels",
                "scenes": [
                    {
                        "scene_number": 1,
                        "voiceover": "Always check the project RERA ID first.",
                        "on_screen_text": "Verify RERA ID",
                        "visual_direction": "Host pointing",
                    }
                ],
            },
        },
    )
    assert broken_nested.is_valid is False
    assert "format_payload.scenes[0].voiceover" in broken_nested.missing_devanagari_paths
    assert "format_payload.scenes[0].on_screen_text" in broken_nested.missing_devanagari_paths


def test_instagram_agent_rejects_english_nested_output_for_hindi_request(
    test_settings: Settings,
) -> None:
    # Return an English Reel payload for a Hindi request -> LanguageAdapter must catch it
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[_sample_reel_gemini_english()]),
    )
    agent = InstagramContentAgent(gemini_service=gemini)

    try:
        agent.generate(
            business=get_business_profile("real_estate"),
            channel=get_channel_profile("real_estate_instagram"),
            content_format="Reels",
            language="Hindi",
            topic="रेरा जांच",
        )
        raise AssertionError("Expected gemini_language_mismatch error")
    except Exception as exc:
        assert getattr(exc, "error_code", None) == "gemini_language_mismatch"


def test_all_four_instagram_formats_and_both_businesses_via_api(
    make_test_client,
    db_session,
    test_settings: Settings,
) -> None:
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                _sample_reel_gemini_english(),
                _sample_carousel_gemini_hindi(),
                _sample_story_gemini_hindi(),
                _sample_static_gemini_english(),
            ]
        ),
    )
    client = make_test_client(gemini_service=gemini_service)

    # 1. Real Estate Reels (English, standalone)
    r1 = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "3 legal checks before booking a flat in India",
            "objective": "Homebuyer education",
        },
    )
    assert r1.status_code == 201, r1.text
    d1 = r1.json()
    assert d1["content_format"] == "Reels"
    assert d1["source_references"] == []
    assert any("Standalone generation without Tavily research backing" in c for c in d1["claims_requiring_verification"])
    assert any("[COMPANY CONFIRMATION REQUIRED:" in c for c in d1["claims_requiring_verification"])
    assert d1["qc_status"] == "NOT_RUN"
    assert d1["approval_status"] == "draft"

    # 2. Numerology Carousel posts (Hindi, standalone)
    r2 = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "language": "Hindi",
            "content_format": "Carousel posts",
            "topic": "पारंपरिक अंकशास्त्र में मूलांक",
        },
    )
    assert r2.status_code == 201, r2.text
    d2 = r2.json()
    assert d2["content_format"] == "Carousel posts"
    assert len(d2["format_payload"]["slides"]) == 3
    assert any("Megha Maurya - Numerology & Astro" in c for c in d2["claims_requiring_verification"])

    # 3. Real Estate Stories (Hindi, standalone)
    r3 = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "Hindi",
            "content_format": "Stories",
            "topic": "रेरा जागरूकता स्टोरी",
        },
    )
    assert r3.status_code == 201, r3.text
    d3 = r3.json()
    assert d3["content_format"] == "Stories"
    assert d3["format_payload"]["interactive_engagement_idea"]

    # 4. Numerology Static posts (English, standalone)
    r4 = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "language": "English",
            "content_format": "Static posts",
            "topic": "Traditional numerology overview",
        },
    )
    assert r4.status_code == 201, r4.text
    d4 = r4.json()
    assert d4["content_format"] == "Static posts"
    assert d4["format_payload"]["headline"]

    # Confirm all 4 persisted cleanly in SQLite
    repo = ContentRepository(db_session)
    assert len(repo.list_content_packages()) == 4
    fetched = repo.get_content_package(d1["id"])
    assert fetched is not None
    assert fetched.id == d1["id"]


def test_research_backed_instagram_generation_preserves_sources(
    make_test_client,
    test_settings: Settings,
) -> None:
    research_synthesis = _GeminiResearchSynthesis(
        research_summary="RERA portals let buyers check approved real estate project records across India.",
        key_findings=["Check RERA registration before paying booking amount."],
        potential_content_angles=["3-step RERA verification Reel"],
        relevant_keywords=["RERA India", "homebuyer checks"],
        cited_source_urls=["https://example.com/india-real-estate-guide"],
        claims_requiring_company_verification=["Company project RERA registration ID"],
        research_limitations=["General regulatory overview only."],
    )
    tavily_service = TavilyService(settings=test_settings, client=FakeTavilyClient())
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[research_synthesis, _sample_reel_gemini_english()]),
    )
    client = make_test_client(tavily_service=tavily_service, gemini_service=gemini_service)

    res_resp = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "Important property checks in India",
            "language": "English",
        },
    )
    assert res_resp.status_code == 201
    res_data = res_resp.json()

    gen_resp = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "campaign_id": res_data["campaign_id"],
            "research_id": res_data["research_id"],
        },
    )
    assert gen_resp.status_code == 201, gen_resp.text
    pkg = gen_resp.json()
    assert pkg["campaign_id"] == res_data["campaign_id"]
    assert pkg["research_id"] == res_data["research_id"]
    assert pkg["research_ids"] == [res_data["research_id"]]
    assert len(pkg["source_references"]) == 1
    assert pkg["source_references"][0]["url"] == "https://example.com/india-real-estate-guide"
    assert not any("Standalone generation" in c for c in pkg["claims_requiring_verification"])


def test_stage3_routing_errors_and_malformed_gemini_responses(
    make_test_client,
    test_settings: Settings,
) -> None:
    research_synthesis = _GeminiResearchSynthesis(
        research_summary="RERA overview.",
        key_findings=["Check RERA."],
        potential_content_angles=["Reel angle"],
        relevant_keywords=["RERA"],
        cited_source_urls=["https://example.com/india-real-estate-guide"],
        claims_requiring_company_verification=[],
        research_limitations=[],
    )
    tavily_service = TavilyService(settings=test_settings, client=FakeTavilyClient())
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[research_synthesis, "{not valid json"]),
    )
    client = make_test_client(tavily_service=tavily_service, gemini_service=gemini_service)

    # Create a real_estate campaign + research first
    re_res = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "RERA verification",
            "language": "English",
        },
    ).json()

    # 1. Business/channel mismatch
    mismatch = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "numerology_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "Property checks",
        },
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error_code"] == "business_channel_mismatch"

    # 2. Cross-business campaign linkage rejected
    cross_campaign = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "language": "English",
            "content_format": "Reels",
            "campaign_id": re_res["campaign_id"],
        },
    )
    assert cross_campaign.status_code == 400
    assert cross_campaign.json()["error_code"] == "campaign_business_mismatch"

    # 3. Unsupported format on Instagram channel
    bad_format = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Long-form videos",
            "topic": "Property checks",
        },
    )
    assert bad_format.status_code == 400
    assert bad_format.json()["error_code"] == "unsupported_content_format"

    # 4. Unsupported Instagram format on YouTube channel returns 400
    bad_yt_format = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "language": "English",
            "content_format": "Reels",
            "topic": "Property checks",
        },
    )
    assert bad_yt_format.status_code == 400
    assert bad_yt_format.json()["error_code"] == "unsupported_content_format"

    # 5. Malformed Gemini JSON returns 502 safely
    malformed = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "Property checks",
        },
    )
    assert malformed.status_code == 502
    assert malformed.json()["service"] == "gemini"
    assert malformed.json()["error_code"] == "gemini_invalid_json"


def test_hinglish_generation_qc_and_devanagari_rejection(
    make_test_client,
    test_settings: Settings,
) -> None:
    from app.agents.quality_control_agent import _GeminiQCFinding, _GeminiQCReview

    hinglish_reel = _GeminiReelOutput(
        hook="Aaj hum baat karenge RERA verification ke 3 sabse zaroori steps ke baare mein",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=7,
                voiceover="Sabse pehle apne state RERA portal par project ki RERA ID zaroor check karein.",
                on_screen_text="1. RERA Portal Check Karein",
                visual_direction="Homebuyer checking state RERA portal on laptop",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=8,
                voiceover="Doosra step: Carpet area aur occupancy certificate OC verify kiye bina token mat dein.",
                on_screen_text="2. Carpet Area & OC Verify",
                visual_direction="Checklist graphic highlighting carpet area and OC",
            ),
        ],
        caption="Flat book karne se pehle ye 3 RERA checks har homebuyer ko karne chahiye. Real Game Changer by Dr. Amol Mourya.",
        cta="Is reel ko save karein aur apni family ke saath share karein.",
        hashtags=["#RealEstateIndia", "#RERA", "#HomebuyerGuide"],
        visual_prompts=["Clean modern Indian apartment architectural walkthrough"],
        thumbnail_concept="3 RERA Checks Har Buyer Ke Liye",
        claims_requiring_verification=["Confirm project-specific RERA documents with company team."],
    )
    qc_review = _GeminiQCReview(
        clarity_score=9,
        audience_relevance_score=9,
        hook_strength_score=8,
        structure_readability_score=9,
        brand_voice_score=9,
        cta_relevance_score=8,
        platform_suitability_score=9,
        claims_needing_verification=["Verify project-specific RERA filings."],
        findings=[
            _GeminiQCFinding(
                category="language",
                severity="INFO",
                status="PASS",
                affected_field="main_body",
                explanation="Roman-script Hinglish reads naturally and clearly for Indian homebuyers.",
                recommendation="Keep conversational Hinglish flow intact.",
            )
        ],
        actionable_feedback=["Strong educational Hinglish hook."],
    )
    devanagari_leak_reel = _GeminiReelOutput(
        hook="आज हम बात करेंगे RERA verification की",
        scenes=hinglish_reel.scenes,
        caption=hinglish_reel.caption,
        cta=hinglish_reel.cta,
        hashtags=hinglish_reel.hashtags,
        visual_prompts=hinglish_reel.visual_prompts,
        thumbnail_concept=hinglish_reel.thumbnail_concept,
        claims_requiring_verification=hinglish_reel.claims_requiring_verification,
    )

    fake_gemini_client = FakeGeminiClient(payloads=[hinglish_reel, qc_review, devanagari_leak_reel])
    gemini_service = GeminiService(settings=test_settings, client=fake_gemini_client)
    client = make_test_client(gemini_service=gemini_service)

    # 1. Generate Hinglish package using lowercase input -> normalized to "Hinglish"
    gen_res = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "hinglish",
            "content_format": "Reels",
            "topic": "3 RERA checks ghar book karne se pehle",
            "run_qc": False,
        },
    )
    assert gen_res.status_code == 201, gen_res.text
    pkg = gen_res.json()
    assert pkg["language"] == "Hinglish"
    assert "Roman/English alphabet" in fake_gemini_client.models.calls[0]["config"].system_instruction

    # 2. List/filter by case-insensitive language=hinglish returns package
    list_res = client.get("/content", params={"business_id": "real_estate", "language": "hinglish"})
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 1
    assert list_res.json()["packages"][0]["id"] == pkg["id"]

    # 3. QC evaluates Hinglish cleanly without mixed-script penalty
    qc_res = client.post(f"/content/{pkg['id']}/quality-check")
    assert qc_res.status_code == 200, qc_res.text
    qc_report = qc_res.json()["qc_results"]
    assert qc_report["deterministic_passed"] is True
    assert qc_report["overall_status"] in ("PASS", "WARNING")
    checks_by_name = {c["check_name"]: c for c in qc_report["checks"]}
    assert checks_by_name["language_consistency"]["status"] == "PASS"
    assert "language_mixed_script" not in checks_by_name

    # 4. Devanagari leak during Hinglish generation is caught safely with 502 gemini_language_mismatch
    leak_res = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "Hinglish",
            "content_format": "Reels",
            "topic": "3 RERA checks ghar book karne se pehle",
            "run_qc": False,
        },
    )
    assert leak_res.status_code == 502
    assert leak_res.json()["error_code"] == "gemini_language_mismatch"
