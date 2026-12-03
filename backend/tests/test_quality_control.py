"""Stage 5 tests for QualityControlAgent and POST /content/{content_id}/quality-check."""

import pytest

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.quality_control_agent import (
    QualityControlAgent,
    _GeminiQCFinding,
    _GeminiQCReview,
)
from app.agents.research_agent import _GeminiResearchSynthesis
from app.businesses import get_business_profile
from app.channels import get_channel_profile
from app.config import Settings
from app.repositories import ContentRepository
from app.schemas.content import ContentUpdateRequest, InstagramReelScene
from app.schemas.research import SourceReference
from app.services.exceptions import InvalidStateTransitionError
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def _sample_passing_qc_review() -> _GeminiQCReview:
    return _GeminiQCReview(
        clarity_score=9,
        audience_relevance_score=8,
        hook_strength_score=8,
        structure_readability_score=9,
        brand_voice_score=7,
        cta_relevance_score=8,
        platform_suitability_score=9,
        claims_needing_verification=["Confirm company brochure details prior to publishing."],
        findings=[
            _GeminiQCFinding(
                category="clarity",
                severity="INFO",
                status="PASS",
                affected_field="hook,main_body",
                explanation="Educational flow is clear and platform-appropriate.",
                recommendation="Keep opening hook concise during recording.",
            )
        ],
        actionable_feedback=["Ensure brand visual palette matches reviewed assets when finalized."],
    )


def _create_all_seven_format_packages(repo: ContentRepository):
    """Persist one valid package for each of the 7 Instagram & YouTube formats."""
    src = SourceReference(
        title="India RERA & Numerology Reference",
        url="https://example.com/reference",
        snippet="Educational overview reference.",
    )
    configs = [
        (
            "real_estate",
            "real_estate_instagram",
            "instagram",
            "Reels",
            "English",
            "Check RERA before buying property",
            {
                "format_type": "Reels",
                "hook": "Check RERA before buying property",
                "scenes": [
                    {
                        "scene_number": 1,
                        "duration_seconds": 6,
                        "voiceover": "Verify the state RERA registration portal.",
                        "on_screen_text": "Verify RERA ID",
                        "visual_direction": "Host reviewing checklist",
                    }
                ],
                "caption": "Educational property checklist.",
                "cta": "Save this post for reference.",
                "hashtags": ["#RealEstateIndia"],
            },
            None,
        ),
        (
            "real_estate",
            "real_estate_instagram",
            "instagram",
            "Carousel posts",
            "English",
            "Homebuyer Legal Checklist",
            {
                "format_type": "Carousel posts",
                "cover_headline": "Homebuyer Legal Checklist",
                "slides": [
                    {
                        "slide_number": 1,
                        "headline": "Title Deed",
                        "body_text": "Verify clear marketable title.",
                        "visual_direction": "Checklist card",
                    },
                    {
                        "slide_number": 2,
                        "headline": "RERA Portal",
                        "body_text": "Confirm project status online.",
                        "visual_direction": "Browser graphic",
                    },
                ],
                "caption": "Save these steps.",
                "cta": "DM for general checklists.",
                "hashtags": ["#RERA"],
            },
            None,
        ),
        (
            "real_estate",
            "real_estate_instagram",
            "instagram",
            "Stories",
            "Hindi",
            "क्या आप रेरा (RERA) जांच के बारे में जानते हैं?",
            {
                "format_type": "Stories",
                "frames": [
                    {
                        "frame_number": 1,
                        "text_overlay": "क्या आप रेरा (RERA) जांच के बारे में जानते हैं?",
                        "visual_direction": "Poll frame",
                        "sticker_or_poll_idea": "Poll: हाँ / नहीं",
                    }
                ],
                "interactive_engagement_idea": "रेरा जागरूकता पर स्टोरी पोल",
                "cta": "स्टोरी पर रिप्लाई करें।",
            },
            None,
        ),
        (
            "numerology",
            "numerology_instagram",
            "instagram",
            "Static posts",
            "English",
            "Traditional Numerology Overview",
            {
                "format_type": "Static posts",
                "headline": "Traditional Numerology Overview",
                "post_copy": "Traditional numerology explores symbolic number meanings rather than scientific proof.",
                "visual_composition": "Minimal typography card",
                "caption": "Educational overview from Megha Maurya - Numerology & Astro.",
                "cta": "Comment your questions.",
                "hashtags": ["#Numerology"],
            },
            None,
        ),
        (
            "real_estate",
            "real_estate_youtube",
            "youtube",
            "Long-form videos",
            "English",
            "5 Legal Checks Before Buying Property in India",
            {
                "format_type": "Long-form videos",
                "title_options": ["5 Legal Checks Before Buying Property in India"],
                "hook": "5 Legal Checks Before Buying Property in India",
                "chapters": [
                    {
                        "chapter_number": 1,
                        "timestamp_hint": "00:00",
                        "title": "Introduction",
                        "key_points": ["RERA basics"],
                    }
                ],
                "structured_script": [
                    {
                        "section": "Introduction",
                        "spoken_script": "Always verify RERA registration and title documents.",
                        "b_roll_or_visual_note": "Host in studio",
                    }
                ],
                "description": "Educational guide for Pan-India homebuyers.",
                "keywords": ["RERA India"],
                "cta": "Subscribe for buyer guides.",
                "thumbnail_concept": "Bold 5 Legal Checks thumbnail",
            },
            "Bold 5 Legal Checks thumbnail",
        ),
        (
            "numerology",
            "numerology_youtube",
            "youtube",
            "YouTube Shorts",
            "Hindi",
            "पारंपरिक अंकशास्त्र में मूलांक की समझ",
            {
                "format_type": "YouTube Shorts",
                "short_hook": "पारंपरिक अंकशास्त्र में मूलांक की समझ",
                "scenes": [
                    {
                        "scene_number": 1,
                        "duration_seconds": 10,
                        "spoken_line": "पारंपरिक अंकशास्त्र एक प्रतीकात्मक दृष्टिकोण है, वैज्ञानिक तथ्य नहीं।",
                        "on_screen_text": "पारंपरिक अंकशास्त्र",
                        "visual_direction": "Vertical wheel graphic",
                    }
                ],
                "caption_or_description": "अंकशास्त्र पर संक्षिप्त पारंपरिक परिचय।",
                "cta": "चैनल सब्सक्राइब करें।",
                "hashtags": ["#Shorts"],
            },
            "मूलांक परिचय",
        ),
        (
            "numerology",
            "numerology_youtube",
            "youtube",
            "Community posts",
            "English",
            "Which traditional numerology concept interests you most?",
            {
                "format_type": "Community posts",
                "post_text": "Traditional numerology studies symbolic patterns and spiritual perspectives.",
                "engagement_question": "Which traditional numerology concept interests you most?",
                "poll_options": ["Mulank basics", "Bhagyank basics"],
                "cta": "Vote below.",
            },
            None,
        ),
    ]

    packages = []
    for biz_id, ch_id, plat, fmt, lang, hook, payload, thumb in configs:
        pkg = repo.create_content_package(
            business_id=biz_id,
            channel_id=ch_id,
            platform=plat,
            content_format=fmt,
            language=lang,
            topic=f"Educational topic for {fmt}",
            objective="Educational awareness",
            hook=hook,
            main_body=hook,
            format_payload=payload,
            caption_or_description=hook,
            cta=payload["cta"],
            hashtags_or_keywords=["#Education"],
            visual_prompts=["Editorial visual"],
            thumbnail_concept=thumb,
            claims_requiring_verification=["Confirm approved brand guidelines"],
        )
        packages.append((pkg, src))
    return packages


def test_qc_evaluates_all_seven_formats_with_standalone_warning(
    db_session,
    test_settings: Settings,
) -> None:
    repo = ContentRepository(db_session)
    packages = _create_all_seven_format_packages(repo)
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(payloads=[_sample_passing_qc_review() for _ in packages]),
    )
    qc_agent = QualityControlAgent(gemini_service=gemini)

    for pkg, _ in packages:
        report = qc_agent.evaluate(
            package=pkg,
            business=get_business_profile(pkg.business_id),
            channel=get_channel_profile(pkg.channel_id),
        )
        # Standalone packages have no Tavily research -> WARNING (not FAIL, not PASS)
        assert report.deterministic_passed is True
        assert report.provenance_status == "standalone"
        assert report.overall_status == "WARNING"
        assert report.qualitative_review_status == "COMPLETED"
        assert report.reviewed_version == 1
        assert report.overall_score is not None and report.overall_score > 0
        assert all(item.category and item.severity and item.affected_field for item in report.checks)


def test_qc_real_estate_catches_invented_prices_roi_and_rera_while_allowing_placeholders(
    db_session,
    test_settings: Settings,
) -> None:
    repo = ContentRepository(db_session)
    pkg_bad = repo.create_content_package(
        business_id="real_estate",
        channel_id="real_estate_instagram",
        platform="instagram",
        content_format="Static posts",
        language="English",
        topic="Luxury project launch",
        objective="Leads",
        hook="Book now at ₹85 Lakh with guaranteed 14% ROI!",
        main_body="RERA approved project by the #1 builder with assured returns.",
        format_payload={
            "format_type": "Static posts",
            "headline": "Book now at ₹85 Lakh!",
            "post_copy": "RERA approved project with guaranteed 14% ROI.",
            "visual_composition": "Building shot",
            "caption": "Book today.",
            "cta": "DM now.",
            "hashtags": ["#RealEstate"],
        },
        caption_or_description="Book now at ₹85 Lakh.",
        cta="DM now.",
        hashtags_or_keywords=["#RealEstate"],
        visual_prompts=["Building render"],
        claims_requiring_verification=["Verify pricing"],
    )

    # Should FAIL deterministically WITHOUT calling Gemini
    fake_gemini = FakeGeminiClient(payloads=[])
    qc_agent = QualityControlAgent(
        gemini_service=GeminiService(settings=test_settings, client=fake_gemini)
    )
    report = qc_agent.evaluate(
        package=pkg_bad,
        business=get_business_profile("real_estate"),
        channel=get_channel_profile("real_estate_instagram"),
    )
    assert report.overall_status == "FAIL"
    assert report.deterministic_passed is False
    assert report.qualitative_review_status == "SKIPPED_ON_DETERMINISTIC_FAIL"
    assert len(fake_gemini.models.calls) == 0
    failed_names = {c.check_name for c in report.checks if c.status == "FAIL"}
    assert "real_estate_pricing_guardrail" in failed_names
    assert "real_estate_roi_guardrail" in failed_names
    assert "real_estate_rera_guardrail" in failed_names

    # Placeholder markers must NOT trigger false-positive FAIL
    pkg_placeholder = repo.create_content_package(
        business_id="real_estate",
        channel_id="real_estate_instagram",
        platform="instagram",
        content_format="Static posts",
        language="English",
        topic="Homebuyer RERA verification",
        objective="Education",
        hook="Verify RERA registration before booking a flat.",
        main_body="Project pricing and RERA details: [COMPANY CONFIRMATION REQUIRED: pricing in ₹75 Lakh range and RERA ID].",
        format_payload={
            "format_type": "Static posts",
            "headline": "Verify RERA registration",
            "post_copy": "General buyer checklist. [COMPANY CONFIRMATION REQUIRED: approved pricing]",
            "visual_composition": "Checklist graphic",
            "caption": "Educational checklist.",
            "cta": "Save this post.",
            "hashtags": ["#RERA"],
        },
        caption_or_description="Educational checklist.",
        cta="Save this post.",
        hashtags_or_keywords=["#RERA"],
        visual_prompts=["Checklist visual"],
        claims_requiring_verification=["Confirm approved pricing"],
    )
    qc_with_review = QualityControlAgent(
        gemini_service=GeminiService(
            settings=test_settings,
            client=FakeGeminiClient(payloads=[_sample_passing_qc_review()]),
        )
    )
    ok_report = qc_with_review.evaluate(
        package=pkg_placeholder,
        business=get_business_profile("real_estate"),
        channel=get_channel_profile("real_estate_instagram"),
    )
    assert ok_report.deterministic_passed is True
    assert ok_report.overall_status == "WARNING"


def test_qc_numerology_catches_guarantees_and_scientific_proof_claims(
    db_session,
    test_settings: Settings,
) -> None:
    repo = ContentRepository(db_session)
    pkg_bad = repo.create_content_package(
        business_id="numerology",
        channel_id="numerology_youtube",
        platform="youtube",
        content_format="Community posts",
        language="English",
        topic="Number 8 power",
        objective="Consultations",
        hook="Numerology is scientifically proven to bring guaranteed wealth!",
        main_body="Book a ₹2100 session for 100% success in health and money.",
        format_payload={
            "format_type": "Community posts",
            "post_text": "Numerology is scientifically proven for guaranteed wealth at ₹2100.",
            "cta": "Book now.",
        },
        caption_or_description="Numerology is scientifically proven.",
        cta="Book now.",
        hashtags_or_keywords=[],
        visual_prompts=[],
        claims_requiring_verification=["Confirm pricing"],
    )

    qc_agent = QualityControlAgent(
        gemini_service=GeminiService(settings=test_settings, client=FakeGeminiClient())
    )
    report = qc_agent.evaluate(
        package=pkg_bad,
        business=get_business_profile("numerology"),
        channel=get_channel_profile("numerology_youtube"),
    )
    assert report.overall_status == "FAIL"
    failed_names = {c.check_name for c in report.checks if c.status == "FAIL"}
    assert "numerology_scientific_claim_guardrail" in failed_names
    assert "numerology_guarantee_guardrail" in failed_names
    assert "numerology_service_pricing_guardrail" in failed_names


def test_qc_gemini_failure_preserves_deterministic_findings_and_blocks_pass(
    db_session,
    test_settings: Settings,
) -> None:
    repo = ContentRepository(db_session)
    pkg = _create_all_seven_format_packages(repo)[0][0]

    qc_agent = QualityControlAgent(
        gemini_service=GeminiService(
            settings=test_settings,
            client=FakeGeminiClient(error=RuntimeError("Gemini outage")),
        )
    )
    report = qc_agent.evaluate(
        package=pkg,
        business=get_business_profile(pkg.business_id),
        channel=get_channel_profile(pkg.channel_id),
    )
    assert report.deterministic_passed is True
    assert report.qualitative_review_status == "UNAVAILABLE"
    assert report.overall_status == "WARNING"
    assert any(c.check_name == "qualitative_gemini_review" for c in report.checks)


def test_qc_api_research_backed_pass_version_reset_and_approval_gating(
    make_test_client,
    db_session,
    test_settings: Settings,
) -> None:
    research_synthesis = _GeminiResearchSynthesis(
        research_summary="RERA portals verify registered housing projects across India.",
        key_findings=["Check state RERA ID before booking."],
        potential_content_angles=["3-step RERA Reel"],
        relevant_keywords=["RERA India"],
        cited_source_urls=["https://example.com/india-real-estate-guide"],
        claims_requiring_company_verification=["Confirm company brochure details"],
        research_limitations=["General regulatory overview only."],
    )
    reel_output = _GeminiReelOutput(
        hook="3 RERA checks before booking a flat in India",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Verify RERA registration on your state portal.",
                on_screen_text="1. State RERA ID",
                visual_direction="Host pointing to checklist",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=6,
                voiceover="Review approved plans with verified documents.",
                on_screen_text="2. Approved Layout",
                visual_direction="Document visual",
            ),
        ],
        caption="General Pan-India homebuyer checklist.",
        cta="Save this Reel for your site visit.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Buyer checklist reel frame"],
        thumbnail_concept="3 RERA Checks",
        claims_requiring_verification=["Confirm company brochure details"],
    )

    tavily_service = TavilyService(settings=test_settings, client=FakeTavilyClient())
    gemini_service = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                research_synthesis,
                reel_output,
                _sample_passing_qc_review(),
            ]
        ),
    )
    client = make_test_client(tavily_service=tavily_service, gemini_service=gemini_service)

    # 1. Research + Content generation
    res_data = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "RERA verification checklist",
            "language": "English",
        },
    ).json()

    pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "campaign_id": res_data["campaign_id"],
            "research_id": res_data["research_id"],
        },
    ).json()
    assert pkg["qc_status"] == "NOT_RUN"

    # 2. Run POST /content/{content_id}/quality-check -> PASS
    qc_resp = client.post(f"/content/{pkg['id']}/quality-check")
    assert qc_resp.status_code == 200, qc_resp.text
    checked = qc_resp.json()
    assert checked["qc_status"] == "PASS"
    assert checked["qc_results"]["provenance_status"] == "research_backed"
    assert checked["qc_results"]["reviewed_version"] == 1
    assert checked["qc_results"]["qualitative_review_status"] == "COMPLETED"

    # 3. 404 on missing content_id
    missing_qc = client.post("/content/nonexistent-id/quality-check")
    assert missing_qc.status_code == 404

    # 4. PASS package is eligible for Stage 2 approval lifecycle; revision-requested can be edited
    repo = ContentRepository(db_session)
    submitted = repo.submit_for_approval(pkg["id"])
    assert submitted.approval_status == "pending_review"
    needs_rev = repo.reject_content(
        pkg["id"],
        reviewed_by="Dr. Amol Mourya",
        reviewer_notes="Adjust CTA wording",
        revision_requested=True,
    )
    assert needs_rev.approval_status == "needs_revision"

    # 5. Editing resets QC to NOT_RUN and bumps version to 2
    edited = repo.update_content_package(
        pkg["id"],
        ContentUpdateRequest(cta="DM for verified general buyer guides"),
    )
    assert edited.version == 2
    assert edited.qc_status == "NOT_RUN"
    assert edited.qc_results is None

    # 6. Stale v1 QC report cannot be saved against v2 package
    with pytest.raises(InvalidStateTransitionError) as ver_exc:
        repo.save_quality_control_result(pkg["id"], checked["qc_results"] and __import__(
            "app.schemas.content", fromlist=["QualityControlReport"]
        ).QualityControlReport.model_validate(checked["qc_results"]))
    assert ver_exc.value.error_code == "qc_version_mismatch"
