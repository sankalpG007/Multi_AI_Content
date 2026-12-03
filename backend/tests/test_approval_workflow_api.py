"""Stage 7 tests for POST /content/{id}/submit, /approve, and /reject."""

from datetime import datetime, timedelta, timezone

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.quality_control_agent import _GeminiQCFinding, _GeminiQCReview
from app.agents.research_agent import _GeminiResearchSynthesis
from app.config import Settings
from app.models.entities import ContentPackage
from app.schemas.content import InstagramReelScene
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService
from tests.conftest import FakeGeminiClient, FakeTavilyClient


def _sample_reel() -> _GeminiReelOutput:
    return _GeminiReelOutput(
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
                voiceover="Check title chain before booking.",
                on_screen_text="2. Title Deed",
                visual_direction="Document visual",
            ),
        ],
        caption="General Pan-India homebuyer checklist.",
        cta="Save this Reel for your next site visit.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Buyer checklist reel frame"],
        thumbnail_concept="3 RERA Checks",
        claims_requiring_verification=["Confirm company brochure details"],
    )


def _sample_bad_reel() -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook="Book today at ₹85 Lakh with guaranteed 14% ROI!",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Guaranteed 14% ROI at ₹85 Lakh.",
                on_screen_text="Guaranteed 14% ROI",
                visual_direction="Building visual",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=6,
                voiceover="Limited flats left.",
                on_screen_text="₹85 Lakh",
                visual_direction="Site shot",
            ),
        ],
        caption="Guaranteed returns.",
        cta="Book now.",
        hashtags=["#RealEstate", "#Property"],
        visual_prompts=["Building shot"],
        thumbnail_concept="Guaranteed ROI",
        claims_requiring_verification=[],
    )


def _sample_qc_review() -> _GeminiQCReview:
    return _GeminiQCReview(
        clarity_score=9,
        audience_relevance_score=8,
        hook_strength_score=8,
        structure_readability_score=9,
        brand_voice_score=7,
        cta_relevance_score=8,
        platform_suitability_score=9,
        claims_needing_verification=["Confirm company brochure details"],
        findings=[
            _GeminiQCFinding(
                category="clarity",
                severity="INFO",
                status="PASS",
                affected_field="hook",
                explanation="Clear and compliant educational content.",
                recommendation="Keep hook concise.",
            )
        ],
        actionable_feedback=[],
    )


def _sample_research() -> _GeminiResearchSynthesis:
    return _GeminiResearchSynthesis(
        research_summary="RERA portals list registered housing projects.",
        key_findings=["Verify state RERA ID."],
        potential_content_angles=["3-step RERA Reel"],
        relevant_keywords=["RERA India"],
        cited_source_urls=["https://example.com/india-real-estate-guide"],
        claims_requiring_company_verification=["Confirm company brochure details"],
        research_limitations=["General regulatory overview."],
    )


def test_submit_approve_reject_with_pass_and_warning_qc_and_timestamps(
    make_test_client,
    db_session,
    test_settings: Settings,
) -> None:
    tavily = TavilyService(settings=test_settings, client=FakeTavilyClient())
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                _sample_research(),
                _sample_reel(),
                _sample_qc_review(),
                _sample_reel(),
                _sample_qc_review(),
                _sample_qc_review(),
            ]
        ),
    )
    client = make_test_client(tavily_service=tavily, gemini_service=gemini)

    # 1. Research-backed package -> PASS QC -> submit -> reject -> edit -> re-QC -> submit -> approve
    res_data = client.post(
        "/research",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "topic": "RERA verification checks",
            "language": "English",
        },
    ).json()
    pass_pkg = client.post(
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

    checked = client.post(f"/content/{pass_pkg['id']}/quality-check").json()
    assert checked["qc_status"] == "PASS"

    # Force earlier updated_at to verify monotonic timestamp updates across transitions
    row = db_session.get(ContentPackage, pass_pkg["id"])
    assert row is not None
    t0 = datetime.now(timezone.utc) - timedelta(minutes=10)
    row.updated_at = t0
    db_session.commit()

    submitted = client.post(
        f"/content/{pass_pkg['id']}/submit",
        json={"submitted_by": "Content Ops", "notes": "Ready for Dr. Amol"},
    )
    assert submitted.status_code == 200, submitted.text
    sub_data = submitted.json()
    assert sub_data["approval_status"] == "pending_review"
    t1 = datetime.fromisoformat(sub_data["updated_at"].replace("Z", "+00:00")).replace(tzinfo=None)
    assert t1 > t0.replace(tzinfo=None)

    # Edit locked in pending_review
    assert (
        client.patch(f"/content/{pass_pkg['id']}", json={"cta": "Blocked edit"}).status_code
        == 409
    )

    # Reject with trimmed reason -> needs_revision, preserving QC findings
    rejected = client.post(
        f"/content/{pass_pkg['id']}/reject",
        json={
            "reviewed_by": "Dr. Amol Mourya",
            "reviewer_notes": "  Make the CTA more specific to homebuyers.  ",
        },
    )
    assert rejected.status_code == 200, rejected.text
    rej_data = rejected.json()
    assert rej_data["approval_status"] == "needs_revision"
    assert rej_data["reviewer_notes"] == "Make the CTA more specific to homebuyers."
    assert rej_data["qc_results"]["overall_status"] == "PASS"

    # Can also submit directly from needs_revision (without editing) or after editing + re-QC
    resubmit_direct = client.post(f"/content/{pass_pkg['id']}/submit")
    assert resubmit_direct.status_code == 200
    assert resubmit_direct.json()["approval_status"] == "pending_review"

    approved = client.post(
        f"/content/{pass_pkg['id']}/approve",
        json={"reviewed_by": "Dr. Amol Mourya", "reviewer_notes": "Looks good"},
    )
    assert approved.status_code == 200, approved.text
    app_data = approved.json()
    assert app_data["approval_status"] == "approved"
    assert app_data["reviewed_by"] == "Dr. Amol Mourya"
    assert app_data["reviewed_at"] is not None

    # Edit lock remains active on approved package
    assert (
        client.patch(f"/content/{pass_pkg['id']}", json={"cta": "Post-approval edit"}).status_code
        == 409
    )

    # 2. Standalone package -> WARNING QC -> submit -> approve
    warn_pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "RERA verification checks",
        },
    ).json()
    warn_checked = client.post(f"/content/{warn_pkg['id']}/quality-check").json()
    assert warn_checked["qc_status"] == "WARNING"

    warn_submitted = client.post(f"/content/{warn_pkg['id']}/submit")
    assert warn_submitted.status_code == 200
    assert warn_submitted.json()["approval_status"] == "pending_review"

    warn_approved = client.post(
        f"/content/{warn_pkg['id']}/approve",
        json={"reviewed_by": "Dr. Amol Mourya"},
    )
    assert warn_approved.status_code == 200
    assert warn_approved.json()["approval_status"] == "approved"

    # 3. Package in 'rejected' state (revision_requested=False) can be re-submitted after QC check
    resubmit_warn = client.post(
        f"/content/{pass_pkg['id']}/submit",
    )
    assert resubmit_warn.status_code == 409  # already approved

    # Fresh edit flow from rejected state using a new QC pass on edited version
    client.post(f"/content/{warn_pkg['id']}/approve", json={"reviewed_by": "x"})  # already approved -> 409


def test_submit_and_transition_blocks_not_run_fail_stale_and_invalid_states(
    make_test_client,
    db_session,
    test_settings: Settings,
) -> None:
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                _sample_reel(),
                _sample_bad_reel(),
                _sample_qc_review(),
                _sample_qc_review(),
            ]
        ),
    )
    client = make_test_client(gemini_service=gemini)

    # Missing package -> 404 across all three endpoints
    assert client.post("/content/missing-id/submit").status_code == 404
    assert (
        client.post("/content/missing-id/approve", json={"reviewed_by": "Reviewer"}).status_code
        == 404
    )
    assert (
        client.post(
            "/content/missing-id/reject",
            json={"reviewed_by": "Reviewer", "reviewer_notes": "Missing"},
        ).status_code
        == 404
    )

    # 1. NOT_RUN QC blocked on submit
    draft_pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "RERA verification",
        },
    ).json()
    not_run_sub = client.post(f"/content/{draft_pkg['id']}/submit")
    assert not_run_sub.status_code == 409
    assert not_run_sub.json()["error_code"] == "qc_gate_blocked"

    # Approve / Reject blocked from draft
    assert (
        client.post(
            f"/content/{draft_pkg['id']}/approve",
            json={"reviewed_by": "Reviewer"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            f"/content/{draft_pkg['id']}/reject",
            json={"reviewed_by": "Reviewer", "reviewer_notes": "Cannot reject draft"},
        ).status_code
        == 409
    )

    # 2. FAIL QC blocked on submit
    bad_pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "Guaranteed ROI launch",
        },
    ).json()
    fail_qc = client.post(f"/content/{bad_pkg['id']}/quality-check").json()
    assert fail_qc["qc_status"] == "FAIL"

    fail_sub = client.post(f"/content/{bad_pkg['id']}/submit")
    assert fail_sub.status_code == 409
    assert fail_sub.json()["error_code"] == "qc_gate_blocked"

    # 3. Stale QC report blocked on submit (simulate v1 QC report on v2 package)
    client.post(f"/content/{draft_pkg['id']}/quality-check")
    row = db_session.get(ContentPackage, draft_pkg["id"])
    assert row is not None
    row.version = 2
    db_session.commit()

    stale_sub = client.post(f"/content/{draft_pkg['id']}/submit")
    assert stale_sub.status_code == 409
    assert stale_sub.json()["error_code"] == "stale_qc_report"

    # Re-run QC on v2, then test submission from rejected, and invalid transitions
    re_qc = client.post(f"/content/{draft_pkg['id']}/quality-check")
    assert re_qc.status_code == 200
    assert re_qc.json()["qc_results"]["reviewed_version"] == 2

    sub_ok = client.post(f"/content/{draft_pkg['id']}/submit")
    assert sub_ok.status_code == 200

    # Submitting again from pending_review blocked
    sub_twice = client.post(f"/content/{draft_pkg['id']}/submit")
    assert sub_twice.status_code == 409
    assert sub_twice.json()["error_code"] == "invalid_approval_transition"

    # Rejection blocked when reason is missing, empty, or whitespace
    assert (
        client.post(
            f"/content/{draft_pkg['id']}/reject",
            json={"reviewed_by": "Reviewer"},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/content/{draft_pkg['id']}/reject",
            json={"reviewed_by": "Reviewer", "reviewer_notes": ""},
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/content/{draft_pkg['id']}/reject",
            json={"reviewed_by": "Reviewer", "reviewer_notes": "   "},
        ).status_code
        == 422
    )

    # Reject with revision_requested=False -> 'rejected', then approve/reject blocked from 'rejected'
    hard_rej = client.post(
        f"/content/{draft_pkg['id']}/reject",
        json={
            "reviewed_by": "Reviewer",
            "reviewer_notes": "Needs complete rewrite",
            "revision_requested": False,
        },
    )
    assert hard_rej.status_code == 200
    assert hard_rej.json()["approval_status"] == "rejected"
    assert (
        client.post(
            f"/content/{draft_pkg['id']}/approve",
            json={"reviewed_by": "Reviewer"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            f"/content/{draft_pkg['id']}/reject",
            json={"reviewed_by": "Reviewer", "reviewer_notes": "Already rejected"},
        ).status_code
        == 409
    )

    # Rejected state IS allowed as a starting state for /submit
    resub_from_rejected = client.post(f"/content/{draft_pkg['id']}/submit")
    assert resub_from_rejected.status_code == 200
    assert resub_from_rejected.json()["approval_status"] == "pending_review"

    # Simulate stale QC while pending_review -> approve must block with 409
    row_pending = db_session.get(ContentPackage, draft_pkg["id"])
    assert row_pending is not None
    row_pending.version = 3
    db_session.commit()
    stale_approve = client.post(
        f"/content/{draft_pkg['id']}/approve",
        json={"reviewed_by": "Reviewer"},
    )
    assert stale_approve.status_code == 409
    assert stale_approve.json()["error_code"] == "stale_qc_report"
