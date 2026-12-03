"""Stage 6 tests for GET /content, GET /content/{id}, and PATCH /content/{id}."""

from datetime import datetime, timedelta, timezone

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.quality_control_agent import _GeminiQCFinding, _GeminiQCReview
from app.agents.youtube_content_agent import _GeminiYouTubeCommunityOutput
from app.config import Settings
from app.models.entities import ContentPackage
from app.repositories import CampaignRepository, ContentRepository
from app.schemas.content import InstagramReelScene
from app.services.gemini_service import GeminiService
from tests.conftest import FakeGeminiClient


def _sample_reel_gemini() -> _GeminiReelOutput:
    return _GeminiReelOutput(
        hook="3 RERA checks before buying a flat in India",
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


def _sample_community_gemini() -> _GeminiYouTubeCommunityOutput:
    return _GeminiYouTubeCommunityOutput(
        post_text="Traditional numerology interprets numbers as symbolic perspectives rather than scientific proof.",
        engagement_question="Which number meaning would you like us to explain next?",
        poll_concept="Educational poll",
        poll_options=["Mulank", "Bhagyank"],
        cta="Vote in the poll below.",
        visual_prompt="Minimalist number typography banner",
        claims_requiring_verification=["Confirm course schedule"],
    )


def _sample_qc_review() -> _GeminiQCReview:
    return _GeminiQCReview(
        clarity_score=8,
        audience_relevance_score=8,
        hook_strength_score=8,
        structure_readability_score=8,
        brand_voice_score=7,
        cta_relevance_score=8,
        platform_suitability_score=8,
        claims_needing_verification=["Confirm brand guidelines"],
        findings=[
            _GeminiQCFinding(
                category="clarity",
                severity="INFO",
                status="PASS",
                affected_field="hook",
                explanation="Clear and compliant educational framing.",
                recommendation="Keep hook concise.",
            )
        ],
        actionable_feedback=[],
    )


def test_list_content_pagination_ordering_and_all_filters(
    make_test_client,
    db_session,
    test_settings: Settings,
) -> None:
    campaign_repo = CampaignRepository(db_session)
    re_campaign = campaign_repo.create_campaign(
        business_id="real_estate",
        channel_id="real_estate_instagram",
        topic="RERA checks",
        objective="Awareness",
        language="English",
        input_type="manual",
        status="created",
    )

    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                _sample_reel_gemini(),
                _sample_reel_gemini(),
                _sample_community_gemini(),
                _sample_qc_review(),
            ]
        ),
    )
    client = make_test_client(gemini_service=gemini)

    # Create 3 packages across both businesses/platforms
    p1 = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "campaign_id": re_campaign.id,
        },
    ).json()
    p2 = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "Title deed basics",
        },
    ).json()
    p3 = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_youtube",
            "language": "English",
            "content_format": "Community posts",
            "topic": "Traditional numerology poll",
        },
    ).json()

    # Run QC on p1 so qc_status becomes WARNING (standalone=False here? no, p1 has no research so WARNING)
    qc_p1 = client.post(f"/content/{p1['id']}/quality-check")
    assert qc_p1.status_code == 200
    assert qc_p1.json()["qc_status"] == "WARNING"

    # Set distinct deterministic timestamps for strict ordering & date filter tests
    now = datetime.now(timezone.utc)
    e1 = db_session.get(ContentPackage, p1["id"])
    e2 = db_session.get(ContentPackage, p2["id"])
    e3 = db_session.get(ContentPackage, p3["id"])
    assert e1 and e2 and e3
    e1.created_at = now - timedelta(hours=3)
    e2.created_at = now - timedelta(hours=2)
    e3.created_at = now - timedelta(hours=1)
    db_session.commit()

    # Pagination & newest-first order
    page1 = client.get("/content", params={"page": 1, "page_size": 2})
    assert page1.status_code == 200
    b1 = page1.json()
    assert b1["total"] == 3
    assert b1["page"] == 1
    assert b1["page_size"] == 2
    assert b1["total_pages"] == 2
    assert [pkg["id"] for pkg in b1["packages"]] == [p3["id"], p2["id"]]

    page2 = client.get("/content", params={"page": 2, "page_size": 2})
    assert page2.status_code == 200
    assert [pkg["id"] for pkg in page2.json()["packages"]] == [p1["id"]]

    # Individual & combined filters + cross-business isolation
    by_biz = client.get("/content", params={"business_id": "real_estate"}).json()
    assert by_biz["total"] == 2
    assert all(pkg["business_id"] == "real_estate" for pkg in by_biz["packages"])

    by_num = client.get(
        "/content",
        params={
            "business_id": "numerology",
            "channel_id": "numerology_youtube",
            "platform": "youtube",
            "content_format": "Community posts",
            "language": "en",
            "qc_status": "NOT_RUN",
            "approval_status": "draft",
        },
    ).json()
    assert by_num["total"] == 1
    assert by_num["packages"][0]["id"] == p3["id"]

    by_campaign_and_qc = client.get(
        "/content",
        params={"campaign_id": re_campaign.id, "qc_status": "WARNING"},
    ).json()
    assert by_campaign_and_qc["total"] == 1
    assert by_campaign_and_qc["packages"][0]["id"] == p1["id"]

    # Date range filters
    after = (now - timedelta(hours=2, minutes=30)).isoformat()
    before = (now - timedelta(hours=1, minutes=30)).isoformat()
    by_date = client.get(
        "/content",
        params={"created_after": after, "created_before": before},
    ).json()
    assert by_date["total"] == 1
    assert by_date["packages"][0]["id"] == p2["id"]


def test_list_content_invalid_filters_rejected(make_test_client) -> None:
    client = make_test_client()

    assert client.get("/content", params={"business_id": "unknown"}).status_code == 400
    assert client.get("/content", params={"channel_id": "unknown"}).status_code == 400
    assert (
        client.get(
            "/content",
            params={"business_id": "real_estate", "channel_id": "numerology_instagram"},
        ).status_code
        == 400
    )
    assert (
        client.get(
            "/content",
            params={"channel_id": "real_estate_instagram", "platform": "youtube"},
        ).status_code
        == 400
    )
    assert client.get("/content", params={"content_format": "Podcast"}).status_code == 400
    assert client.get("/content", params={"language": "French"}).status_code == 400
    assert client.get("/content", params={"platform": "tiktok"}).status_code == 422
    assert client.get("/content", params={"qc_status": "UNKNOWN"}).status_code == 422
    assert client.get("/content", params={"page_size": 101}).status_code == 422

    now = datetime.now(timezone.utc)
    bad_range = client.get(
        "/content",
        params={
            "created_after": now.isoformat(),
            "created_before": (now - timedelta(hours=1)).isoformat(),
        },
    )
    assert bad_range.status_code == 400
    assert bad_range.json()["error_code"] == "invalid_date_range"


def test_get_patch_version_reset_and_approved_edit_protection(
    make_test_client,
    db_session,
    test_settings: Settings,
) -> None:
    gemini = GeminiService(
        settings=test_settings,
        client=FakeGeminiClient(
            payloads=[
                _sample_reel_gemini(),
                _sample_qc_review(),
                _sample_qc_review(),
            ]
        ),
    )
    client = make_test_client(gemini_service=gemini)

    # 404 on missing content_id
    assert client.get("/content/does-not-exist").status_code == 404
    assert (
        client.patch("/content/does-not-exist", json={"cta": "Updated CTA"}).status_code
        == 404
    )

    # Generate v1 and run QC
    created = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "language": "English",
            "content_format": "Reels",
            "topic": "RERA verification checks",
        },
    ).json()
    content_id = created["id"]

    checked = client.post(f"/content/{content_id}/quality-check").json()
    assert checked["qc_status"] == "WARNING"
    assert checked["qc_results"]["reviewed_version"] == 1

    fetched_v1 = client.get(f"/content/{content_id}")
    assert fetched_v1.status_code == 200
    assert fetched_v1.json()["qc_results"]["reviewed_version"] == 1

    # Invalid PATCH payloads rejected with 422
    assert client.patch(f"/content/{content_id}", json={}).status_code == 422
    assert (
        client.patch(
            f"/content/{content_id}",
            json={"business_id": "numerology"},
        ).status_code
        == 422
    )
    bad_format_payload = client.patch(
        f"/content/{content_id}",
        json={"format_payload": {"format_type": "Reels", "hook": "Missing scenes"}},
    )
    assert bad_format_payload.status_code == 422

    # Valid PATCH bumps version, preserves identity, resets qc_status and clears stale qc_results
    updated_payload = dict(created["format_payload"])
    updated_payload["cta"] = "DM for general homebuyer education guides."
    patched = client.patch(
        f"/content/{content_id}",
        json={
            "cta": "DM for general homebuyer education guides.",
            "format_payload": updated_payload,
        },
    )
    assert patched.status_code == 200, patched.text
    v2 = patched.json()
    assert v2["version"] == 2
    assert v2["business_id"] == "real_estate"
    assert v2["channel_id"] == "real_estate_instagram"
    assert v2["platform"] == "instagram"
    assert v2["qc_status"] == "NOT_RUN"
    assert v2["qc_results"] is None
    assert v2["approval_status"] == "draft"

    # GET /content/{id} never shows stale v1 QC results
    fetched_v2 = client.get(f"/content/{content_id}").json()
    assert fetched_v2["version"] == 2
    assert fetched_v2["qc_status"] == "NOT_RUN"
    assert fetched_v2["qc_results"] is None

    # Re-run QC on v2 -> reviewed_version == 2
    rechecked = client.post(f"/content/{content_id}/quality-check").json()
    assert rechecked["qc_results"]["reviewed_version"] == 2

    # Submit and approve via repository, then verify PATCH is blocked with 409 Conflict
    repo = ContentRepository(db_session)
    repo.submit_for_approval(content_id)
    pending_edit = client.patch(f"/content/{content_id}", json={"cta": "Edit while pending"})
    assert pending_edit.status_code == 409
    assert pending_edit.json()["error_code"] == "content_edit_locked"

    repo.approve_content(content_id, reviewed_by="Dr. Amol Mourya")
    approved_edit = client.patch(f"/content/{content_id}", json={"cta": "Edit after approval"})
    assert approved_edit.status_code == 409
    assert approved_edit.json()["error_code"] == "content_edit_locked"
