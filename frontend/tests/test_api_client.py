"""Unit tests for MarketingStudioApiClient error handling and endpoint contracts."""

import json

import httpx
import pytest

from api_client import ApiError, MarketingStudioApiClient


def _mock_client(handler) -> MarketingStudioApiClient:
    return MarketingStudioApiClient(
        base_url="http://127.0.0.1:8000",
        transport=httpx.MockTransport(handler),
    )


def test_api_client_success_endpoints() -> None:
    seen_requests = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_requests.append((request.method, request.url.path, dict(request.url.params)))
        if request.url.path == "/health":
            return httpx.Response(200, json={"status": "ok", "database": "connected"})
        if request.url.path == "/businesses":
            return httpx.Response(200, json={"businesses": [{"business_id": "real_estate"}], "total": 1})
        if request.url.path == "/channels":
            return httpx.Response(200, json={"channels": [{"channel_id": "real_estate_instagram", "business_id": "real_estate"}], "total": 1})
        if request.url.path == "/content" and request.method == "GET":
            return httpx.Response(200, json={"packages": [], "total": 0, "page": 1, "page_size": 20, "total_pages": 0})
        if request.url.path == "/content/generate" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            assert body["business_id"] == "real_estate"
            return httpx.Response(201, json={"id": "pkg-1", "business_id": "real_estate"})
        if request.url.path == "/content/pkg-1/quality-check":
            return httpx.Response(200, json={"id": "pkg-1", "qc_status": "PASS"})
        if request.url.path == "/content/pkg-1/submit":
            return httpx.Response(200, json={"id": "pkg-1", "approval_status": "pending_review"})
        if request.url.path == "/content/pkg-1/approve":
            return httpx.Response(200, json={"id": "pkg-1", "approval_status": "approved"})
        if request.url.path == "/content/pkg-1/reject":
            return httpx.Response(200, json={"id": "pkg-1", "approval_status": "needs_revision"})
        if request.url.path == "/topics/validate":
            return httpx.Response(200, json={"classification": "relevant", "can_proceed": True})
        if request.url.path == "/campaigns/ideas":
            return httpx.Response(200, json={"ideas": [{"topic": "Idea 1"}]})
        if request.url.path == "/research":
            return httpx.Response(201, json={"research_id": "res-1", "campaign_id": "camp-1"})
        if request.url.path == "/strategy":
            return httpx.Response(201, json={"strategy_id": "strat-1", "campaign_id": "camp-1"})
        if request.url.path == "/content/pkg-1/regenerate-section":
            return httpx.Response(200, json={"id": "pkg-1", "version": 2, "qc_status": "NOT_RUN"})
        return httpx.Response(404, json={"error_code": "not_found", "message": "Not found"})

    client = _mock_client(handler)
    assert client.get_health()["status"] == "ok"
    assert client.get_businesses()[0]["business_id"] == "real_estate"
    assert client.get_channels(business_id="real_estate")[0]["channel_id"] == "real_estate_instagram"
    assert client.list_content(business_id="real_estate", page=1)["total"] == 0
    assert client.generate_content({"business_id": "real_estate"})["id"] == "pkg-1"
    assert client.run_quality_check("pkg-1")["qc_status"] == "PASS"
    assert client.submit_for_approval("pkg-1")["approval_status"] == "pending_review"
    assert client.approve_content("pkg-1", reviewed_by="Dr. Amol")["approval_status"] == "approved"
    assert client.reject_content("pkg-1", reviewed_by="Dr. Amol", reviewer_notes="Fix CTA")["approval_status"] == "needs_revision"
    assert client.validate_topic({"business_id": "real_estate", "topic": "RERA"})["classification"] == "relevant"
    assert client.generate_campaign_ideas({"business_id": "real_estate"})["ideas"][0]["topic"] == "Idea 1"
    assert client.run_research({"business_id": "real_estate"})["research_id"] == "res-1"
    assert client.generate_strategy({"business_id": "real_estate"})["strategy_id"] == "strat-1"
    assert client.regenerate_content_section("pkg-1", {"section": "hook"})["version"] == 2


@pytest.mark.parametrize(
    ("status_code", "payload", "expected_code"),
    [
        (400, {"error_code": "business_channel_mismatch", "message": "Mismatch"}, "business_channel_mismatch"),
        (404, {"error_code": "content_not_found", "message": "Missing"}, "content_not_found"),
        (409, {"error_code": "qc_gate_blocked", "message": "Blocked by QC"}, "qc_gate_blocked"),
        (
            422,
            {
                "error_code": "validation_error",
                "message": "Invalid",
                "errors": [{"loc": ["body", "reviewer_notes"], "msg": "Field required"}],
            },
            "validation_error",
        ),
        (500, {"error_code": "internal_error", "message": "Crash"}, "internal_error"),
    ],
)
def test_api_client_parses_http_errors_cleanly(status_code: int, payload: dict, expected_code: str) -> None:
    def handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(status_code, json=payload)

    client = _mock_client(handler)
    with pytest.raises(ApiError) as exc_info:
        client.get_content("pkg-x")
    assert exc_info.value.status_code == status_code
    assert exc_info.value.error_code == expected_code
    assert exc_info.value.message


def test_api_client_handles_connection_refused_and_timeout() -> None:
    def connect_fail(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    def timeout_fail(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    with pytest.raises(ApiError) as conn_exc:
        _mock_client(connect_fail).get_health()
    assert conn_exc.value.error_code == "connection_refused"

    with pytest.raises(ApiError) as to_exc:
        _mock_client(timeout_fail).get_health()
    assert to_exc.value.error_code == "request_timeout"


def test_api_client_phase10_brand_studio_and_templates() -> None:
    seen_calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_calls.append((request.method, request.url.path, dict(request.url.params)))
        if request.url.path == "/channels/real_estate_instagram" and request.method == "PATCH":
            body = json.loads(request.content.decode("utf-8"))
            assert body == {
                "brand_tone": "Calm luxury advisor",
                "hashtag_and_keyword_guidelines": "#PuneRealEstate",
            }
            return httpx.Response(200, json={"channel_id": "real_estate_instagram", **body})
        if request.url.path == "/businesses/real_estate/knowledge" and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "business_id": "real_estate",
                    "items": [{"id": "know-1", "title": "2 BHK Price", "content": "₹75 Lakhs"}],
                    "total": 1,
                },
            )
        if request.url.path == "/businesses/real_estate/knowledge" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            assert body["title"] == "MahaRERA Registration"
            return httpx.Response(201, json={"id": "know-2", "business_id": "real_estate", **body})
        if request.url.path == "/businesses/real_estate/knowledge/know-1" and request.method == "DELETE":
            return httpx.Response(200, json={"deleted": True, "id": "know-1", "business_id": "real_estate"})
        if request.url.path == "/templates" and request.method == "GET":
            assert dict(request.url.params) == {"business_id": "numerology"}
            return httpx.Response(
                200,
                json={
                    "templates": [
                        {
                            "id": "tpl-1",
                            "business_id": "numerology",
                            "name": "Mulank Reel",
                            "topic_prompt": "Traditional Mulank overview",
                        }
                    ],
                    "total": 1,
                },
            )
        if request.url.path == "/templates" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            assert body["business_id"] == "real_estate"
            return httpx.Response(201, json={"id": "tpl-2", **body})
        if request.url.path == "/templates/tpl-2" and request.method == "DELETE":
            return httpx.Response(200, json={"deleted": True, "id": "tpl-2"})
        return httpx.Response(404, json={"error_code": "not_found", "message": "Missing"})

    client = _mock_client(handler)

    updated = client.update_channel_guidelines(
        "real_estate_instagram",
        {
            "brand_tone": "  Calm luxury advisor ",
            "hashtag_and_keyword_guidelines": "#PuneRealEstate",
            "empty_ignored": "   ",
        },
    )
    assert updated["brand_tone"] == "Calm luxury advisor"

    items = client.list_business_knowledge("real_estate")
    assert len(items) == 1 and items[0]["id"] == "know-1"

    created_fact = client.create_business_knowledge(
        "real_estate",
        {
            "category": "RERA & Legal Approvals",
            "title": "MahaRERA Registration",
            "content": "RERA No: PRM/KA/RERA/1251/001",
        },
    )
    assert created_fact["id"] == "know-2"
    assert client.delete_business_knowledge("real_estate", "know-1")["deleted"] is True

    tpls = client.list_templates(business_id="numerology")
    assert len(tpls) == 1 and tpls[0]["id"] == "tpl-1"

    created_tpl = client.create_template(
        {
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "name": "RERA Checklist",
            "topic_prompt": "5 RERA checks before flat booking",
        }
    )
    assert created_tpl["id"] == "tpl-2"
    assert client.delete_template("tpl-2")["deleted"] is True

    with pytest.raises(ApiError) as missing_exc:
        client.delete_template("nonexistent")
    assert missing_exc.value.status_code == 404


def test_api_client_phase11_visual_and_media_endpoints() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/content/pkg-1/generate-visual" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            assert body == {"visual_type": "thumbnail", "aspect_ratio": "16:9"}
            return httpx.Response(
                201,
                json={"id": "asset-vis-1", "content_id": "pkg-1", "asset_kind": "thumbnail"},
            )
        if path == "/content/pkg-1/generate-image-prompt" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            assert body == {"visual_type": "thumbnail", "aspect_ratio": "16:9", "custom_note": "Bold minimal typography"}
            return httpx.Response(
                200,
                json={
                    "content_id": "pkg-1",
                    "business_id": "real_estate",
                    "visual_type": "thumbnail",
                    "aspect_ratio": "16:9",
                    "image_prompt": "Warm modern architectural apartment thumbnail, 16:9",
                    "text_overlay_suggestion": "Check RERA First",
                    "composition_notes": "Dark slate top strip for clean headline text",
                    "avoid_elements": "No unverified prices or ROI claims",
                },
            )
        if path == "/content/pkg-1/assets" and request.method == "GET":
            return httpx.Response(
                200,
                json={"assets": [{"id": "asset-vis-1", "asset_kind": "thumbnail"}], "total": 1},
            )
        if path == "/businesses/real_estate/assets" and request.method == "POST":
            raw_body = request.content
            assert b"brand_logo" in raw_body
            assert b"RGC Gold Logo" in raw_body
            assert b"FAKEPNGDATA" in raw_body
            return httpx.Response(
                201,
                json={"id": "asset-brand-1", "business_id": "real_estate", "asset_kind": "brand_logo"},
            )
        if path == "/businesses/real_estate/assets" and request.method == "GET":
            return httpx.Response(
                200,
                json={"assets": [{"id": "asset-brand-1", "asset_kind": "brand_logo"}], "total": 1},
            )
        if path == "/media/asset-vis-1/file" and request.method == "GET":
            return httpx.Response(200, content=b"\x89PNG\r\n\x1a\nMOCK", headers={"content-type": "image/png"})
        if path == "/media/asset-brand-1" and request.method == "DELETE":
            assert dict(request.url.params) == {"business_id": "real_estate"}
            return httpx.Response(200, json={"deleted": True, "id": "asset-brand-1", "business_id": "real_estate"})
        return httpx.Response(404, json={"error_code": "media_not_found", "message": "Missing media"})

    client = _mock_client(handler)

    vis = client.generate_content_visual("pkg-1", {"visual_type": "thumbnail", "aspect_ratio": "16:9"})
    assert vis["id"] == "asset-vis-1"
    prompt_res = client.generate_content_image_prompt(
        "pkg-1",
        {"visual_type": "thumbnail", "aspect_ratio": "16:9", "custom_note": "Bold minimal typography"},
    )
    assert prompt_res["aspect_ratio"] == "16:9"
    assert "image_prompt" in prompt_res
    assert client.list_content_assets("pkg-1")[0]["id"] == "asset-vis-1"

    uploaded = client.upload_business_asset(
        "real_estate",
        "logo.png",
        b"FAKEPNGDATA",
        "image/png",
        asset_kind="brand_logo",
        title="RGC Gold Logo",
    )
    assert uploaded["id"] == "asset-brand-1"
    assert client.list_business_assets("real_estate")[0]["id"] == "asset-brand-1"
    assert client.fetch_media_bytes("asset-vis-1").startswith(b"\x89PNG")
    assert client.delete_media_asset("asset-brand-1", "real_estate")["deleted"] is True

    # Direct upload attached to a content_id
    def content_upload_handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/businesses/real_estate/assets"
        raw = request.content
        assert b"pkg-1" in raw
        assert b"generated_visual" in raw
        assert b"Canva Cover" in raw
        return httpx.Response(
            201,
            json={"id": "asset-up-1", "content_id": "pkg-1", "business_id": "real_estate"},
        )

    attached = _mock_client(content_upload_handler).upload_content_asset(
        "pkg-1",
        "real_estate",
        "canva.png",
        b"FAKECANVA",
        "image/png",
        title="Canva Cover",
    )
    assert attached["id"] == "asset-up-1"
    assert attached["content_id"] == "pkg-1"

    with pytest.raises(ApiError) as missing_media:
        client.fetch_media_bytes("missing-asset")
    assert missing_media.value.status_code == 404


def test_api_client_phase12_delete_and_schedules() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/content/pkg-1" and request.method == "DELETE":
            assert params == {"business_id": "real_estate"}
            return httpx.Response(200, json={"status": "deleted", "content_id": "pkg-1"})
        if path == "/schedules" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            if body.get("content_id") == "pkg-draft":
                return httpx.Response(
                    400,
                    json={
                        "error_code": "approval_required_before_scheduling",
                        "message": "Approval required before scheduling.",
                    },
                )
            return httpx.Response(
                201,
                json={"id": "sched-1", "status": "scheduled", **body},
            )
        if path == "/schedules" and request.method == "GET":
            assert params == {"business_id": "real_estate", "status": "scheduled"}
            return httpx.Response(
                200,
                json={
                    "schedules": [
                        {
                            "id": "sched-1",
                            "business_id": "real_estate",
                            "channel_id": "real_estate_instagram",
                            "content_id": "pkg-1",
                            "status": "scheduled",
                        }
                    ],
                    "total": 1,
                },
            )
        if path == "/schedules/sched-1" and request.method == "PATCH":
            body = json.loads(request.content.decode("utf-8"))
            assert body == {"business_id": "real_estate", "status": "aired"}
            return httpx.Response(200, json={"id": "sched-1", "status": "aired"})
        if path == "/schedules/sched-1" and request.method == "DELETE":
            assert params == {"business_id": "real_estate"}
            return httpx.Response(200, json={"deleted": True, "id": "sched-1", "business_id": "real_estate"})
        return httpx.Response(404, json={"error_code": "not_found", "message": "Missing"})

    client = _mock_client(handler)

    assert client.delete_content("pkg-1", "real_estate") == {"status": "deleted", "content_id": "pkg-1"}
    created = client.create_schedule(
        {
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": "pkg-1",
            "scheduled_for": "2026-12-10T10:00:00+05:30",
        }
    )
    assert created["id"] == "sched-1"
    listed = client.list_schedules(business_id="real_estate", status="scheduled")
    assert len(listed) == 1 and listed[0]["id"] == "sched-1"
    assert client.update_schedule("sched-1", {"business_id": "real_estate", "status": "aired"})["status"] == "aired"
    assert client.delete_schedule("sched-1", "real_estate")["deleted"] is True

    with pytest.raises(ApiError) as gate_exc:
        client.create_schedule(
            {
                "business_id": "real_estate",
                "channel_id": "real_estate_instagram",
                "content_id": "pkg-draft",
                "scheduled_for": "2026-12-10T10:00:00+05:30",
            }
        )
    assert gate_exc.value.status_code == 400
    assert gate_exc.value.error_code == "approval_required_before_scheduling"


def test_api_client_phase14_analytics_methods() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/analytics/metrics" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            assert body["content_id"] == "pkg-1"
            assert body["business_id"] == "real_estate"
            return httpx.Response(
                201,
                json={
                    "id": "metric-1",
                    **body,
                    "platform": "instagram",
                    "engagement_rate": 15.0,
                },
            )
        if path == "/analytics/metrics" and request.method == "GET":
            assert params == {
                "business_id": "real_estate",
                "channel_id": "real_estate_instagram",
            }
            return httpx.Response(
                200,
                json={
                    "metrics": [
                        {
                            "id": "metric-1",
                            "business_id": "real_estate",
                            "channel_id": "real_estate_instagram",
                            "content_id": "pkg-1",
                            "views": 1000,
                            "engagement_rate": 15.0,
                        }
                    ],
                    "total": 1,
                },
            )
        if path == "/analytics/overview" and request.method == "GET":
            return httpx.Response(
                200,
                json={
                    "business_id": params.get("business_id", "all"),
                    "total_posts_tracked": 1,
                    "total_views": 1000,
                    "total_reach": 800,
                    "total_engagements": 120,
                    "avg_engagement_rate": 15.0,
                    "channel_breakdown": [],
                    "top_performing_posts": [],
                    "winning_formats": [],
                    "strategy_feedback_summary": "WINNING FORMAT: Instagram Reel.",
                },
            )
        if path == "/analytics/metrics/metric-1" and request.method == "DELETE":
            assert params == {"business_id": "real_estate"}
            return httpx.Response(
                200,
                json={"deleted": True, "id": "metric-1", "business_id": "real_estate"},
            )
        return httpx.Response(404, json={"error_code": "not_found", "message": "Missing"})

    client = _mock_client(handler)

    saved = client.upsert_performance_metric(
        {
            "content_id": "pkg-1",
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "views": 1000,
            "reach": 800,
            "likes": 90,
            "comments": 10,
            "saves": 15,
            "shares": 5,
        }
    )
    assert saved["id"] == "metric-1"
    assert saved["engagement_rate"] == 15.0

    listed = client.list_performance_metrics(
        business_id="real_estate",
        channel_id="real_estate_instagram",
    )
    assert listed["total"] == 1
    assert listed["metrics"][0]["id"] == "metric-1"

    re_overview = client.get_analytics_overview(business_id="real_estate")
    assert re_overview["business_id"] == "real_estate"
    assert re_overview["avg_engagement_rate"] == 15.0

    all_overview = client.get_analytics_overview()
    assert all_overview["business_id"] == "all"

    deleted = client.delete_performance_metric("metric-1", "real_estate")
    assert deleted["deleted"] is True
