"""Phase 12 Stage A tests: Safe Content Deletion and Approval-Gated Social Media Scheduling."""

import io
from pathlib import Path
from typing import Any, List

from PIL import Image

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.quality_control_agent import _GeminiQCFinding, _GeminiQCReview
from app.config import Settings
from app.main import get_settings
from app.schemas.content import InstagramReelScene
from app.services.gemini_service import GeminiService
from tests.conftest import FakeGeminiClient


def _tiny_png_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 32), color=(25, 35, 55)).save(buf, format="PNG")
    return buf.getvalue()


def _sample_re_reel(topic_tag: str = "Pune RERA") -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook=f"Check RERA first ({topic_tag})",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Open your state RERA registration portal before booking.",
                on_screen_text="1. State Portal",
                visual_direction="Homebuyer checklist graphic",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Review carpet area carefully.",
                on_screen_text="Carpet Area",
                visual_direction="Floor plan overview",
            ),
        ],
        caption="Educational homebuyer guide for Real Game Changer by Dr. Amol Mourya.",
        cta="Save this reel for your next site visit.",
        hashtags=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Modern residential facade at dusk"],
        thumbnail_concept="Minimal slate cover",
        claims_requiring_verification=["Confirm site details."],
    )


def _sample_num_reel() -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook="Traditional Birth Number reflection",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="In traditional symbolic numerology, number 7 reflects introspection.",
                on_screen_text="Traditional View",
                visual_direction="Calm gold graphic",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Explore traditional belief perspectives with Megha Maurya - Numerology & Astro.",
                on_screen_text="Symbolic Reflection",
                visual_direction="Editorial studio card",
            ),
        ],
        caption="Traditional numerology insights for self-reflection.",
        cta="Follow for educational perspectives.",
        hashtags=["#Numerology", "#Tradition"],
        visual_prompts=["Minimalist brass compass on slate"],
        thumbnail_concept="Symbolic Number 7 cover",
        claims_requiring_verification=["Educational perspective note."],
    )


def _sample_qc_pass() -> _GeminiQCReview:
    return _GeminiQCReview(
        clarity_score=9,
        audience_relevance_score=9,
        hook_strength_score=8,
        structure_readability_score=9,
        brand_voice_score=9,
        cta_relevance_score=8,
        platform_suitability_score=9,
        claims_needing_verification=[],
        findings=[
            _GeminiQCFinding(
                category="clarity",
                severity="INFO",
                status="PASS",
                affected_field="hook,main_body",
                explanation="Compliant educational content.",
                recommendation="Ready for editorial approval.",
            )
        ],
        actionable_feedback=[],
    )


def _create_and_approve(
    client,
    *,
    business_id: str,
    channel_id: str,
    topic: str,
    reviewer: str,
) -> dict[str, Any]:
    pkg = client.post(
        "/content/generate",
        json={
            "business_id": business_id,
            "channel_id": channel_id,
            "content_format": "Reels",
            "language": "English",
            "topic": topic,
        },
    ).json()
    cid = pkg["id"]
    qc = client.post(f"/content/{cid}/quality-check")
    assert qc.status_code == 200
    assert qc.json()["qc_status"] in {"PASS", "WARNING"}, qc.json()["qc_results"]["blocking_issues"]
    sub = client.post(f"/content/{cid}/submit", json={"submitted_by": reviewer})
    assert sub.status_code == 200
    app_res = client.post(f"/content/{cid}/approve", json={"reviewed_by": reviewer})
    assert app_res.status_code == 200
    assert app_res.json()["approval_status"] == "approved"
    return app_res.json()


def test_scheduling_gated_on_approval_chronological_order_and_isolation(
    make_test_client,
    test_settings: Settings,
) -> None:
    payloads: List[Any] = [
        _sample_re_reel("Slot B"),
        _sample_qc_pass(),
        _sample_re_reel("Slot A"),
        _sample_qc_pass(),
        _sample_num_reel(),
        _sample_qc_pass(),
        _sample_re_reel("Unapproved Draft"),
        _sample_qc_pass(),
    ]
    fake_gemini = FakeGeminiClient(payloads=payloads)
    client = make_test_client(gemini_service=GeminiService(settings=test_settings, client=fake_gemini))

    re_later = _create_and_approve(
        client,
        business_id="real_estate",
        channel_id="real_estate_instagram",
        topic="Pune RERA verification slot B",
        reviewer="Dr. Amol Mourya",
    )
    re_earlier = _create_and_approve(
        client,
        business_id="real_estate",
        channel_id="real_estate_instagram",
        topic="Pune RERA verification slot A",
        reviewer="Dr. Amol Mourya",
    )
    num_approved = _create_and_approve(
        client,
        business_id="numerology",
        channel_id="numerology_instagram",
        topic="Traditional Birth Number 7 numerology overview",
        reviewer="Megha Maurya",
    )

    # Create a draft + pending_review package to verify strict approval gating
    draft_pkg = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune RERA checklist draft",
        },
    ).json()

    blocked_draft = client.post(
        "/schedules",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": draft_pkg["id"],
            "scheduled_for": "2026-12-10T10:00:00+05:30",
        },
    )
    assert blocked_draft.status_code == 400
    assert blocked_draft.json()["error_code"] == "approval_required_before_scheduling"

    client.post(f"/content/{draft_pkg['id']}/quality-check")
    client.post(f"/content/{draft_pkg['id']}/submit", json={"submitted_by": "Team"})
    blocked_pending = client.post(
        "/schedules",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": draft_pkg["id"],
            "scheduled_for": "2026-12-10T10:00:00+05:30",
        },
    )
    assert blocked_pending.status_code == 400
    assert blocked_pending.json()["error_code"] == "approval_required_before_scheduling"

    # Cross-business scheduling attempt blocked
    cross_sched = client.post(
        "/schedules",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "content_id": re_earlier["id"],
            "scheduled_for": "2026-12-10T10:00:00+05:30",
        },
    )
    assert cross_sched.status_code == 400
    assert cross_sched.json()["error_code"] == "business_content_mismatch"

    # Schedule approved posts out of chronological order across both brands
    s_later = client.post(
        "/schedules",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": re_later["id"],
            "scheduled_for": "2026-12-15T18:30:00+05:30",
            "schedule_note": "Evening peak slot",
        },
    )
    assert s_later.status_code == 201
    s_later_data = s_later.json()
    assert s_later_data["content_title"] == re_later["topic"]
    assert s_later_data["content_format"] == "Reels"
    assert s_later_data["language"] == "English"
    assert s_later_data["platform"] == "instagram"
    assert s_later_data["status"] == "scheduled"

    s_earlier = client.post(
        "/schedules",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": re_earlier["id"],
            "scheduled_for": "2026-12-10T09:00:00+05:30",
        },
    )
    assert s_earlier.status_code == 201

    s_num = client.post(
        "/schedules",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "content_id": num_approved["id"],
            "scheduled_for": "2026-12-12T11:00:00+05:30",
        },
    )
    assert s_num.status_code == 201

    # Rescheduling same content_id updates existing active scheduled slot cleanly (no duplicate)
    upsert = client.post(
        "/schedules",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": re_earlier["id"],
            "scheduled_for": "2026-12-11T09:00:00+05:30",
            "schedule_note": "Moved to Friday morning",
        },
    )
    assert upsert.status_code == 201
    assert upsert.json()["id"] == s_earlier.json()["id"]
    assert upsert.json()["schedule_note"] == "Moved to Friday morning"

    # Chronological listing strictly filtered per business
    re_cal = client.get("/schedules?business_id=real_estate").json()
    assert re_cal["total"] == 2
    assert [row["content_id"] for row in re_cal["schedules"]] == [
        re_earlier["id"],
        re_later["id"],
    ]

    num_cal = client.get("/schedules?business_id=numerology").json()
    assert num_cal["total"] == 1
    assert num_cal["schedules"][0]["content_id"] == num_approved["id"]

    # Date range filter returns only slots inside window
    window_cal = client.get(
        "/schedules",
        params={
            "business_id": "real_estate",
            "date_from": "2026-12-14T00:00:00+05:30",
            "date_to": "2026-12-20T00:00:00+05:30",
        },
    ).json()
    assert window_cal["total"] == 1
    assert window_cal["schedules"][0]["id"] == s_later_data["id"]

    # Cross-business PATCH & DELETE rejected with 404
    assert (
        client.patch(
            f"/schedules/{s_later_data['id']}",
            json={"business_id": "numerology", "status": "aired"},
        ).status_code
        == 404
    )
    assert client.delete(f"/schedules/{s_later_data['id']}?business_id=numerology").status_code == 404

    # Owner PATCH marks aired; owner DELETE removes numerology slot
    aired_res = client.patch(
        f"/schedules/{s_later_data['id']}",
        json={
            "business_id": "real_estate",
            "status": "aired",
            "schedule_note": "Posted manually on Instagram",
        },
    )
    assert aired_res.status_code == 200
    assert aired_res.json()["status"] == "aired"
    assert aired_res.json()["schedule_note"] == "Posted manually on Instagram"

    del_num_sched = client.delete(f"/schedules/{s_num.json()['id']}?business_id=numerology")
    assert del_num_sched.status_code == 200
    assert client.get("/schedules?business_id=numerology").json()["total"] == 0


def test_safe_content_delete_isolation_and_cascade_cleanup(
    make_test_client,
    test_settings: Settings,
    tmp_path: Path,
) -> None:
    media_settings = Settings(
        database_url=test_settings.database_url,
        gemini_api_key="test-gemini-placeholder-avoid",
        gemini_model=test_settings.gemini_model,
        tavily_api_key="test-tavily-placeholder-avoid",
        log_level="WARNING",
        data_dir=tmp_path,
        brand_assets_dir=tmp_path / "brand_assets",
        generated_media_dir=tmp_path / "generated_media",
    )
    fake_gemini = FakeGeminiClient(payloads=[_sample_re_reel("Delete Target"), _sample_qc_pass()])
    client = make_test_client(gemini_service=GeminiService(settings=media_settings, client=fake_gemini))
    client.app.dependency_overrides[get_settings] = lambda: media_settings

    # Missing content_id -> 404
    assert client.delete("/content/missing-id?business_id=real_estate").status_code == 404

    approved_pkg = _create_and_approve(
        client,
        business_id="real_estate",
        channel_id="real_estate_instagram",
        topic="Pune RERA checklist to delete cleanly",
        reviewer="Dr. Amol Mourya",
    )
    cid = approved_pkg["id"]

    # Attach an uploaded image + create a schedule entry for this package
    asset = client.post(
        "/businesses/real_estate/assets",
        files={"file": ("cover.png", _tiny_png_bytes(), "image/png")},
        data={"asset_kind": "generated_visual", "content_id": cid, "title": "Cover Graphic"},
    ).json()
    asset_disk_path = tmp_path / asset["relative_path"]
    assert asset_disk_path.is_file()

    sched = client.post(
        "/schedules",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": cid,
            "scheduled_for": "2026-12-18T10:00:00+05:30",
        },
    ).json()
    assert client.get("/schedules?business_id=real_estate").json()["total"] == 1

    # Cross-business DELETE attempt -> 400 business_content_mismatch, everything preserved
    cross_del = client.delete(f"/content/{cid}?business_id=numerology")
    assert cross_del.status_code == 400
    assert cross_del.json()["error_code"] == "business_content_mismatch"
    assert client.get(f"/content/{cid}").status_code == 200
    assert asset_disk_path.is_file()

    # Owner DELETE -> deletes ContentPackage, MediaAsset row/file, and ScheduledPost
    ok_del = client.delete(f"/content/{cid}?business_id=real_estate")
    assert ok_del.status_code == 200
    assert ok_del.json() == {"status": "deleted", "content_id": cid}

    assert client.get(f"/content/{cid}").status_code == 404
    assert client.get(asset["file_url"]).status_code == 404
    assert not asset_disk_path.exists()
    assert client.get("/schedules?business_id=real_estate").json()["total"] == 0
    assert client.delete(f"/schedules/{sched['id']}?business_id=real_estate").status_code == 404
