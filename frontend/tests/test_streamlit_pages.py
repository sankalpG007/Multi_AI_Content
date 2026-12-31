"""Streamlit AppTest integration tests across all 7 pages and user workflows."""

import json
from pathlib import Path
from typing import Any, Dict, List

import httpx
import pytest
from streamlit.testing.v1 import AppTest

import api_client

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")

_BUSINESSES = [
    {
        "business_id": "real_estate",
        "company_name": "Real Game Changer by Dr. Amol Mourya",
        "business_types": ["Real estate builder / property developer"],
        "social_accounts": {"instagram": "https://www.instagram.com/realestatewithdr.amol/"},
        "target_market": "Pan India",
        "supported_languages": ["English", "Hindi"],
        "business_goals": ["Brand growth", "Lead generation"],
        "content_categories": ["Property education"],
        "accuracy_guardrails": ["Never invent prices."],
        "verified_knowledge_status": "Pending",
    },
    {
        "business_id": "numerology",
        "company_name": "Megha Maurya - Numerology & Astro",
        "business_types": ["Numerology consultations"],
        "social_accounts": {"instagram": "https://www.instagram.com/meghamaurya001/"},
        "target_market": "Pan India",
        "supported_languages": ["English", "Hindi"],
        "business_goals": ["Brand growth"],
        "content_categories": ["Numerology education"],
        "accuracy_guardrails": ["Traditional beliefs only."],
        "verified_knowledge_status": "Pending",
    },
]

_CHANNELS = [
    {
        "channel_id": "real_estate_instagram",
        "business_id": "real_estate",
        "business_name": "Real Game Changer by Dr. Amol Mourya",
        "platform": "instagram",
        "account_url": "https://www.instagram.com/realestatewithdr.amol/",
        "supported_languages": ["English", "Hindi"],
        "target_market": "Pan India",
        "business_goals": ["Brand growth"],
        "content_formats": ["Reels", "Carousel posts", "Stories", "Static posts"],
        "target_audience": "Pending company confirmation",
        "brand_tone": "Pending brand-guideline review",
        "posting_frequency": "Pending confirmation",
        "visual_guidelines": "Pending asset review",
        "hashtag_and_keyword_guidelines": "Pending research",
        "is_active": True,
    },
    {
        "channel_id": "real_estate_youtube",
        "business_id": "real_estate",
        "business_name": "Real Game Changer by Dr. Amol Mourya",
        "platform": "youtube",
        "account_url": "https://www.youtube.com/@dramolmourya",
        "supported_languages": ["English", "Hindi"],
        "target_market": "Pan India",
        "business_goals": ["Brand growth"],
        "content_formats": ["Long-form videos", "YouTube Shorts", "Community posts"],
        "target_audience": "Pending company confirmation",
        "brand_tone": "Pending brand-guideline review",
        "posting_frequency": "Pending confirmation",
        "visual_guidelines": "Pending asset review",
        "hashtag_and_keyword_guidelines": "Pending research",
        "is_active": True,
    },
    {
        "channel_id": "numerology_instagram",
        "business_id": "numerology",
        "business_name": "Megha Maurya - Numerology & Astro",
        "platform": "instagram",
        "account_url": "https://www.instagram.com/meghamaurya001/",
        "supported_languages": ["English", "Hindi"],
        "target_market": "Pan India",
        "business_goals": ["Brand growth"],
        "content_formats": ["Reels", "Carousel posts", "Stories", "Static posts"],
        "target_audience": "Pending company confirmation",
        "brand_tone": "Pending brand-guideline review",
        "posting_frequency": "Pending confirmation",
        "visual_guidelines": "Pending asset review",
        "hashtag_and_keyword_guidelines": "Pending research",
        "is_active": True,
    },
    {
        "channel_id": "numerology_youtube",
        "business_id": "numerology",
        "business_name": "Megha Maurya - Numerology & Astro",
        "platform": "youtube",
        "account_url": "https://www.youtube.com/@MeghaMauryaNumerologyVaastu",
        "supported_languages": ["English", "Hindi"],
        "target_market": "Pan India",
        "business_goals": ["Brand growth"],
        "content_formats": ["Long-form videos", "YouTube Shorts", "Community posts"],
        "target_audience": "Pending company confirmation",
        "brand_tone": "Pending brand-guideline review",
        "posting_frequency": "Pending confirmation",
        "visual_guidelines": "Pending asset review",
        "hashtag_and_keyword_guidelines": "Pending research",
        "is_active": True,
    },
]


def _make_sample_packages() -> List[Dict[str, Any]]:
    return [
        {
            "id": "pkg-re-1",
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "campaign_id": None,
            "research_id": None,
            "research_ids": [],
            "strategy_id": None,
            "topic": "3 RERA checks before booking a flat in India",
            "objective": "Homebuyer awareness",
            "language": "English",
            "platform": "instagram",
            "content_format": "Reels",
            "hook": "Verify RERA ID first",
            "main_body": "Scene 1: Check state RERA portal.",
            "format_payload": {
                "format_type": "Reels",
                "hook": "Verify RERA ID first",
                "scenes": [
                    {
                        "scene_number": 1,
                        "duration_seconds": 6,
                        "voiceover": "Check state RERA portal.",
                        "on_screen_text": "1. Verify RERA ID",
                        "visual_direction": "Checklist card",
                    }
                ],
                "caption": "Educational checklist.",
                "cta": "Save this post.",
                "hashtags": ["#RERA", "#RealEstateIndia"],
            },
            "caption_or_description": "Educational checklist.",
            "cta": "Save this post.",
            "hashtags_or_keywords": ["#RERA"],
            "visual_prompts": ["Checklist visual"],
            "thumbnail_concept": "3 RERA Checks",
            "source_references": [],
            "claims_requiring_verification": ["Standalone generation note"],
            "qc_status": "PASS",
            "qc_results": {
                "overall_status": "PASS",
                "reviewed_version": 1,
                "provenance_status": "research_backed",
                "deterministic_passed": True,
                "qualitative_review_status": "COMPLETED",
                "qualitative_scores": {"clarity": 9, "hook_strength": 8},
                "overall_score": 85,
                "checks": [
                    {
                        "check_name": "business_channel_ownership",
                        "status": "PASS",
                        "category": "routing_ownership",
                        "severity": "INFO",
                        "affected_field": "channel_id",
                        "detail": "Ownership verified.",
                        "recommendation": None,
                    }
                ],
                "blocking_issues": [],
                "warnings": [],
                "actionable_feedback": ["Keep hook crisp."],
                "verification_requirements": ["Confirm brochure details."],
                "checked_at": "2026-12-02T09:00:00Z",
            },
            "approval_status": "pending_review",
            "reviewer_notes": None,
            "reviewed_by": None,
            "reviewed_at": None,
            "version": 1,
            "created_at": "2026-12-02T09:00:00Z",
            "updated_at": "2026-12-02T09:00:00Z",
        },
        {
            "id": "pkg-num-1",
            "business_id": "numerology",
            "channel_id": "numerology_youtube",
            "campaign_id": None,
            "research_id": None,
            "research_ids": [],
            "strategy_id": None,
            "topic": "Traditional numerology overview",
            "objective": "Education",
            "language": "English",
            "platform": "youtube",
            "content_format": "Long-form videos",
            "hook": "Explore traditional number symbolism",
            "main_body": "Traditional numerology overview script.",
            "format_payload": {
                "format_type": "Long-form videos",
                "title_options": ["Numerology Basics", "Symbolic Numbers", "Intro Guide"],
                "recommended_title": "Numerology Basics",
                "hook": "Explore traditional number symbolism",
                "chapters": [
                    {
                        "chapter_number": 1,
                        "timestamp_hint": "00:00",
                        "title": "Introduction",
                        "key_points": ["Traditional belief perspective"],
                    }
                ],
                "structured_script": [
                    {
                        "section": "Introduction",
                        "spoken_script": "Numerology is explored as a traditional symbolic system.",
                        "b_roll_or_visual_note": "Host in studio",
                        "on_screen_text": "Traditional Symbolic System",
                    }
                ],
                "description": "Educational overview.",
                "keywords": ["traditional numerology"],
                "hashtags": ["#Numerology"],
                "cta": "Subscribe for educational guides.",
                "thumbnail_concept": "Clean typography thumbnail",
                "thumbnail_text": "NUMEROLOGY BASICS",
            },
            "caption_or_description": "Educational overview.",
            "cta": "Subscribe for educational guides.",
            "hashtags_or_keywords": ["traditional numerology"],
            "visual_prompts": ["Studio backdrop"],
            "thumbnail_concept": "Clean typography thumbnail",
            "source_references": [],
            "claims_requiring_verification": ["Confirm course schedule."],
            "qc_status": "NOT_RUN",
            "qc_results": None,
            "approval_status": "draft",
            "reviewer_notes": None,
            "reviewed_by": None,
            "reviewed_at": None,
            "version": 1,
            "created_at": "2026-12-02T08:55:00Z",
            "updated_at": "2026-12-02T08:55:00Z",
        },
    ]


def test_all_seven_pages_and_business_separation(monkeypatch) -> None:
    packages = _make_sample_packages()

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/health":
            return httpx.Response(
                200,
                json={
                    "status": "ok",
                    "app_name": "Multi-Agent AI Marketing Studio",
                    "version": "0.1.0",
                    "database": "connected",
                    "gemini_configured": True,
                    "gemini_model": "gemini-2.5-flash",
                    "tavily_configured": True,
                },
            )
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/campaigns":
            return httpx.Response(200, json={"campaigns": [], "total": 0})
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [p for p in packages if not biz or p["business_id"] == biz]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path.startswith("/content/") and request.method == "GET":
            cid = path.split("/")[-1]
            for p in packages:
                if p["id"] == cid:
                    return httpx.Response(200, json=p)
            return httpx.Response(404, json={"error_code": "content_not_found", "message": "Missing"})
        if path == "/content/generate" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            assert body["business_id"] == "real_estate"
            return httpx.Response(201, json=packages[0])
        return httpx.Response(200, json=packages[0])

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))

    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    assert not at.exception

    # Navigate across all streamlined pages via sidebar nav buttons
    for page_name in (
        "Overview",
        "Create Content",
        "Content Library",
        "Content Details / Editor",
        "Content Calendar",
        "Analytics & Insights",
        "Settings",
    ):
        if page_name == "Content Details / Editor":
            at.sidebar.button(key="nav_Content Library").click()
            at.run()
            assert not at.exception
            at.button(key="lib_open_pkg-re-1").click()
            at.run()
        else:
            at.sidebar.button(key=f"nav_{page_name}").click()
            at.run()
        assert not at.exception, f"Exception on page {page_name}: {at.exception}"
        for md in at.markdown:
            for line in md.value.splitlines():
                if line.lstrip().startswith("<div"):
                    assert not line.startswith("    "), f"Indented HTML block found on {page_name}: {line}"

        if page_name == "Create Content":
            channel_opts = at.selectbox(key="gen_channel_select").options
            assert set(channel_opts) == {
                "real_estate_instagram (Instagram)",
                "real_estate_youtube (Youtube)",
            }
            assert set(at.selectbox(key="gen_format_select").options) == {
                "Reels",
                "Carousel posts",
                "Stories",
                "Static posts",
            }

            at.selectbox(key="gen_channel_select").set_value("real_estate_youtube (Youtube)")
            at.run()
            assert not at.exception
            assert set(at.selectbox(key="gen_format_select").options) == {
                "Long-form videos",
                "YouTube Shorts",
                "Community posts",
            }

            at.selectbox(key="gen_business_select").set_value(
                "Megha Maurya - Numerology & Astro (numerology)"
            )
            at.run()
            assert not at.exception
            assert set(at.selectbox(key="gen_channel_select").options) == {
                "numerology_instagram (Instagram)",
                "numerology_youtube (Youtube)",
            }

            # Test generating content on Create Content page
            at.selectbox(key="gen_business_select").set_value(
                "Real Game Changer by Dr. Amol Mourya (real_estate)"
            )
            at.run()
            at.text_area(key="gen_topic_input").set_value("3 RERA checks before booking")
            at.button(key="gen_submit_btn").click()
            at.run()
            assert not at.exception
            assert any("Generated & persisted" in s.value for s in at.success)

        if page_name == "Content Library":
            at.radio(key="lib_view_mode_radio").set_value("List")
            at.run()
            assert not at.exception

        if page_name == "Settings":
            at.button(key="settings_test_conn").click()
            at.run()
            assert not at.exception
            assert any("Connected to" in s.value for s in at.success)


def test_app_renders_friendly_error_when_backend_disconnected(monkeypatch) -> None:
    def failing_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Connection refused")

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(failing_handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    assert not at.exception
    assert len(at.error) >= 1
    assert "Cannot connect to backend" in at.error[0].value


def test_phase9_guided_workflow_research_strategy_and_regeneration(monkeypatch) -> None:
    packages = _make_sample_packages()
    campaigns_store: List[Dict[str, Any]] = []
    research_store: List[Dict[str, Any]] = []
    strategy_store: List[Dict[str, Any]] = []
    captured_requests: List[tuple[str, str, Dict[str, Any]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/health":
            return httpx.Response(200, json={"status": "ok", "database": "connected", "gemini_configured": True, "tavily_configured": True})
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/topics/validate":
            body = json.loads(request.content.decode("utf-8"))
            captured_requests.append((request.method, path, body))
            if "birth" in body["topic"].lower():
                return httpx.Response(
                    200,
                    json={
                        "business_id": "real_estate",
                        "company_name": "Real Game Changer by Dr. Amol Mourya",
                        "topic": body["topic"],
                        "language": "English",
                        "classification": "unrelated",
                        "is_cross_business_mismatch": True,
                        "detected_other_business_id": "numerology",
                        "can_proceed": False,
                        "requires_warning_confirmation": False,
                        "requires_override": True,
                        "used_llm_classification": False,
                        "reason": "Cross-business mismatch detected.",
                        "suggested_alternatives": ["5 RERA checks before flat purchase"],
                    },
                )
            return httpx.Response(
                200,
                json={
                    "business_id": body["business_id"],
                    "company_name": "Real Game Changer by Dr. Amol Mourya",
                    "topic": body["topic"],
                    "language": body["language"],
                    "classification": "relevant",
                    "is_cross_business_mismatch": False,
                    "detected_other_business_id": None,
                    "can_proceed": True,
                    "requires_warning_confirmation": False,
                    "requires_override": False,
                    "used_llm_classification": False,
                    "reason": "Aligned with Real Estate categories.",
                    "suggested_alternatives": [],
                },
            )
        if path == "/research" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            captured_requests.append((request.method, path, body))
            camp = {
                "id": "camp-p9-1",
                "business_id": body["business_id"],
                "channel_id": body["channel_id"],
                "topic": body["topic"],
                "objective": body.get("objective"),
                "language": body["language"],
                "input_type": "manual",
                "status": "researched",
                "created_at": "2026-12-02T10:00:00Z",
            }
            res = {
                "campaign_id": "camp-p9-1",
                "research_id": "res-p9-1",
                "id": "res-p9-1",
                "business_id": body["business_id"],
                "channel_id": body["channel_id"],
                "topic": body["topic"],
                "language": body["language"],
                "search_query": f"{body['topic']} India real estate guide",
                "research_summary": "Verified public RERA guidelines protect homebuyers.",
                "key_findings": ["State RERA portals display registration timelines."],
                "potential_content_angles": ["5-step RERA verification reel"],
                "relevant_keywords": ["RERA India"],
                "source_references": [
                    {
                        "title": "RERA Portal Guide",
                        "url": "https://example.com/rera-guide",
                        "snippet": "Check project timelines on official state portals.",
                        "score": 0.91,
                    }
                ],
                "claims_requiring_company_verification": ["Verify project RERA registration ID."],
                "research_limitations": ["General regulatory overview only."],
                "created_at": "2026-12-02T10:00:00Z",
            }
            campaigns_store[:] = [camp]
            research_store[:] = [res]
            return httpx.Response(201, json=res)
        if path == "/strategy" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            captured_requests.append((request.method, path, body))
            strat = {
                "strategy_id": "strat-p9-1",
                "id": "strat-p9-1",
                "campaign_id": body["campaign_id"],
                "research_id": body["research_id"],
                "business_id": body["business_id"],
                "channel_id": body["channel_id"],
                "language": body.get("language", "English"),
                "suggested_campaign_themes": ["Transparent Buying"],
                "suggested_target_audience": "First-time flat buyers",
                "target_audience_is_hypothesis": True,
                "campaign_objective": "Educate homebuyers on RERA checks",
                "suggested_content_angles": ["Checklist walkthrough"],
                "recommended_formats": ["Reels"],
                "potential_cta": "Save this post before your site visit.",
                "suggested_keywords": ["RERA checks"],
                "compliance_notes": ["No invented pricing."],
                "created_at": "2026-12-02T10:01:00Z",
            }
            strategy_store[:] = [strat]
            return httpx.Response(201, json=strat)
        if path == "/campaigns":
            return httpx.Response(200, json={"campaigns": campaigns_store, "total": len(campaigns_store)})
        if path.startswith("/campaigns/"):
            return httpx.Response(
                200,
                json={
                    "campaign": campaigns_store[0],
                    "research_results": research_store,
                    "strategies": strategy_store,
                },
            )
        if path == "/content/generate" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            captured_requests.append((request.method, path, body))
            created = dict(packages[0])
            created["campaign_id"] = body.get("campaign_id")
            created["research_id"] = body.get("research_id")
            created["strategy_id"] = body.get("strategy_id")
            created["approval_status"] = "draft"
            created["qc_status"] = "NOT_RUN"
            packages[0] = created
            return httpx.Response(201, json=created)
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [p for p in packages if not biz or p["business_id"] == biz]
            return httpx.Response(200, json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1})
        if path == "/content/pkg-re-1/regenerate-section" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            captured_requests.append((request.method, path, body))
            updated = dict(packages[0])
            updated["version"] = 2
            updated["qc_status"] = "NOT_RUN"
            updated["approval_status"] = "draft"
            updated["hook"] = "Sharper RERA hook v2"
            packages[0] = updated
            return httpx.Response(200, json=updated)
        if path.startswith("/content/") and request.method == "GET":
            return httpx.Response(200, json=packages[0])
        return httpx.Response(200, json=packages[0])

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    at.sidebar.button(key="nav_Create Content").click()
    at.run()

    # 1. Cross-business topic validation shows mismatch error
    at.text_area(key="gen_topic_input").set_value("Birth number 7 compatibility")
    at.button(key="gen_validate_topic_btn").click()
    at.run()
    assert any("Cross-Business Mismatch" in e.value for e in at.error)

    # 2. Relevant topic -> switch to Research + Strategy-Backed -> Run Research -> Run Strategy -> Generate
    at.text_area(key="gen_topic_input").set_value("5 RERA checks before buying a flat")
    at.radio(key="gen_creation_mode").set_value("Research + Strategy-Backed")
    at.run()
    at.button(key="gen_run_research_btn").click()
    at.run()
    assert not at.exception
    at.button(key="gen_run_strategy_btn").click()
    at.run()
    assert not at.exception
    at.button(key="gen_submit_btn").click()
    at.run()
    assert not at.exception

    gen_calls = [req for req in captured_requests if req[1] == "/content/generate"]
    assert gen_calls
    assert gen_calls[-1][2]["research_id"] == "res-p9-1"
    assert gen_calls[-1][2]["strategy_id"] == "strat-p9-1"

    # 3. Navigate to Content Details / Editor and trigger Selective Regeneration
    at.button(key="gen_goto_edit").click()
    at.run()
    assert not at.exception
    at.button(key="regen_submit_btn").click()
    at.run()
    assert not at.exception
    regen_calls = [req for req in captured_requests if req[1] == "/content/pkg-re-1/regenerate-section"]
    assert len(regen_calls) == 1
    assert regen_calls[0][2]["business_id"] == "real_estate"


@pytest.mark.skip(reason="Quality Control and Approval Center removed from sidebar navigation")
def test_qc_auto_push_ready_to_push_and_air_launchpad(monkeypatch) -> None:
    packages = _make_sample_packages()
    draft_pkg = dict(packages[0])
    draft_pkg["id"] = "pkg-re-draft"
    draft_pkg["approval_status"] = "draft"
    draft_pkg["qc_status"] = "NOT_RUN"
    draft_pkg["qc_results"] = None
    store = [draft_pkg]
    seen_calls: List[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        seen_calls.append((request.method, path))
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [p for p in store if not biz or p["business_id"] == biz]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path == "/content/pkg-re-draft" and request.method == "GET":
            return httpx.Response(200, json=store[0])
        if path == "/content/pkg-re-draft/quality-check" and request.method == "POST":
            store[0]["qc_status"] = "PASS"
            store[0]["qc_results"] = packages[0]["qc_results"]
            return httpx.Response(200, json=store[0])
        if path == "/content/pkg-re-draft/submit" and request.method == "POST":
            store[0]["approval_status"] = "pending_review"
            return httpx.Response(200, json=store[0])
        if path == "/content/pkg-re-draft/approve" and request.method == "POST":
            store[0]["approval_status"] = "approved"
            store[0]["reviewed_by"] = "Dr. Amol Mourya"
            return httpx.Response(200, json=store[0])
        return httpx.Response(200, json=store[0])

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()

    # 1. Open Quality Control on draft package and run QC -> auto-submits to Ready to Push
    at.sidebar.button(key="nav_Quality Control").click()
    at.run()
    assert not at.exception
    at.button(key="qc_run_btn").click()
    at.run()
    assert not at.exception
    assert ("POST", "/content/pkg-re-draft/quality-check") in seen_calls
    assert ("POST", "/content/pkg-re-draft/submit") in seen_calls
    assert any("Ready to Push" in s.value for s in at.success)

    # 2. Jump directly via qc_goto_approval_push -> Approve & Prepare to Air -> Air Launchpad
    at.button(key="qc_goto_approval_push").click()
    at.run()
    assert not at.exception
    at.checkbox(key="push_confirm_pkg-re-draft").check()
    at.button(key="push_approve_pkg-re-draft").click()
    at.run()
    assert not at.exception
    assert ("POST", "/content/pkg-re-draft/approve") in seen_calls

    # Launchpad opens automatically after approval -> mark as aired
    at.button(key="air_mark_done_btn").click()
    at.run()
    assert not at.exception
    assert any("Marked as Aired" in s.value for s in at.success)


def test_settings_brand_studio_voice_and_verified_knowledge(monkeypatch) -> None:
    channels_store = [dict(c) for c in _CHANNELS]
    knowledge_store: Dict[str, List[Dict[str, Any]]] = {
        "real_estate": [],
        "numerology": [
            {
                "id": "know-num-1",
                "business_id": "numerology",
                "category": "Consultation & Courses",
                "title": "1:1 Consultation Fee",
                "content": "₹2100 for 45 minutes",
                "source_label": "Studio Rate Card",
                "is_active": True,
            }
        ],
    }
    captured_calls: List[tuple[str, str, Dict[str, Any]]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in channels_store if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path.startswith("/channels/") and request.method == "PATCH":
            ch_id = path.split("/")[-1]
            body = json.loads(request.content.decode("utf-8"))
            captured_calls.append(("PATCH", path, body))
            for ch in channels_store:
                if ch["channel_id"] == ch_id:
                    ch.update(body)
                    return httpx.Response(200, json=ch)
            return httpx.Response(404, json={"error_code": "channel_not_found", "message": "Missing"})
        if path.startswith("/businesses/") and path.endswith("/knowledge") and request.method == "GET":
            biz_id = path.split("/")[2]
            items = knowledge_store.get(biz_id, [])
            return httpx.Response(200, json={"business_id": biz_id, "items": items, "total": len(items)})
        if path.startswith("/businesses/") and path.endswith("/knowledge") and request.method == "POST":
            biz_id = path.split("/")[2]
            body = json.loads(request.content.decode("utf-8"))
            captured_calls.append(("POST", path, body))
            created = {
                "id": f"know-{biz_id}-{len(knowledge_store[biz_id]) + 1}",
                "business_id": biz_id,
                **body,
                "is_active": True,
            }
            knowledge_store[biz_id].append(created)
            return httpx.Response(201, json=created)
        if "/knowledge/" in path and request.method == "DELETE":
            parts = path.split("/")
            biz_id, item_id = parts[2], parts[4]
            captured_calls.append(("DELETE", path, {}))
            knowledge_store[biz_id] = [i for i in knowledge_store[biz_id] if i["id"] != item_id]
            return httpx.Response(200, json={"deleted": True, "id": item_id, "business_id": biz_id})
        if path == "/content" and request.method == "GET":
            return httpx.Response(200, json={"packages": [], "total": 0, "page": 1, "page_size": 20, "total_pages": 1})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    at.sidebar.button(key="nav_Settings").click()
    at.run()
    assert not at.exception

    # Check zero indented HTML blocks
    for md in at.markdown:
        for line in md.value.splitlines():
            if line.lstrip().startswith("<div"):
                assert not line.startswith("    "), f"Indented HTML block found: {line}"

    # 1. Edit Brand Voice for real_estate_instagram and save
    at.text_area(key="ch_tone_real_estate_instagram").set_value("Crisp luxury real estate advisor")
    at.text_input(key="ch_aud_real_estate_instagram").set_value("Pune salaried families & NRI buyers")
    at.button(key="save_ch_real_estate_instagram").click()
    at.run()
    assert not at.exception
    patch_calls = [c for c in captured_calls if c[0] == "PATCH"]
    assert len(patch_calls) == 1
    assert patch_calls[0][2]["brand_tone"] == "Crisp luxury real estate advisor"
    assert any("Saved Instagram channel style" in s.value for s in at.success)

    # 2. Add a Verified Company Fact for real_estate and remove it
    at.selectbox(key="studio_fact_category").set_value("Approved Pricing")
    at.text_input(key="studio_fact_title").set_value("Kharadi 2 BHK Launch Price")
    at.text_area(key="studio_fact_content").set_value("Starting at ₹75 Lakhs excluding stamp duty.")
    at.text_input(key="studio_fact_source").set_value("Q4 Official Price Sheet")
    at.button(key="studio_add_fact_btn").click()
    at.run()
    assert not at.exception
    post_facts = [c for c in captured_calls if c[0] == "POST" and c[1].endswith("/knowledge")]
    assert len(post_facts) == 1
    assert post_facts[0][2]["title"] == "Kharadi 2 BHK Launch Price"
    assert any("Added verified fact" in s.value for s in at.success)

    # Verify newly added fact has a Remove button and deletion works cleanly
    at.button(key="remove_fact_know-real_estate-1").click()
    at.run()
    assert not at.exception
    del_facts = [c for c in captured_calls if c[0] == "DELETE"]
    assert len(del_facts) == 1
    assert len(knowledge_store["real_estate"]) == 0
    assert len(knowledge_store["numerology"]) == 1


def test_create_content_quick_start_and_save_template(monkeypatch) -> None:
    templates_store: List[Dict[str, Any]] = [
        {
            "id": "tpl-re-1",
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "content_format": "YouTube Shorts",
            "language": "Hindi",
            "name": "RERA 60s Hindi Short",
            "topic_prompt": "बुकिंग से पहले 5 जरूरी रेरा जांच",
            "objective": "Educate Hindi homebuyers",
            "target_audience": "First-time flat buyers in Pune",
            "tone_style": "Clear, calm expert guide",
            "creation_mode": "Research-Backed",
        }
    ]
    captured_posts: List[Dict[str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/templates" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [t for t in templates_store if not biz or t["business_id"] == biz]
            return httpx.Response(200, json={"templates": filtered, "total": len(filtered)})
        if path == "/templates" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            captured_posts.append(body)
            created = {"id": f"tpl-custom-{len(templates_store) + 1}", **body}
            templates_store.append(created)
            return httpx.Response(201, json=created)
        if path == "/campaigns":
            return httpx.Response(200, json={"campaigns": [], "total": 0})
        if path == "/content" and request.method == "GET":
            return httpx.Response(200, json={"packages": [], "total": 0, "page": 1, "page_size": 20, "total_pages": 1})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    at.sidebar.button(key="nav_Create Content").click()
    at.run()
    assert not at.exception

    # 1. Apply starter template -> auto-fills channel, format, language, topic, details & mode
    assert any("RERA 60s Hindi Short" in opt for opt in at.selectbox(key="gen_template_select").options)
    at.button(key="gen_apply_template_btn").click()
    at.run()
    assert not at.exception
    assert at.selectbox(key="gen_channel_select").value == "real_estate_youtube"
    assert at.selectbox(key="gen_format_select").value == "YouTube Shorts"
    assert at.selectbox(key="gen_language_select").value == "Hindi"
    assert at.text_area(key="gen_topic_input").value == "बुकिंग से पहले 5 जरूरी रेरा जांच"
    assert at.text_input(key="gen_objective_input").value == "Educate Hindi homebuyers"
    assert at.text_input(key="gen_audience_input").value == "First-time flat buyers in Pune"
    assert at.text_input(key="gen_tone_input").value == "Clear, calm expert guide"
    assert at.radio(key="gen_creation_mode").value == "Research-Backed"
    assert any("Applied template" in s.value for s in at.success)

    # 2. Save current setup as a new custom template
    at.text_input(key="gen_save_template_name").set_value("Custom Hindi Short Setup")
    at.button(key="gen_save_template_btn").click()
    at.run()
    assert not at.exception
    assert len(captured_posts) == 1
    assert captured_posts[0]["business_id"] == "real_estate"
    assert captured_posts[0]["channel_id"] == "real_estate_youtube"
    assert captured_posts[0]["content_format"] == "YouTube Shorts"
    assert captured_posts[0]["language"] == "Hindi"
    assert captured_posts[0]["name"] == "Custom Hindi Short Setup"
    assert any("Saved template" in s.value for s in at.success)
    assert len(at.selectbox(key="gen_template_select").options) == 2


def _tiny_png_bytes() -> bytes:
    import io
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (24, 24), color=(15, 23, 42)).save(buf, format="PNG")
    return buf.getvalue()


def test_content_editor_visual_generation_and_launchpad_display(monkeypatch) -> None:
    png_bytes = _tiny_png_bytes()
    packages = _make_sample_packages()
    packages[0]["approval_status"] = "approved"
    packages[0]["reviewed_by"] = "Dr. Amol Mourya"
    content_assets: List[Dict[str, Any]] = []
    seen_calls: List[tuple[str, str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/templates":
            return httpx.Response(200, json={"templates": [], "total": 0})
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [p for p in packages if not biz or p["business_id"] == biz]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path == "/content/generate" and request.method == "POST":
            return httpx.Response(201, json=packages[0])
        if path == "/content/pkg-re-1" and request.method == "GET":
            return httpx.Response(200, json=packages[0])
        if path == "/content/pkg-re-1/generate-image-prompt" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            seen_calls.append(("POST", path, body))
            return httpx.Response(
                200,
                json={
                    "content_id": "pkg-re-1",
                    "business_id": "real_estate",
                    "visual_type": body.get("visual_type", "generated_visual"),
                    "aspect_ratio": body.get("aspect_ratio", "16:9"),
                    "image_prompt": "Warm architectural twilight apartment cover with clean slate negative space, 16:9",
                    "text_overlay_suggestion": "Check RERA First",
                    "composition_notes": "Keep upper third clear for headline typography.",
                    "avoid_elements": "No unverified prices or RERA IDs.",
                },
            )
        if path == "/businesses/real_estate/assets" and request.method == "POST":
            seen_calls.append(("POST", path, None))
            assert b"pkg-re-1" in request.content
            created = {
                "id": "asset-vis-1",
                "business_id": "real_estate",
                "content_id": "pkg-re-1",
                "asset_kind": "thumbnail",
                "title": "Twilight Apartment Cover",
                "aspect_ratio": "16:9",
                "file_name": "asset-vis-1.png",
                "relative_path": "generated_media/real_estate/asset-vis-1.png",
                "file_url": "/media/asset-vis-1/file",
                "mime_type": "image/png",
                "width": 24,
                "height": 24,
            }
            content_assets[:] = [created]
            return httpx.Response(201, json=created)
        if path == "/content/pkg-re-1/assets" and request.method == "GET":
            seen_calls.append(("GET", path, None))
            return httpx.Response(
                200,
                json={
                    "assets": content_assets,
                    "total": len(content_assets),
                    "business_id": "real_estate",
                    "content_id": "pkg-re-1",
                },
            )
        if path == "/media/asset-vis-1/file" and request.method == "GET":
            seen_calls.append(("GET", path, None))
            return httpx.Response(200, content=png_bytes, headers={"content-type": "image/png"})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()

    # 1. Generate on Create Content -> jump to Visual / Thumbnail studio
    at.sidebar.button(key="nav_Create Content").click()
    at.run()
    at.text_area(key="gen_topic_input").set_value("3 RERA checks before booking")
    at.button(key="gen_submit_btn").click()
    at.run()
    assert not at.exception
    at.button(key="gen_goto_visual").click()
    at.run()
    assert not at.exception

    # 2. Configure & generate Ready-to-Use Image Prompt in Content Details / Editor
    at.selectbox(key="ed_visual_type").set_value("YouTube Thumbnail")
    at.selectbox(key="ed_visual_aspect").set_value("Widescreen 16:9 (YouTube)")
    at.text_input(key="ed_visual_prompt_override").set_value("Modern twilight apartment facade")
    at.button(key="ed_gen_image_prompt_btn").click()
    at.run()
    assert not at.exception

    prompt_calls = [c for c in seen_calls if c[1] == "/content/pkg-re-1/generate-image-prompt"]
    assert len(prompt_calls) == 1
    assert prompt_calls[0][2]["visual_type"] == "thumbnail"
    assert prompt_calls[0][2]["aspect_ratio"] == "16:9"
    assert prompt_calls[0][2]["custom_note"] == "Modern twilight apartment facade"
    assert prompt_calls[0][2]["reference_image_mime_type"] == "image/webp"
    assert len(prompt_calls[0][2]["reference_image_base64"]) > 100
    assert any("Generated YouTube Thumbnail prompt" in s.value for s in at.success)
    assert any("Warm architectural twilight apartment cover" in c.value for c in at.code)
    assert any("Check RERA First" in c.value for c in at.code)

    # Upload the graphic created with that prompt and attach to pkg-re-1
    at.file_uploader(key="ed_upload_visual_file").upload("twilight_cover.png", png_bytes, "image/png")
    at.text_input(key="ed_upload_visual_title").set_value("Twilight Apartment Cover")
    at.button(key="ed_upload_visual_btn").click()
    at.run()
    assert not at.exception
    assert ("GET", "/media/asset-vis-1/file", None) in seen_calls

    # 3. Verify image gallery fetched cleanly in Content Details / Editor and navigate to Content Calendar
    at.button(key="ed_go_cal").click()
    at.run()
    assert not at.exception
    file_fetches = [c for c in seen_calls if c[1] == "/media/asset-vis-1/file"]
    assert len(file_fetches) >= 1


def test_settings_brand_media_upload_listing_and_deletion(monkeypatch) -> None:
    png_bytes = _tiny_png_bytes()
    brand_assets_store: Dict[str, List[Dict[str, Any]]] = {
        "real_estate": [],
        "numerology": [
            {
                "id": "asset-num-logo",
                "business_id": "numerology",
                "asset_kind": "brand_logo",
                "title": "Megha Numerology Emblem",
                "file_name": "asset-num-logo.png",
                "relative_path": "brand_assets/numerology/asset-num-logo.png",
                "file_url": "/media/asset-num-logo/file",
                "mime_type": "image/png",
                "width": 24,
                "height": 24,
            }
        ],
    }
    seen_calls: List[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path.startswith("/businesses/") and path.endswith("/knowledge"):
            return httpx.Response(200, json={"business_id": path.split("/")[2], "items": [], "total": 0})
        if path == "/businesses/real_estate/assets" and request.method == "POST":
            seen_calls.append(("POST", path))
            assert b"brand_logo" in request.content
            created = {
                "id": "asset-re-1",
                "business_id": "real_estate",
                "asset_kind": "brand_logo",
                "title": "RGC Official Mark",
                "file_name": "asset-re-1.png",
                "relative_path": "brand_assets/real_estate/asset-re-1.png",
                "file_url": "/media/asset-re-1/file",
                "mime_type": "image/png",
                "width": 24,
                "height": 24,
            }
            brand_assets_store["real_estate"] = [created]
            return httpx.Response(201, json=created)
        if path.startswith("/businesses/") and path.endswith("/assets") and request.method == "GET":
            biz_id = path.split("/")[2]
            assets = brand_assets_store.get(biz_id, [])
            return httpx.Response(200, json={"assets": assets, "total": len(assets), "business_id": biz_id})
        if path == "/media/asset-re-1/file" and request.method == "GET":
            seen_calls.append(("GET", path))
            return httpx.Response(200, content=png_bytes, headers={"content-type": "image/png"})
        if path == "/media/asset-re-1" and request.method == "DELETE":
            seen_calls.append(("DELETE", path))
            assert params.get("business_id") == "real_estate"
            brand_assets_store["real_estate"] = []
            return httpx.Response(200, json={"deleted": True, "id": "asset-re-1", "business_id": "real_estate"})
        if path == "/content" and request.method == "GET":
            return httpx.Response(200, json={"packages": [], "total": 0, "page": 1, "page_size": 20, "total_pages": 1})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    at.sidebar.button(key="nav_Settings").click()
    at.run()
    assert not at.exception

    # Upload a brand logo in Settings -> Brand Media & Logos
    at.selectbox(key="studio_media_kind").set_value("Brand Logo")
    at.text_input(key="studio_media_title").set_value("RGC Official Mark")
    at.file_uploader(key="studio_media_uploader").upload("rgc_logo.png", png_bytes, "image/png")
    at.button(key="studio_media_upload_btn").click()
    at.run()
    assert not at.exception
    assert ("POST", "/businesses/real_estate/assets") in seen_calls
    assert ("GET", "/media/asset-re-1/file") in seen_calls
    assert any("Uploaded Brand Logo" in s.value for s in at.success)

    # Delete uploaded logo via gallery Remove button (other brand untouched)
    at.button(key="studio_media_rm_asset-re-1").click()
    at.run()
    assert not at.exception
    assert ("DELETE", "/media/asset-re-1") in seen_calls
    assert len(brand_assets_store["real_estate"]) == 0
    assert len(brand_assets_store["numerology"]) == 1


def test_content_editor_image_prompt_error_handling_and_manual_upload(monkeypatch) -> None:
    png_bytes = _tiny_png_bytes()
    packages = _make_sample_packages()
    content_assets: List[Dict[str, Any]] = []
    seen_uploads: List[bytes] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [p for p in packages if not biz or p["business_id"] == biz]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path == "/content/pkg-re-1" and request.method == "GET":
            return httpx.Response(200, json=packages[0])
        if path == "/content/pkg-re-1/generate-image-prompt" and request.method == "POST":
            return httpx.Response(
                502,
                json={
                    "error_code": "gemini_api_error",
                    "service": "gemini",
                    "message": "Temporary upstream error",
                    "retryable": True,
                },
            )
        if path == "/businesses/real_estate/assets" and request.method == "POST":
            seen_uploads.append(request.content)
            assert b"pkg-re-1" in request.content
            created = {
                "id": "asset-manual-1",
                "business_id": "real_estate",
                "content_id": "pkg-re-1",
                "asset_kind": "generated_visual",
                "title": "Canva Carousel Cover",
                "file_name": "asset-manual-1.png",
                "relative_path": "generated_media/real_estate/asset-manual-1.png",
                "file_url": "/media/asset-manual-1/file",
                "mime_type": "image/png",
                "width": 24,
                "height": 24,
            }
            content_assets[:] = [created]
            return httpx.Response(201, json=created)
        if path == "/content/pkg-re-1/assets" and request.method == "GET":
            return httpx.Response(
                200,
                json={"assets": content_assets, "total": len(content_assets)},
            )
        if path == "/media/asset-manual-1/file" and request.method == "GET":
            return httpx.Response(200, content=png_bytes, headers={"content-type": "image/png"})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()

    at.sidebar.button(key="nav_Content Library").click()
    at.run()
    at.button(key="lib_open_pkg-re-1").click()
    at.run()
    assert not at.exception

    # 1. API error on generate-image-prompt renders readable error without crashing
    at.button(key="ed_gen_image_prompt_btn").click()
    at.run()
    assert not at.exception
    assert any("Image prompt generation failed" in e.value for e in at.error)

    # 2. Upload Canva/manual graphic directly onto this content package
    at.file_uploader(key="ed_upload_visual_file").upload("canva_cover.png", png_bytes, "image/png")
    at.text_input(key="ed_upload_visual_title").set_value("Canva Carousel Cover")
    at.button(key="ed_upload_visual_btn").click()
    at.run()
    assert not at.exception
    assert len(seen_uploads) == 1
    assert any("Attached graphic: Canva Carousel Cover" in s.value for s in at.success)


@pytest.mark.skip(reason="Approval Center removed from sidebar navigation; safe delete tested in Content Library")
def test_approval_center_safe_delete_ready_and_draft_tabs(monkeypatch) -> None:
    packages = _make_sample_packages()
    ready_pkg = dict(packages[0])
    ready_pkg["id"] = "pkg-re-ready"
    ready_pkg["approval_status"] = "approved"
    ready_pkg["reviewed_by"] = "Dr. Amol Mourya"

    draft_pkg = dict(packages[0])
    draft_pkg["id"] = "pkg-re-draft"
    draft_pkg["topic"] = "Draft Post to Delete"
    draft_pkg["approval_status"] = "draft"
    draft_pkg["qc_status"] = "NOT_RUN"
    draft_pkg["qc_results"] = None

    store: List[Dict[str, Any]] = [ready_pkg, draft_pkg]
    deleted_calls: List[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [p for p in store if not biz or p["business_id"] == biz]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path.startswith("/content/") and request.method == "DELETE":
            cid = path.split("/")[-1]
            biz = params.get("business_id", "")
            deleted_calls.append((cid, biz))
            store[:] = [p for p in store if p["id"] != cid]
            return httpx.Response(200, json={"status": "deleted", "content_id": cid})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    at.sidebar.button(key="nav_Approval Center").click()
    at.run()
    assert not at.exception

    # 1. Draft tab: click Delete -> Cancel leaves item untouched
    at.button(key="ac_del_init_pkg-re-draft").click()
    at.run()
    assert not at.exception
    at.button(key="ac_del_cancel_pkg-re-draft").click()
    at.run()
    assert len(deleted_calls) == 0
    assert len(store) == 2

    # 2. Draft tab: click Delete -> Confirm Delete calls DELETE /content/pkg-re-draft
    at.button(key="ac_del_init_pkg-re-draft").click()
    at.run()
    at.button(key="ac_del_confirm_pkg-re-draft").click()
    at.run()
    assert not at.exception
    assert ("pkg-re-draft", "real_estate") in deleted_calls
    assert any("permanently deleted" in s.value for s in at.success)

    # 3. Ready to Push tab: click Delete -> Confirm Delete calls DELETE /content/pkg-re-ready
    at.button(key="ac_del_init_pkg-re-ready").click()
    at.run()
    at.button(key="ac_del_confirm_pkg-re-ready").click()
    at.run()
    assert not at.exception
    assert ("pkg-re-ready", "real_estate") in deleted_calls
    assert len(store) == 0


@pytest.mark.skip(reason="Approval Center removed from sidebar navigation")
def test_approval_center_schedule_and_content_calendar_workflow(monkeypatch) -> None:
    packages = _make_sample_packages()
    re_app = dict(packages[0])
    re_app["id"] = "pkg-re-app"
    re_app["approval_status"] = "approved"
    re_app["reviewed_by"] = "Dr. Amol Mourya"

    num_app = dict(packages[1])
    num_app["id"] = "pkg-num-app"
    num_app["approval_status"] = "approved"
    num_app["reviewed_by"] = "Megha Maurya"

    store = [re_app, num_app]
    schedules_store: List[Dict[str, Any]] = []
    seen_calls: List[tuple[str, str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            app_status = params.get("approval_status")
            filtered = [
                p
                for p in store
                if (not biz or p["business_id"] == biz)
                and (not app_status or p["approval_status"] == app_status)
            ]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path == "/content/pkg-re-app/assets" and request.method == "GET":
            return httpx.Response(200, json={"assets": [], "total": 0})
        if path == "/schedules" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            seen_calls.append(("POST", path, body))
            pkg = next(p for p in store if p["id"] == body["content_id"])
            created = {
                "id": f"sched-{len(schedules_store) + 1}",
                "business_id": body["business_id"],
                "channel_id": body["channel_id"],
                "content_id": body["content_id"],
                "scheduled_for": body["scheduled_for"],
                "timezone_label": body.get("timezone_label", "Asia/Kolkata"),
                "status": "scheduled",
                "schedule_note": body.get("schedule_note"),
                "created_by": body.get("created_by", "Content Studio User"),
                "created_at": "2026-12-03T10:00:00Z",
                "updated_at": "2026-12-03T10:00:00Z",
                "content_title": pkg["topic"],
                "content_format": pkg["content_format"],
                "language": pkg["language"],
                "platform": pkg["platform"],
            }
            schedules_store[:] = [s for s in schedules_store if s["content_id"] != body["content_id"]] + [created]
            return httpx.Response(201, json=created)
        if path == "/schedules" and request.method == "GET":
            biz = params.get("business_id")
            st_filter = params.get("status")
            filtered = [
                s
                for s in schedules_store
                if (not biz or s["business_id"] == biz) and (not st_filter or s["status"] == st_filter)
            ]
            return httpx.Response(200, json={"schedules": filtered, "total": len(filtered)})
        if path.startswith("/schedules/") and request.method == "PATCH":
            sid = path.split("/")[-1]
            body = json.loads(request.content.decode("utf-8"))
            seen_calls.append(("PATCH", path, body))
            for s in schedules_store:
                if s["id"] == sid:
                    s.update(body)
                    return httpx.Response(200, json=s)
            return httpx.Response(404, json={"error_code": "schedule_not_found", "message": "Missing"})
        if path.startswith("/schedules/") and request.method == "DELETE":
            sid = path.split("/")[-1]
            seen_calls.append(("DELETE", path, params))
            schedules_store[:] = [s for s in schedules_store if s["id"] != sid]
            return httpx.Response(200, json={"deleted": True, "id": sid})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()

    # 1. Schedule approved post directly inside Approval Center
    at.sidebar.button(key="nav_Approval Center").click()
    at.run()
    assert not at.exception
    at.text_input(key="push_sched_note_pkg-re-app").set_value("Morning RERA feature")
    at.button(key="push_sched_btn_pkg-re-app").click()
    at.run()
    assert not at.exception
    sched_posts = [c for c in seen_calls if c[0] == "POST"]
    assert len(sched_posts) == 1
    assert sched_posts[0][2]["content_id"] == "pkg-re-app"
    assert sched_posts[0][2]["timezone_label"] == "Asia/Kolkata"
    assert any("Scheduled" in s.value for s in at.success)

    # 2. Jump directly to Content Calendar page via "View Content Calendar"
    at.button(key="push_view_cal_pkg-re-app").click()
    at.run()
    assert not at.exception
    for md in at.markdown:
        for line in md.value.splitlines():
            if line.lstrip().startswith("<div"):
                assert not line.startswith("    "), f"Indented HTML block found on Content Calendar: {line}"

    # 3. Mark scheduled post as Aired in Content Calendar
    at.button(key="cal_aired_sched-1").click()
    at.run()
    assert not at.exception
    patch_calls = [c for c in seen_calls if c[0] == "PATCH"]
    assert len(patch_calls) == 1
    assert patch_calls[0][2]["status"] == "aired"

    # 4. Jump from Content Calendar -> Air Launchpad in Approval Center
    at.button(key="cal_launch_sched-1").click()
    at.run()
    assert not at.exception
    assert at.button(key="air_mark_done_btn") is not None

    # 5. Navigate back to Content Calendar via sidebar, schedule via top bar, and remove item
    at.sidebar.button(key="nav_Content Calendar").click()
    at.run()
    at.text_input(key="cal_add_note").set_value("Weekend recap slot")
    at.button(key="cal_add_submit_btn").click()
    at.run()
    assert not at.exception
    new_sid = schedules_store[0]["id"]
    at.button(key=f"cal_remove_{new_sid}").click()
    at.run()
    assert not at.exception
    assert len(schedules_store) == 0


@pytest.mark.skip(reason="Approval Center launchpad shortcut removed from sidebar navigation")
def test_phase14_analytics_dashboard_and_metric_logging(monkeypatch) -> None:
    packages = _make_sample_packages()
    re_app = dict(packages[0])
    re_app["id"] = "pkg-re-app"
    re_app["approval_status"] = "approved"
    re_app["reviewed_by"] = "Dr. Amol Mourya"

    num_app = dict(packages[1])
    num_app["id"] = "pkg-num-app"
    num_app["approval_status"] = "approved"
    num_app["reviewed_by"] = "Megha Maurya"

    store = [re_app, num_app]
    metrics_store: List[Dict[str, Any]] = []
    seen_calls: List[tuple[str, str, Any]] = []
    schedules_store: List[Dict[str, Any]] = [
        {
            "id": "sched-1",
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_id": "pkg-re-app",
            "scheduled_for": "2026-12-10T10:00:00+05:30",
            "timezone_label": "Asia/Kolkata",
            "status": "scheduled",
            "schedule_note": "Morning RERA post",
            "created_by": "Dr. Amol Mourya",
            "created_at": "2026-12-03T10:00:00Z",
            "updated_at": "2026-12-03T10:00:00Z",
            "content_title": re_app["topic"],
            "content_format": re_app["content_format"],
            "language": re_app["language"],
            "platform": re_app["platform"],
        }
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content" and request.method == "GET":
            biz = params.get("business_id")
            app_status = params.get("approval_status")
            filtered = [
                p
                for p in store
                if (not biz or p["business_id"] == biz)
                and (not app_status or p["approval_status"] == app_status)
            ]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path == "/content/pkg-re-app/assets" and request.method == "GET":
            return httpx.Response(200, json={"assets": [], "total": 0})
        if path == "/schedules" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [s for s in schedules_store if not biz or s["business_id"] == biz]
            return httpx.Response(200, json={"schedules": filtered, "total": len(filtered)})
        if path == "/analytics/metrics" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            seen_calls.append(("POST", path, body))
            pkg = next(p for p in store if p["id"] == body["content_id"])
            engagements = int(body.get("likes", 0)) + int(body.get("comments", 0)) + int(body.get("saves", 0)) + int(body.get("shares", 0))
            denom = int(body.get("reach", 0)) or int(body.get("views", 0)) or 1
            er = round((engagements / denom) * 100.0, 2)
            row = {
                "id": "metric-1",
                **body,
                "platform": pkg["platform"],
                "engagement_rate": er,
                "content_title": pkg["topic"],
                "topic": pkg["topic"],
                "content_format": pkg["content_format"],
                "language": pkg["language"],
            }
            metrics_store[:] = [m for m in metrics_store if m["content_id"] != body["content_id"]] + [row]
            return httpx.Response(201, json=row)
        if path == "/analytics/metrics" and request.method == "GET":
            biz = params.get("business_id")
            filtered = [m for m in metrics_store if not biz or m["business_id"] == biz]
            return httpx.Response(200, json={"metrics": filtered, "total": len(filtered)})
        if path == "/analytics/overview" and request.method == "GET":
            biz = params.get("business_id")
            seen_calls.append(("GET", path, params))
            scoped = [m for m in metrics_store if not biz or m["business_id"] == biz]
            total_views = sum(int(m.get("views", 0)) for m in scoped)
            total_reach = sum(int(m.get("reach", 0)) for m in scoped)
            total_eng = sum(
                int(m.get("likes", 0)) + int(m.get("comments", 0)) + int(m.get("saves", 0)) + int(m.get("shares", 0))
                for m in scoped
            )
            avg_er = round(sum(float(m.get("engagement_rate", 0.0)) for m in scoped) / len(scoped), 2) if scoped else 0.0
            return httpx.Response(
                200,
                json={
                    "business_id": biz or "all",
                    "total_posts_tracked": len(scoped),
                    "total_views": total_views,
                    "total_reach": total_reach,
                    "total_engagements": total_eng,
                    "avg_engagement_rate": avg_er,
                    "channel_breakdown": [
                        {
                            "channel_id": "real_estate_instagram",
                            "platform": "instagram",
                            "posts_tracked": len(scoped),
                            "total_views": total_views,
                            "total_reach": total_reach,
                            "total_engagements": total_eng,
                            "avg_engagement_rate": avg_er,
                        }
                    ]
                    if scoped
                    else [],
                    "top_performing_posts": [
                        {
                            "content_id": m["content_id"],
                            "title": m["content_title"],
                            "topic": m["topic"],
                            "content_format": m["content_format"],
                            "channel_id": m["channel_id"],
                            "platform": m["platform"],
                            "views": m["views"],
                            "reach": m["reach"],
                            "engagement_rate": m["engagement_rate"],
                            "win_reason": m.get("performance_note") or "High save-to-reach ratio",
                        }
                        for m in scoped
                    ],
                    "winning_formats": [
                        {
                            "content_format": "reel",
                            "posts_tracked": len(scoped),
                            "total_views": total_views,
                            "total_engagements": total_eng,
                            "avg_engagement_rate": avg_er,
                        }
                    ]
                    if scoped
                    else [],
                    "strategy_feedback_summary": (
                        "Double down on RERA checklist reels; strong saves drove 15.0% ER."
                        if scoped
                        else "No tracked performance data yet."
                    ),
                },
            )
        if path.startswith("/analytics/metrics/") and request.method == "DELETE":
            mid = path.split("/")[-1]
            seen_calls.append(("DELETE", path, params))
            metrics_store[:] = [m for m in metrics_store if m["id"] != mid]
            return httpx.Response(200, json={"deleted": True, "id": mid})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()

    # 1. Open Air Launchpad in Approval Center and log post results directly
    at.sidebar.button(key="nav_Approval Center").click()
    at.run()
    assert not at.exception
    at.button(key="push_air_open_pkg-re-app").click()
    at.run()
    assert not at.exception
    at.number_input(key="air_m_views_pkg-re-app").set_value(1000)
    at.number_input(key="air_m_reach_pkg-re-app").set_value(800)
    at.number_input(key="air_m_likes_pkg-re-app").set_value(100)
    at.number_input(key="air_m_saves_pkg-re-app").set_value(20)
    at.text_input(key="air_m_note_pkg-re-app").set_value("Strong RERA hook")
    at.button(key="air_m_save_pkg-re-app").click()
    at.run()
    assert not at.exception
    metric_posts = [c for c in seen_calls if c[0] == "POST" and c[1] == "/analytics/metrics"]
    assert len(metric_posts) == 1
    assert metric_posts[0][2]["views"] == 1000
    assert metric_posts[0][2]["reach"] == 800
    assert metric_posts[0][2]["saves"] == 20
    assert any("15.00%" in s.value for s in at.success)

    # 2. Jump from Content Calendar -> Analytics & Insights via "Log Results"
    at.sidebar.button(key="nav_Content Calendar").click()
    at.run()
    assert not at.exception
    at.button(key="cal_log_sched-1").click()
    at.run()
    assert not at.exception
    assert at.session_state["current_page"] == "Analytics & Insights"
    assert at.session_state["analytics_selected_content_id"] == "pkg-re-app"

    # Verify zero indented HTML blocks on Analytics & Insights and strategy summary shown
    all_md = "\n".join(m.value for m in at.markdown)
    assert "Double down on RERA checklist reels" in all_md
    for md in at.markdown:
        for line in md.value.splitlines():
            if line.lstrip().startswith("<div"):
                assert not line.startswith("    "), f"Indented HTML block found on Analytics page: {line}"

    # 3. Switch scope to All Businesses and inspect overview call
    at.radio(key="analytics_scope_mode").set_value("All Businesses")
    at.run()
    assert not at.exception
    overview_calls = [c for c in seen_calls if c[0] == "GET" and c[1] == "/analytics/overview"]
    assert any(c[2] == {} for c in overview_calls)

    # 4. Update metric on Analytics page, then remove it
    at.radio(key="analytics_scope_mode").set_value("Current Workspace")
    at.run()
    at.number_input(key="analytics_log_views").set_value(1200)
    at.button(key="analytics_log_save_btn").click()
    at.run()
    assert not at.exception
    assert metrics_store[0]["views"] == 1200

    at.button(key="analytics_del_metric-1").click()
    at.run()
    assert not at.exception
    assert len(metrics_store) == 0

    # 5. Click "Run Strategy Using Winning Topics" -> Create Content (Research + Strategy-Backed)
    at.button(key="analytics_run_strategy_btn").click()
    at.run()
    assert not at.exception
    assert at.session_state["current_page"] == "Create Content"
    assert at.session_state["gen_creation_mode"] == "Research + Strategy-Backed"


def test_neo_brutalist_creator_studio_theme_and_layout(monkeypatch) -> None:
    import styles

    css = styles.DESIGN_SYSTEM_CSS
    for token in (
        "#FAF8F2",
        "#FFE033",
        "#2B8CFF",
        "#1ED760",
        "#F04438",
        "#161616",
        "Space Grotesk",
        "Plus Jakarta Sans",
        "16.5px",
        "38px",
        "4px 4px 0px #111111",
        "padding-top: 5rem !important",
        "stMainBlockContainer",
        "max-width: 1320px !important",
        "background: transparent !important",
        "[data-baseweb=\"tab-list\"] button[data-baseweb=\"tab\"] p",
        "quick-idea-card",
        "st-key-gen_quick_idea_",
    ):
        assert token in css, f"Missing Neo-Brutalist token {token!r} in DESIGN_SYSTEM_CSS"
    assert "#0B0F19" not in css

    packages = _make_sample_packages()

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content":
            biz = params.get("business_id")
            filtered = [p for p in packages if not biz or p["business_id"] == biz]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path.startswith("/content/") and path.endswith("/assets"):
            return httpx.Response(200, json={"assets": [], "total": 0})
        if path.startswith("/content/"):
            cid = path.split("/")[-1]
            for p in packages:
                if p["id"] == cid:
                    return httpx.Response(200, json=p)
        if path == "/schedules":
            return httpx.Response(200, json={"schedules": [], "total": 0})
        if path == "/analytics/metrics":
            return httpx.Response(200, json={"metrics": [], "total": 0})
        if path == "/analytics/overview":
            return httpx.Response(
                200,
                json={
                    "business_id": params.get("business_id", "all"),
                    "total_posts_tracked": 0,
                    "total_views": 0,
                    "total_reach": 0,
                    "total_engagements": 0,
                    "avg_engagement_rate": 0.0,
                    "channel_breakdown": [],
                    "top_performing_posts": [],
                    "winning_formats": [],
                    "strategy_feedback_summary": "Ready for performance insights.",
                },
            )
        if path.endswith("/templates") or path.endswith("/knowledge") or path.endswith("/assets"):
            return httpx.Response(200, json={"templates": [], "items": [], "assets": [], "total": 0})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()
    assert not at.exception

    sidebar_md = "\n".join(m.value for m in at.sidebar.markdown)
    assert "sb-cta-card" in sidebar_md
    assert "Create Something Amazing" in sidebar_md

    overview_md = "\n".join(m.value for m in at.markdown)
    for expected_cls in (
        "brutal-hero-grid",
        "brutal-hero-main",
        "brutal-hero-cta",
        "CREATE · EDIT · PUSH TO AIR →",
        "brutal-kpi-yellow",
        "brutal-kpi-blue",
        "brutal-kpi-green",
        "brutal-kpi-red",
        "Latest Content",
        "Creator Quick Tools",
        "Brand Safety &amp; Accuracy Guardrails",
    ):
        assert expected_cls in overview_md, f"Expected {expected_cls!r} in Overview HTML"

    # Quick Tools navigation button check + all pages zero indented HTML check
    for nav_key in (
        "nav_Overview",
        "nav_Create Content",
        "nav_Content Library",
        "nav_Content Calendar",
        "nav_Analytics & Insights",
        "nav_Settings",
    ):
        at.sidebar.button(key=nav_key).click()
        at.run()
        assert not at.exception, f"Exception on {nav_key}: {at.exception}"
        for md in at.markdown:
            for line in md.value.splitlines():
                if line.lstrip().startswith("<div"):
                    assert not line.startswith("    "), f"Indented HTML block on {nav_key}: {line}"
        if nav_key == "nav_Create Content":
            gen_md = "\n".join(m.value for m in at.markdown)
            assert "quick-idea-card" in gen_md
            assert "step-header-row" in gen_md
            assert at.button(key="gen_quick_idea_0").label == "Use This Topic →"


def test_hinglish_selector_library_filter_and_safe_delete(monkeypatch) -> None:
    packages = _make_sample_packages()
    hinglish_pkg = dict(packages[0])
    hinglish_pkg["id"] = "pkg-re-hinglish"
    hinglish_pkg["language"] = "Hinglish"
    hinglish_pkg["topic"] = "RERA verification ke 3 zaroori steps"
    hinglish_pkg["hook"] = "Aaj hum baat karenge RERA verification ke 3 sabse zaroori steps ke baare mein"

    store = [dict(packages[0]), hinglish_pkg]
    seen_calls: List[tuple[str, str, Any]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content" and request.method == "GET":
            seen_calls.append(("GET", path, params))
            biz = params.get("business_id")
            lang = params.get("language")
            filtered = [
                p
                for p in store
                if (not biz or p["business_id"] == biz)
                and (not lang or str(p.get("language", "")).lower() == str(lang).lower())
            ]
            return httpx.Response(
                200,
                json={"packages": filtered, "total": len(filtered), "page": 1, "page_size": 20, "total_pages": 1},
            )
        if path == "/content/generate" and request.method == "POST":
            body = json.loads(request.content.decode("utf-8"))
            seen_calls.append(("POST", path, body))
            created = dict(hinglish_pkg)
            created["id"] = "pkg-re-hinglish-new"
            created["language"] = body["language"]
            created["topic"] = body["topic"]
            store.append(created)
            return httpx.Response(201, json=created)
        if path.startswith("/content/") and request.method == "DELETE":
            pid = path.split("/")[-1]
            seen_calls.append(("DELETE", path, params))
            store[:] = [p for p in store if p["id"] != pid]
            return httpx.Response(200, json={"status": "deleted", "content_id": pid})
        if path.startswith("/content/") and request.method == "GET":
            pid = path.split("/")[-1]
            for p in store:
                if p["id"] == pid:
                    return httpx.Response(200, json=p)
            return httpx.Response(404, json={"error_code": "content_not_found", "message": "Missing"})
        if path.endswith("/templates"):
            return httpx.Response(200, json={"templates": [], "total": 0})
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    at = AppTest.from_file(APP_PATH, default_timeout=15)
    at.run()
    if not at.sidebar.button and len(at.button) >= 2:
        at.button(key="ws_select_real_estate").click()
        at.run()

    # 1. Create Content shows Hinglish option + helper note and posts language="Hinglish"
    at.sidebar.button(key="nav_Create Content").click()
    at.run()
    assert not at.exception
    lang_opts = at.selectbox(key="gen_language_select").options
    assert "Hinglish" in lang_opts
    assert any("Hindi written in English letters" in c.value for c in at.caption)
    at.selectbox(key="gen_language_select").set_value("Hinglish")
    at.text_area(key="gen_topic_input").set_value("RERA verification ke 3 zaroori steps")
    at.button(key="gen_submit_btn").click()
    at.run()
    assert not at.exception
    gen_posts = [c for c in seen_calls if c[0] == "POST" and c[1] == "/content/generate"]
    assert len(gen_posts) == 1
    assert gen_posts[0][2]["language"] == "Hinglish"

    # 2. Content Library filters by Hinglish and shows Hinglish badge
    at.sidebar.button(key="nav_Content Library").click()
    at.run()
    assert not at.exception
    assert "Hinglish" in at.selectbox(key="lib_lang_filter").options
    at.selectbox(key="lib_lang_filter").set_value("Hinglish")
    at.run()
    assert not at.exception
    lib_gets = [c for c in seen_calls if c[0] == "GET" and c[2].get("language") == "Hinglish"]
    assert len(lib_gets) >= 1
    lib_md = "\n".join(m.value for m in at.markdown)
    assert "Hinglish" in lib_md

    # 3. Safe 2-step delete from Content Library
    at.button(key="lib_del_init_pkg-re-hinglish").click()
    at.run()
    assert not at.exception
    assert any("Delete this content package permanently" in w.value for w in at.warning)
    at.button(key="lib_del_confirm_pkg-re-hinglish").click()
    at.run()
    assert not at.exception
    del_calls = [c for c in seen_calls if c[0] == "DELETE"]
    assert len(del_calls) == 1
    assert del_calls[0][1] == "/content/pkg-re-hinglish"
    assert del_calls[0][2] == {"business_id": "real_estate"}
    assert all(p["id"] != "pkg-re-hinglish" for p in store)
    assert any("permanently deleted" in s.value for s in at.success)


def test_optional_passcode_gate_and_root_entrypoint(monkeypatch) -> None:
    packages = _make_sample_packages()

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        params = dict(request.url.params)
        if path == "/businesses":
            return httpx.Response(200, json={"businesses": _BUSINESSES, "total": 2})
        if path == "/channels":
            biz = params.get("business_id")
            chs = [c for c in _CHANNELS if not biz or c["business_id"] == biz]
            return httpx.Response(200, json={"channels": chs, "total": len(chs)})
        if path == "/content":
            return httpx.Response(
                200,
                json={"packages": packages, "total": len(packages), "page": 1, "page_size": 20, "total_pages": 1},
            )
        return httpx.Response(200, json={})

    monkeypatch.setattr(api_client, "_DEFAULT_TRANSPORT", httpx.MockTransport(handler))
    monkeypatch.setenv("APP_ACCESS_PASSCODE", "rgc-team-2026")
    monkeypatch.delenv("AUTO_START_BACKEND", raising=False)
    monkeypatch.delenv("EMBED_BACKEND", raising=False)

    root_entry = str(Path(APP_PATH).resolve().parent.parent / "streamlit_app.py")
    at = AppTest.from_file(root_entry, default_timeout=15)
    at.run()
    assert not at.exception

    # Studio navigation blocked until passcode unlocked
    assert len(at.sidebar.button) == 0
    assert any("Team Access" in m.value for m in at.markdown)

    # Wrong passcode shows error and stays locked
    at.text_input(key="studio_passcode_input").set_value("wrong-pass")
    at.button(key="studio_passcode_unlock_btn").click()
    at.run()
    assert not at.exception
    assert any("Incorrect passcode" in e.value for e in at.error)
    assert len(at.sidebar.button) == 0

    # Correct passcode unlocks gate -> Workspace Selector Gate shown before studio
    at.text_input(key="studio_passcode_input").set_value("rgc-team-2026")
    at.button(key="studio_passcode_unlock_btn").click()
    at.run()
    assert not at.exception
    assert at.session_state["studio_passcode_unlocked"] is True
    assert len(at.sidebar.button) == 0
    assert any("Choose Your Workspace" in m.value for m in at.markdown)

    # Selecting Dr. Amol Mourya unlocks the main studio locked to real_estate
    at.button(key="ws_select_real_estate").click()
    at.run()
    assert not at.exception
    assert at.session_state["selected_workspace_id"] == "real_estate"
    assert at.session_state["active_business_id"] == "real_estate"
    assert at.session_state["selected_workspace_label"] == "Dr. Amol Mourya"
    assert len(at.sidebar.button) >= 6

    # Clicking Switch Workspace clears selected_workspace_id & returns to gate
    at.session_state["gen_topic_input"] = "Stale RE Topic"
    at.sidebar.button(key="sb_switch_workspace_btn").click()
    at.run()
    assert not at.exception
    assert at.session_state["selected_workspace_id"] is None
    assert len(at.sidebar.button) == 0
    assert any("Choose Your Workspace" in m.value for m in at.markdown)

    # Entering Megha Mourya locks studio to numerology with stale state cleared
    at.button(key="ws_select_numerology").click()
    at.run()
    assert not at.exception
    assert at.session_state["selected_workspace_id"] == "numerology"
    assert at.session_state["active_business_id"] == "numerology"
    assert at.session_state["selected_workspace_label"] == "Megha Mourya"
    assert "gen_topic_input" not in at.session_state


def test_embedded_backend_diagnostics_sslmode_and_secret_redaction(monkeypatch) -> None:
    import os
    import sys
    from types import SimpleNamespace
    import streamlit as st

    root_dir = Path(APP_PATH).resolve().parent.parent
    if str(root_dir) not in sys.path:
        sys.path.insert(0, str(root_dir))
    import streamlit_app as root_entry_mod

    # 1. Supabase SSL mode normalization rules
    supa_com = "postgresql://postgres.ref:pw123@aws-0-ap-south-1.pooler.supabase.com:5432/postgres"
    assert root_entry_mod._ensure_supabase_sslmode(supa_com) == f"{supa_com}?sslmode=require"
    supa_co = "postgres://postgres:pw123@db.xyz.supabase.co:5432/postgres?connect_timeout=10"
    assert (
        root_entry_mod._ensure_supabase_sslmode(supa_co)
        == f"{supa_co}&sslmode=require"
    )
    explicit_ssl = f"{supa_com}?sslmode=verify-full"
    assert root_entry_mod._ensure_supabase_sslmode(explicit_ssl) == explicit_ssl
    assert root_entry_mod._ensure_supabase_sslmode("sqlite:///marketing.db") == "sqlite:///marketing.db"

    # 2. _sync_secrets_to_env injects sslmode=require on Supabase DATABASE_URL
    monkeypatch.setenv("DATABASE_URL", supa_com)
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSyExampleSecretToken")
    root_entry_mod._sync_secrets_to_env()
    assert os.environ["DATABASE_URL"].endswith("?sslmode=require")

    # 3. _redact_secrets hides DB password and API key
    sample_tb = (
        f"OperationalError connecting to {supa_com}?sslmode=require with key AIzaSyExampleSecretToken"
    )
    redacted = root_entry_mod._redact_secrets(sample_tb)
    assert "pw123" not in redacted
    assert "AIzaSyExampleSecretToken" not in redacted
    assert "[REDACTED]" in redacted

    # 4. Simulated SystemExit(3) after uvicorn.Config resets logger handlers still captures exc_info
    import logging
    from contextlib import contextmanager
    from types import ModuleType

    @contextmanager
    def _ok_connect():
        yield SimpleNamespace(execute=lambda _stmt: None)

    app_pkg = ModuleType("app")
    app_pkg.__path__ = []
    app_main_mod = ModuleType("app.main")
    app_db_mod = ModuleType("app.database")
    app_db_mod.engine = SimpleNamespace(connect=_ok_connect)
    sqlalchemy_mod = ModuleType("sqlalchemy")
    sqlalchemy_mod.text = lambda sql: sql

    monkeypatch.setitem(sys.modules, "app", app_pkg)
    monkeypatch.setitem(sys.modules, "app.main", app_main_mod)
    monkeypatch.setitem(sys.modules, "app.database", app_db_mod)
    monkeypatch.setitem(sys.modules, "sqlalchemy", sqlalchemy_mod)

    class _FakeConfig:
        def __init__(self, *args, **kwargs) -> None:
            # Mimic real uvicorn.Config dictConfig resetting uvicorn logger handlers.
            logging.getLogger("uvicorn.error").handlers.clear()
            logging.getLogger("uvicorn").handlers.clear()

        def load(self) -> None:
            return None

    class _FailingServer:
        def __init__(self, _config) -> None:
            self.install_signal_handlers = lambda: None

        def run(self) -> None:
            try:
                raise RuntimeError(
                    f"Cannot connect to {supa_com}?sslmode=require using key AIzaSyExampleSecretToken"
                )
            except RuntimeError as err:
                logging.getLogger("uvicorn.error").error(
                    "Traceback during lifespan startup", exc_info=err
                )
                raise SystemExit(3) from err

    fake_uvicorn = SimpleNamespace(Config=_FakeConfig, Server=_FailingServer)
    monkeypatch.setitem(sys.modules, "uvicorn", fake_uvicorn)
    monkeypatch.setenv("AUTO_START_BACKEND", "true")
    monkeypatch.delenv("APP_ACCESS_PASSCODE", raising=False)
    monkeypatch.setattr(
        httpx,
        "get",
        lambda *_a, **_kw: (_ for _ in ()).throw(httpx.ConnectError("connection refused")),
    )
    st.cache_resource.clear()
    try:
        at = AppTest.from_file(str(root_dir / "streamlit_app.py"), default_timeout=15)
        at.run()
        assert not at.exception
        assert len(at.error) == 1
        assert "Embedded FastAPI backend failed to start" in at.error[0].value
        assert len(at.code) >= 1
        diag = at.code[0].value
        assert "Cannot connect to" in diag
        assert "SystemExit: 3" in diag
        assert "pw123" not in diag
        assert "AIzaSyExampleSecretToken" not in diag
        assert "[REDACTED]" in diag
        # Did not silently fall through to render sidebar/studio
        assert len(at.sidebar.button) == 0
    finally:
        st.cache_resource.clear()

    # 5. Preflight SELECT 1 DB error surfaces immediately before uvicorn starts
    @contextmanager
    def _failing_connect():
        raise RuntimeError(
            f"SQLAlchemy preflight failure for {supa_com}?sslmode=require key=AIzaSyExampleSecretToken"
        )
        yield

    app_db_mod.engine = SimpleNamespace(connect=_failing_connect)
    st.cache_resource.clear()
    try:
        at2 = AppTest.from_file(str(root_dir / "streamlit_app.py"), default_timeout=15)
        at2.run()
        assert not at2.exception
        assert len(at2.error) == 1
        assert len(at2.code) >= 1
        preflight_diag = at2.code[0].value
        assert "SQLAlchemy preflight failure" in preflight_diag
        assert "pw123" not in preflight_diag
        assert "AIzaSyExampleSecretToken" not in preflight_diag
        assert "[REDACTED]" in preflight_diag
    finally:
        st.cache_resource.clear()
