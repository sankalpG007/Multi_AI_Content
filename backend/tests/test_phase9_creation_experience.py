"""Phase 9 tests covering topic validation, enhanced language QC, 7 formats, and selective regeneration."""

import json

import pytest

from app.agents.instagram_content_agent import (
    _GeminiCarouselOutput,
    _GeminiReelOutput,
    _GeminiStaticOutput,
    _GeminiStoryOutput,
)
from app.agents.language_adapter import LanguageAdapter
from app.agents.quality_control_agent import QualityControlAgent
from app.agents.research_agent import _GeminiResearchSynthesis
from app.agents.section_regenerator import (
    _RegenTextOutput,
    _RegenTitlesOutput,
)
from app.agents.strategy_agent import _GeminiStrategyPayload
from app.agents.topic_validator import _GeminiTopicClassification
from app.agents.youtube_content_agent import (
    _GeminiYouTubeCommunityOutput,
    _GeminiYouTubeLongFormOutput,
    _GeminiYouTubeShortsOutput,
)
from app.businesses import get_business_profile
from app.channels import get_channel_profile
from app.config import Settings
from app.repositories import ContentRepository
from app.schemas.content import (
    InstagramCarouselSlide,
    InstagramReelScene,
    InstagramStoryFrame,
    YouTubeChapter,
    YouTubeScriptSection,
    YouTubeShortScene,
)
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def _sample_reel_en() -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook="3 RERA checks every Indian flat buyer should complete first",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Open your state RERA portal and match the registration number.",
                on_screen_text="1. Verify RERA ID",
                visual_direction="Hand scrolling RERA registration lookup screen",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=8,
                voiceover="Review carpet area and sanctioned plan [COMPANY CONFIRMATION REQUIRED: approved project plans].",
                on_screen_text="2. Sanctioned Plan",
                visual_direction="Split visual comparing carpet vs built-up area",
            ),
        ],
        caption="Check official RERA records before paying a booking token.",
        cta="Save this checklist for your next site visit.",
        hashtags=["#RealEstateIndia", "#RERA", "#HomebuyerGuide"],
        visual_prompts=["Clean checklist motion card over Indian residential building"],
        thumbnail_concept="3 RERA Checks Before Booking",
        claims_requiring_verification=["[COMPANY CONFIRMATION REQUIRED: project RERA number]"],
    )


def _sample_carousel_en() -> _GeminiCarouselOutput:
    return _GeminiCarouselOutput(
        cover_headline="5 Documents to Inspect Before Buying Residential Property",
        slides=[
            InstagramCarouselSlide(
                slide_number=1,
                headline="Title Deed Chain",
                body_text="Verify at least 30 years of clear ownership transfers.",
                visual_direction="Legal folder icon card",
            ),
            InstagramCarouselSlide(
                slide_number=2,
                headline="RERA Registration",
                body_text="Check timeline commitments on your state RERA website.",
                visual_direction="Official portal screenshot frame",
            ),
            InstagramCarouselSlide(
                slide_number=3,
                headline="Occupancy Certificate",
                body_text="Confirm civic compliance before final possession.",
                visual_direction="Checklist verification tick graphic",
            ),
        ],
        caption="A quick visual checklist for residential buyers across India.",
        cta="Share this carousel with a homebuyer.",
        hashtags=["#HomeBuyingIndia", "#PropertyChecklist"],
        visual_prompts=["Minimalist navy carousel slide deck"],
        thumbnail_concept="5 Homebuyer Document Checks",
        claims_requiring_verification=["Verify project OC/CC status with Real Game Changer by Dr. Amol Mourya."],
    )


def _sample_story_en() -> _GeminiStoryOutput:
    return _GeminiStoryOutput(
        frames=[
            InstagramStoryFrame(
                frame_number=1,
                text_overlay="Quick question: Do you know where to check state RERA records?",
                visual_direction="Warm gradient vertical story template",
                sticker_or_poll_idea="Poll: Yes / Show me how",
            ),
            InstagramStoryFrame(
                frame_number=2,
                text_overlay="Always compare RERA carpet area before reviewing brochures.",
                visual_direction="Bold highlighted text overlay",
                sticker_or_poll_idea=None,
            ),
        ],
        interactive_engagement_idea="Ask followers what document confuses them most when buying a home.",
        cta="Reply 'RERA' for educational guides.",
        visual_prompts=["Clean editorial vertical story layout"],
        claims_requiring_verification=["[COMPANY CONFIRMATION REQUIRED: brochure specifics]"],
    )


def _sample_static_en() -> _GeminiStaticOutput:
    return _GeminiStaticOutput(
        headline="Carpet Area vs Super Built-Up Area",
        post_copy="Understand usable living space vs common-area loading before comparing apartments.",
        visual_composition="Clean side-by-side floor plan comparison graphic",
        caption="Clarity on area measurement protects first-time buyers from brochure confusion.",
        cta="Bookmark this breakdown.",
        hashtags=["#CarpetArea", "#RealEstateEducation"],
        visual_prompts=["Isometric flat blueprint split comparison"],
        claims_requiring_verification=["[COMPANY CONFIRMATION REQUIRED: floor plan specs]"],
    )


def _sample_long_form_en() -> _GeminiYouTubeLongFormOutput:
    return _GeminiYouTubeLongFormOutput(
        title_options=[
            "5 Legal Checks Before Booking Any Flat in India",
            "How Indian Homebuyers Verify RERA & Title Documents",
            "Property Due Diligence Explained for First-Time Buyers",
        ],
        recommended_title="5 Legal Checks Before Booking Any Flat in India",
        hook="Before transferring a booking cheque, spend five minutes checking these legal records.",
        chapters=[
            YouTubeChapter(chapter_number=1, timestamp_hint="00:00", title="Introduction", key_points=["Why due diligence matters"]),
            YouTubeChapter(chapter_number=2, timestamp_hint="02:00", title="RERA Portal Verification", key_points=["Checking project timeline"]),
            YouTubeChapter(chapter_number=3, timestamp_hint="05:00", title="Title & Encumbrance", key_points=["Reading encumbrance certificates"]),
        ],
        structured_script=[
            YouTubeScriptSection(section="Hook", spoken_script="Before you sign a booking form, verify these five public records.", b_roll_or_visual_note="Studio talking head"),
            YouTubeScriptSection(section="RERA Check", spoken_script="Look up the project registration on your state RERA website.", b_roll_or_visual_note="Screen capture"),
            YouTubeScriptSection(section="Title Chain", spoken_script="Request a clean link document sequence for legal clarity.", b_roll_or_visual_note="Document close-up"),
            YouTubeScriptSection(section="Closing", spoken_script="Subscribe for more Pan-India real estate education.", b_roll_or_visual_note="End card overlay"),
        ],
        description="Complete educational walkthrough of legal property verification steps across India.",
        keywords=["rera verification india", "flat buying checklist", "homebuyer legal guide"],
        hashtags=["#RealEstateIndia", "#RERA"],
        cta="Subscribe for weekly buyer education.",
        thumbnail_concept="Host next to 5 green legal verification checkmarks",
        thumbnail_text="5 RERA CHECKS",
        visual_prompts=["Bright studio lighting with document B-roll"],
        claims_requiring_verification=["[COMPANY CONFIRMATION REQUIRED: project legal documents]"],
    )


def _sample_shorts_en() -> _GeminiYouTubeShortsOutput:
    return _GeminiYouTubeShortsOutput(
        hook_options=["Stop before paying your flat booking amount", "1 RERA check that saves lakhs of headaches"],
        short_hook="Stop before paying your flat booking amount",
        scenes=[
            YouTubeShortScene(scene_number=1, duration_seconds=7, spoken_line="Check whether the project RERA ID matches the developer entity.", on_screen_text="Match RERA Entity", visual_direction="Host straight to camera"),
            YouTubeShortScene(scene_number=2, duration_seconds=8, spoken_line="Verify approved plans rather than relying on sample visuals.", on_screen_text="Verify Sanctioned Plan", visual_direction="Graphic stamp"),
        ],
        caption_or_description="Quick YouTube Short checklist for homebuyer due diligence.",
        cta="Subscribe for short homebuyer lessons.",
        hashtags=["#Shorts", "#HomebuyingIndia"],
        keywords=["rera check", "home buying shorts"],
        visual_prompts=["Vertical studio shot"],
        thumbnail_concept="Bold text vertical cover: STOP BOOKING FIRST",
        claims_requiring_verification=["[COMPANY CONFIRMATION REQUIRED: project approvals]"],
    )


def _sample_community_en() -> _GeminiYouTubeCommunityOutput:
    return _GeminiYouTubeCommunityOutput(
        post_text="Thinking about buying residential property this year? Which document check feels hardest to verify?",
        engagement_question="Which due diligence step do you want covered next?",
        poll_concept="Topic request poll",
        poll_options=["RERA Portal Check", "Title Deed Basics", "Home Loan Sanction"],
        cta="Vote below and share your question.",
        visual_prompt="Minimalist poll banner card",
        claims_requiring_verification=["General community poll — no project promises made."],
    )


def test_topic_validation_relevant_cross_business_ambiguous_and_audited_override(
    make_test_client,
    test_settings: Settings,
) -> None:
    gemini_client = FakeGeminiClient(
        payloads=[
            _GeminiTopicClassification(
                classification="ambiguous",
                is_cross_business_mismatch=False,
                detected_other_business_id=None,
                reason="Vastu and goal setting spans both lifestyle and home spaces; specify residential buying relevance.",
                suggested_alternatives=[
                    "How homebuyers evaluate natural light, ventilation, and layout orientation",
                    "Checklist for comparing residential floor plans in Indian metro projects",
                ],
            ),
            _sample_reel_en(),
            _sample_reel_en(),
        ]
    )
    client = make_test_client(gemini_service=GeminiService(settings=test_settings, client=gemini_client))

    # 1. Cross-business misuse rejected clearly without mutating user topic
    cross_num = client.post(
        "/topics/validate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "topic": "3 RERA and stamp duty checks before buying a residential flat",
            "language": "English",
        },
    )
    assert cross_num.status_code == 200
    verdict_cross = cross_num.json()
    assert verdict_cross["classification"] == "unrelated"
    assert verdict_cross["is_cross_business_mismatch"] is True
    assert verdict_cross["detected_other_business_id"] == "real_estate"
    assert verdict_cross["can_proceed"] is False
    assert verdict_cross["topic"] == "3 RERA and stamp duty checks before buying a residential flat"
    assert len(verdict_cross["suggested_alternatives"]) >= 2

    # Reverse cross-business mismatch: birth number on real_estate
    cross_re = client.post(
        "/topics/validate",
        json={
            "business_id": "real_estate",
            "topic": "Traditional birth number Mulank 7 meanings in numerology",
            "language": "English",
        },
    )
    assert cross_re.status_code == 200
    assert cross_re.json()["is_cross_business_mismatch"] is True
    assert cross_re.json()["detected_other_business_id"] == "numerology"

    # 2. Blocked cross-business POST /content/generate without override
    blocked = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "RERA flat booking checklist",
        },
    )
    assert blocked.status_code == 400
    assert blocked.json()["error_code"] == "topic_business_mismatch"
    assert blocked.json()["details"]["is_cross_business_mismatch"] is True

    # 3. Override with blank reason rejected
    blank_override = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "RERA flat booking checklist",
            "topic_override_authorized": True,
            "topic_override_reason": "   ",
        },
    )
    assert blank_override.status_code == 400
    assert blank_override.json()["error_code"] == "missing_override_reason"

    # 4. Ambiguous topic validation with Gemini refinement (consumes payload[0])
    ambig = client.post(
        "/topics/validate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "Vastu and goal setting for new beginnings",
            "language": "English",
            "use_llm": True,
        },
    )
    assert ambig.status_code == 200
    assert ambig.json()["classification"] == "ambiguous"
    assert ambig.json()["can_proceed"] is True
    assert ambig.json()["requires_warning_confirmation"] is True
    assert ambig.json()["used_llm_classification"] is True
    assert ambig.json()["topic"] == "Vastu and goal setting for new beginnings"

    # 5. Ambiguous topic allowed to proceed with explicit audit warning (consumes payload[1])
    ambig_gen = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "Vastu and goal setting for new beginnings",
            "acknowledge_topic_warning": True,
        },
    )
    assert ambig_gen.status_code == 201
    assert any(
        "Ambiguous topic relevance warning" in c
        for c in ambig_gen.json()["claims_requiring_verification"]
    )

    # 6. Authorized override succeeds AND is audited (consumes payload[2])
    overridden = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "RERA flat booking checklist",
            "topic_override_authorized": True,
            "topic_override_reason": "Founder-approved educational crossover collaboration",
        },
    )
    assert overridden.status_code == 201
    assert any(
        "Audited topic override approved: Founder-approved educational crossover collaboration" in c
        for c in overridden.json()["claims_requiring_verification"]
    )


def test_all_seven_formats_with_strategy_and_research_provenance(
    make_test_client,
    test_settings: Settings,
) -> None:
    research_payload = _GeminiResearchSynthesis(
        research_summary="Buyers check RERA records and title deeds across India.",
        key_findings=["Verify RERA registration status."],
        potential_content_angles=["Checklist for homebuyers"],
        relevant_keywords=["RERA India", "Title check"],
        cited_source_urls=["https://example.com/india-real-estate-guide"],
        claims_requiring_company_verification=["Verify specific project approvals"],
        research_limitations=["General public regulatory overview only."],
    )
    strategy_payload = _GeminiStrategyPayload(
        suggested_campaign_themes=["Homebuyer Literacy"],
        suggested_target_audience="First-time residential buyers in India",
        campaign_objective="Educate flat buyers on due diligence",
        suggested_content_angles=["Checklist series"],
        recommended_formats=["Reels", "Long-form videos"],
        potential_cta="Save and share for buyer awareness",
        suggested_keywords=["RERA checklist"],
        compliance_notes=["Avoid unverified pricing."],
    )
    gemini_client = FakeGeminiClient(
        payloads=[
            research_payload,
            strategy_payload,
            _sample_reel_en(),
            _sample_carousel_en(),
            _sample_story_en(),
            _sample_static_en(),
            _sample_long_form_en(),
            _sample_shorts_en(),
            _sample_community_en(),
        ]
    )
    client = make_test_client(
        tavily_service=TavilyService(settings=test_settings, client=FakeTavilyClient()),
        gemini_service=GeminiService(settings=test_settings, client=gemini_client),
    )

    res_resp = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "5 RERA property checks in India",
            "language": "English",
        },
    )
    assert res_resp.status_code == 201
    research = res_resp.json()

    strat_resp = client.post(
        "/strategy",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "campaign_id": research["campaign_id"],
            "research_id": research["research_id"],
            "language": "English",
        },
    )
    assert strat_resp.status_code == 201
    strategy = strat_resp.json()

    # Strategy-backed Reels generation verifies target_audience, tone_style, strategy_id, and sources
    reel_resp = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "5 RERA property checks in India",
            "target_audience": "Salaried metro homebuyers",
            "tone_style": "Calm, structured educator",
            "campaign_id": research["campaign_id"],
            "research_id": research["research_id"],
            "strategy_id": strategy["strategy_id"],
        },
    )
    assert reel_resp.status_code == 201
    reel_pkg = reel_resp.json()
    assert reel_pkg["strategy_id"] == strategy["strategy_id"]
    assert reel_pkg["research_id"] == research["research_id"]
    assert len(reel_pkg["source_references"]) == 1

    # Verify prompt sent target_audience & tone_style
    prompt_sent = gemini_client.models.calls[2]["contents"]
    assert "Salaried metro homebuyers" in prompt_sent
    assert "Calm, structured educator" in prompt_sent

    # Remaining 6 formats in standalone mode
    for ch_id, fmt in (
        ("real_estate_instagram", "Carousel posts"),
        ("real_estate_instagram", "Stories"),
        ("real_estate_instagram", "Static posts"),
        ("real_estate_youtube", "Long-form videos"),
        ("real_estate_youtube", "YouTube Shorts"),
        ("real_estate_youtube", "Community posts"),
    ):
        resp = client.post(
            "/content/generate",
            json={
                "business_id": "real_estate",
                "channel_id": ch_id,
                "language": "English",
                "content_format": fmt,
                "topic": f"RERA homebuyer {fmt} guide",
            },
        )
        assert resp.status_code == 201, resp.text
        data = resp.json()
        assert data["content_format"] == fmt
        assert data["source_references"] == []
        assert any("Standalone generation" in c for c in data["claims_requiring_verification"])


def test_language_quality_nested_mixed_script_translated_brand_and_readability(
    db_session,
    test_settings: Settings,
) -> None:
    adapter = LanguageAdapter()

    # 1. Mixed English prose inside nested Hindi field caught cleanly
    hindi_mixed = adapter.validate_nested_content(
        language="Hindi",
        company_name="Megha Maurya - Numerology & Astro",
        content_fields={
            "hook": "अंकशास्त्र में मूलांक की पारंपरिक समझ",
            "main_body": "मूलांक एक पारंपरिक दृष्टिकोण है।",
            "caption_or_description": "मेघा मौर्य - अंकशास्त्र के साथ पारंपरिक जानकारी।",
            "cta": "अधिक जानकारी के लिए कमेंट करें।",
            "format_payload": {
                "format_type": "Carousel posts",
                "cover_headline": "मूलांक की समझ",
                "slides": [
                    {
                        "slide_number": 1,
                        "headline": "परिचय",
                        "body_text": "यह एक पारंपरिक प्रणाली है।",
                        "visual_direction": "Card",
                    },
                    {
                        "slide_number": 2,
                        "headline": "सावधानियां",
                        "body_text": "अंकशास्त्र: Always remember numerology is strictly a traditional belief and never guarantees financial returns or career success.",
                        "visual_direction": "Card",
                    },
                ],
                "caption": "मेघा मौर्य - अंकशास्त्र पर आधारित पारंपरिक विवरण।",
                "cta": "कमेंट करें।",
            },
        },
    )
    assert "format_payload.slides[1].body_text" in hindi_mixed.mixed_language_paths
    assert "caption_or_description" in hindi_mixed.translated_brand_name_paths

    # 2. QC Agent surfaces mixed script & translated brand as WARNING checks on a saved Hindi package
    repo = ContentRepository(db_session)
    pkg = repo.create_content_package(
        business_id="numerology",
        channel_id="numerology_instagram",
        platform="instagram",
        content_format="Carousel posts",
        language="Hindi",
        topic="मूलांक की पारंपरिक समझ",
        objective="Education",
        hook="अंकशास्त्र में मूलांक की पारंपरिक समझ",
        main_body="मूलांक एक पारंपरिक दृष्टिकोण है।",
        format_payload={
            "format_type": "Carousel posts",
            "cover_headline": "मूलांक की समझ",
            "slides": [
                {
                    "slide_number": 1,
                    "headline": "परिचय",
                    "body_text": "अंकशास्त्र एक पारंपरिक प्रतीकात्मक प्रणाली है।",
                    "visual_direction": "Card 1",
                },
                {
                    "slide_number": 2,
                    "headline": "संदर्भ",
                    "body_text": "अंकशास्त्र: Always remember this traditional belief never guarantees future wealth career love or health outcomes for anyone.",
                    "visual_direction": "Card 2",
                },
            ],
            "caption": "मेघा मौर्य - अंकशास्त्र के अनुसार पारंपरिक विश्लेषण।",
            "cta": "कमेंट में बताएं।",
            "hashtags": ["#अंकशास्त्र"],
        },
        caption_or_description="मेघा मौर्य - अंकशास्त्र के अनुसार पारंपरिक विश्लेषण।",
        cta="कमेंट में बताएं।",
        hashtags_or_keywords=["#अंकशास्त्र"],
        visual_prompts=["Card backdrop"],
        claims_requiring_verification=["Confirm course details."],
    )
    qc = QualityControlAgent(gemini_service=GeminiService(settings=test_settings, client=FakeGeminiClient()))
    report = qc.evaluate(
        package=pkg,
        business=get_business_profile("numerology"),
        channel=get_channel_profile("numerology_instagram"),
    )
    check_names = {c.check_name for c in report.checks}
    assert "language_mixed_script" in check_names
    assert "brand_name_preservation" in check_names
    assert report.overall_status in ("WARNING", "FAIL")


def test_selective_regeneration_ownership_version_reset_and_locks(
    make_test_client,
    test_settings: Settings,
) -> None:
    gemini_client = FakeGeminiClient(
        payloads=[
            _sample_long_form_en(),
            _RegenTextOutput(text="Stop! Check these 5 RERA records before booking your flat."),
            _RegenTitlesOutput(
                new_title_option="RERA Flat Buying Checklist Every Indian Buyer Needs",
                recommended_title="RERA Flat Buying Checklist Every Indian Buyer Needs",
            ),
            _RegenTextOutput(text="बुकिंग से पहले इन 5 जरूरी रेरा (RERA) दस्तावेजों की जांच जरूर करें।"),
            _RegenTextOutput(text="This English sentence mistakenly lacks Hindi Devanagari."),
        ]
    )
    client = make_test_client(
        tavily_service=TavilyService(settings=test_settings, client=FakeTavilyClient()),
        gemini_service=GeminiService(settings=test_settings, client=gemini_client),
    )

    gen = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "language": "English",
            "content_format": "Long-form videos",
            "topic": "5 RERA property checks in India",
        },
    )
    assert gen.status_code == 201
    pkg = gen.json()
    cid = pkg["id"]
    orig_cta = pkg["cta"]

    # Wrong business ownership blocked
    wrong_biz = client.post(
        f"/content/{cid}/regenerate-section",
        json={"business_id": "numerology", "section": "hook"},
    )
    assert wrong_biz.status_code == 400
    assert wrong_biz.json()["error_code"] == "business_channel_mismatch"

    # Regenerate hook -> preserves CTA/chapters, increments version to 2, resets QC & approval
    r_hook = client.post(
        f"/content/{cid}/regenerate-section",
        json={"business_id": "real_estate", "section": "hook", "instruction": "Make hook sharper"},
    )
    assert r_hook.status_code == 200
    v2 = r_hook.json()
    assert v2["version"] == 2
    assert v2["hook"] == "Stop! Check these 5 RERA records before booking your flat."
    assert v2["format_payload"]["hook"] == v2["hook"]
    assert v2["cta"] == orig_cta
    assert v2["qc_status"] == "NOT_RUN"
    assert v2["approval_status"] == "draft"

    # Generate another title option -> adds title, preserves existing titles, bumps version to 3
    r_title = client.post(
        f"/content/{cid}/regenerate-section",
        json={"section": "youtube_title_options"},
    )
    assert r_title.status_code == 200
    v3 = r_title.json()
    assert v3["version"] == 3
    assert "RERA Flat Buying Checklist Every Indian Buyer Needs" in v3["format_payload"]["title_options"]
    assert len(v3["format_payload"]["title_options"]) == 4

    # Translate CTA to Hindi -> Devanagari CTA succeeds, bumps version to 4
    r_hi = client.post(
        f"/content/{cid}/regenerate-section",
        json={"section": "cta", "target_language": "Hindi"},
    )
    assert r_hi.status_code == 200
    v4 = r_hi.json()
    assert v4["version"] == 4
    assert "रेरा" in v4["cta"]

    # Non-Devanagari Hindi regeneration safely rejected with 502 gemini_language_mismatch
    r_bad_hi = client.post(
        f"/content/{cid}/regenerate-section",
        json={"section": "cta", "target_language": "Hindi"},
    )
    assert r_bad_hi.status_code == 502
    assert r_bad_hi.json()["error_code"] == "gemini_language_mismatch"


def test_selective_regeneration_scene_and_lock_protection(
    make_test_client,
    test_settings: Settings,
) -> None:
    from app.agents.quality_control_agent import _GeminiQCFinding, _GeminiQCReview

    gemini_client = FakeGeminiClient(
        payloads=[
            _sample_reel_en(),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Inspect sanctioned floor plans and verify carpet area clearly.",
                on_screen_text="2. Inspect Floor Plan",
                visual_direction="Clear comparison overlay on apartment plan",
            ),
            _GeminiQCReview(
                clarity_score=9,
                audience_relevance_score=9,
                hook_strength_score=9,
                structure_readability_score=9,
                brand_voice_score=9,
                cta_relevance_score=9,
                platform_suitability_score=9,
                claims_needing_verification=[],
                findings=[
                    _GeminiQCFinding(
                        category="clarity",
                        severity="INFO",
                        status="PASS",
                        affected_field="scenes",
                        explanation="Clear educational Reel scenes.",
                        recommendation="No blocking issues.",
                    )
                ],
                actionable_feedback=[],
            ),
        ]
    )
    research_resp_needed = None
    client = make_test_client(
        tavily_service=TavilyService(settings=test_settings, client=FakeTavilyClient()),
        gemini_service=GeminiService(settings=test_settings, client=gemini_client),
    )

    gen = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "5 RERA property checks in India",
        },
    )
    assert gen.status_code == 201
    cid = gen.json()["id"]
    scene1_orig = gen.json()["format_payload"]["scenes"][0]

    # Improve only scene #2 -> scene #1 preserved, main_body rebuilt, version == 2
    r_scene = client.post(
        f"/content/{cid}/regenerate-section",
        json={"business_id": "real_estate", "section": "scene_or_item", "item_number": 2},
    )
    assert r_scene.status_code == 200
    v2 = r_scene.json()
    assert v2["version"] == 2
    assert v2["format_payload"]["scenes"][0] == scene1_orig
    assert "Inspect sanctioned floor plans" in v2["format_payload"]["scenes"][1]["voiceover"]
    assert "Inspect sanctioned floor plans" in v2["main_body"]

    # Run QC -> submit -> verify locked package returns 409 content_edit_locked
    qc = client.post(f"/content/{cid}/quality-check")
    assert qc.status_code == 200
    assert qc.json()["qc_status"] in ("PASS", "WARNING")
    sub = client.post(f"/content/{cid}/submit")
    assert sub.status_code == 200
    assert sub.json()["approval_status"] == "pending_review"

    locked = client.post(
        f"/content/{cid}/regenerate-section",
        json={"business_id": "real_estate", "section": "hook"},
    )
    assert locked.status_code == 409
    assert locked.json()["error_code"] == "content_edit_locked"
