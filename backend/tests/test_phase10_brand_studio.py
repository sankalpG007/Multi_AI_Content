"""Phase 10 Stage A tests: Persistent Brand Guidelines, Verified Knowledge Base, Templates, and QC Grounding."""

from sqlalchemy.orm import sessionmaker

from app.agents.instagram_content_agent import _GeminiReelOutput
from app.agents.quality_control_agent import _GeminiQCFinding, _GeminiQCReview
from app.database import init_db, sync_reference_profiles
from app.models.entities import BusinessProfile
from app.schemas.content import InstagramReelScene
from app.schemas.research import SourceReference
from app.services.gemini_service import GeminiService
from tests.conftest import FakeGeminiClient


def _sample_qc_pass_review() -> _GeminiQCReview:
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
                explanation="Clear, compliant educational content aligned with verified company facts.",
                recommendation="Ready for editorial approval.",
            )
        ],
        actionable_feedback=[],
    )


def test_patch_channel_guidelines_persists_across_sync_restart(make_test_client, db_session_factory: sessionmaker):
    client = make_test_client()

    patch_res = client.patch(
        "/channels/real_estate_instagram",
        json={
            "brand_tone": "Crisp luxury advisory tone with zero hype",
            "target_audience": "Salaried tech buyers & NRI families evaluating Pune corridors",
            "posting_frequency": "5 Reels + 2 Carousels per week",
            "visual_guidelines": "Midnight slate typography cards with crisp architectural B-roll",
            "hashtag_and_keyword_guidelines": "#RealGameChanger #PuneRealEstate #RERAVerified",
        },
    )
    assert patch_res.status_code == 200
    updated = patch_res.json()
    assert updated["brand_tone"] == "Crisp luxury advisory tone with zero hype"
    assert updated["target_audience"] == "Salaried tech buyers & NRI families evaluating Pune corridors"
    assert updated["posting_frequency"] == "5 Reels + 2 Carousels per week"
    assert updated["visual_guidelines"] == "Midnight slate typography cards with crisp architectural B-roll"
    assert updated["hashtag_and_keyword_guidelines"] == "#RealGameChanger #PuneRealEstate #RERAVerified"

    # Simulate app startup / DB profile sync: custom settings must NOT be overwritten.
    with db_session_factory() as session:
        biz = session.get(BusinessProfile, "real_estate")
        assert biz is not None
        biz.verified_knowledge_status = "2 verified facts active in Brand Studio"
        session.commit()

    with db_session_factory() as session:
        sync_reference_profiles(session)
        session.commit()

    get_ch = client.get("/channels/real_estate_instagram")
    assert get_ch.status_code == 200
    persisted_ch = get_ch.json()
    assert persisted_ch["brand_tone"] == "Crisp luxury advisory tone with zero hype"
    assert persisted_ch["posting_frequency"] == "5 Reels + 2 Carousels per week"

    businesses = client.get("/businesses").json()["businesses"]
    re_biz = next(b for b in businesses if b["business_id"] == "real_estate")
    assert re_biz["verified_knowledge_status"] == "2 verified facts active in Brand Studio"

    # Error handling for unknown channel and empty PATCH body
    assert client.patch("/channels/nonexistent_ch", json={"brand_tone": "Test"}).status_code == 404
    assert client.patch("/channels/real_estate_instagram", json={}).status_code == 422


def test_business_knowledge_crud_and_strict_business_isolation(make_test_client):
    client = make_test_client()

    # Unknown business returns 404
    assert client.get("/businesses/unknown_biz/knowledge").status_code == 404

    # Create knowledge item for real_estate
    create_re = client.post(
        "/businesses/real_estate/knowledge",
        json={
            "category": "Approved Pricing",
            "title": "Kharadi 2 BHK Starting Price",
            "content": "Approved launch pricing starts at ₹75 Lakhs (all-inclusive excluding stamp duty).",
            "source_label": "Q4 Price Sheet",
        },
    )
    assert create_re.status_code == 201
    re_item = create_re.json()
    assert re_item["business_id"] == "real_estate"
    assert re_item["category"] == "Approved Pricing"

    # Create knowledge item for numerology
    create_num = client.post(
        "/businesses/numerology/knowledge",
        json={
            "category": "Consultation Details",
            "title": "Name & Birth Number Session",
            "content": "Standard 45-minute consultation fee is ₹2100 via video call.",
            "source_label": "Official Booking Page",
        },
    )
    assert create_num.status_code == 201
    num_item = create_num.json()
    assert num_item["business_id"] == "numerology"

    # Business isolation on GET
    re_list = client.get("/businesses/real_estate/knowledge").json()
    assert re_list["total"] == 1
    assert re_list["items"][0]["id"] == re_item["id"]

    num_list = client.get("/businesses/numerology/knowledge").json()
    assert num_list["total"] == 1
    assert num_list["items"][0]["id"] == num_item["id"]

    # Verified knowledge status on /businesses reflects active verified facts
    businesses = {b["business_id"]: b for b in client.get("/businesses").json()["businesses"]}
    assert "Verified" in businesses["real_estate"]["verified_knowledge_status"]
    assert "1 approved company knowledge item(s) active" in businesses["real_estate"]["verified_knowledge_status"]

    # Cross-business DELETE must fail cleanly with 404 and preserve target item
    cross_del = client.delete(f"/businesses/real_estate/knowledge/{num_item['id']}")
    assert cross_del.status_code == 404
    assert client.get("/businesses/numerology/knowledge").json()["total"] == 1

    # Valid DELETE removes the item and resets status when count reaches 0
    ok_del = client.delete(f"/businesses/real_estate/knowledge/{re_item['id']}")
    assert ok_del.status_code == 200
    assert ok_del.json()["deleted"] is True
    assert client.get("/businesses/real_estate/knowledge").json()["total"] == 0

    businesses_after = {b["business_id"]: b for b in client.get("/businesses").json()["businesses"]}
    assert businesses_after["real_estate"]["verified_knowledge_status"].startswith("Pending")


def test_content_templates_seeding_crud_and_validation(make_test_client, test_settings, db_session_factory):
    client = make_test_client()

    # 4 starter templates seeded on startup (2 real_estate + 2 numerology)
    all_tpls = client.get("/templates")
    assert all_tpls.status_code == 200
    data = all_tpls.json()
    assert data["total"] == 4
    re_tpls = client.get("/templates?business_id=real_estate").json()
    num_tpls = client.get("/templates?business_id=numerology").json()
    assert re_tpls["total"] == 2
    assert num_tpls["total"] == 2

    # Idempotent init_db should not duplicate starter templates
    with db_session_factory() as session:
        init_db(target_engine=session.get_bind(), session_factory=db_session_factory)
    assert client.get("/templates").json()["total"] == 4

    # Cross-business channel mismatch rejected
    mismatch = client.post(
        "/templates",
        json={
            "business_id": "real_estate",
            "channel_id": "numerology_instagram",
            "content_format": "Reels",
            "language": "English",
            "name": "Invalid Cross-Brand Template",
            "topic_prompt": "Test mismatched channel",
        },
    )
    assert mismatch.status_code == 400
    assert mismatch.json()["error_code"] == "business_channel_mismatch"

    # Unsupported format rejected
    bad_fmt = client.post(
        "/templates",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_youtube",
            "content_format": "Stories",
            "language": "English",
            "name": "Invalid YouTube Stories Template",
            "topic_prompt": "Stories not on YouTube",
        },
    )
    assert bad_fmt.status_code == 400
    assert bad_fmt.json()["error_code"] == "unsupported_content_format"

    # Valid template creation & deletion
    created = client.post(
        "/templates",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Carousel posts",
            "language": "English",
            "name": "Stamp Duty Breakdown Carousel",
            "topic_prompt": "Stamp duty and registration charges checklist for first-time buyers in Maharashtra",
            "objective": "Educate buyers on closing costs",
            "target_audience": "First-time homebuyers in Pune and Mumbai",
            "tone_style": "Clear advisory breakdown",
            "creation_mode": "Standalone",
        },
    )
    assert created.status_code == 201
    tpl = created.json()
    assert tpl["name"] == "Stamp Duty Breakdown Carousel"
    assert tpl["content_format"] == "Carousel posts"

    del_res = client.delete(f"/templates/{tpl['id']}")
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True
    assert client.delete(f"/templates/{tpl['id']}").status_code == 404


def test_verified_knowledge_injected_into_prompt_and_honored_by_qc(make_test_client, test_settings):
    verified_reel = _GeminiReelOutput(
        hook="2 BHK in Pune Kharadi starts at ₹75 Lakhs — check RERA first",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Launch pricing starts at ₹75 Lakhs with RERA ID: PRM/KA/RERA/1251/001.",
                on_screen_text="₹75 Lakhs | RERA Verified",
                visual_direction="Clear dark slate spec card with verified badge",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Compare carpet area and infrastructure connectivity before site visits.",
                on_screen_text="Verify Every Detail",
                visual_direction="Host explaining floor plan checklist",
            ),
        ],
        caption="Approved starting price ₹75 Lakhs under RERA ID: PRM/KA/RERA/1251/001 for Real Game Changer by Dr. Amol Mourya.",
        cta="Save this checklist before booking your site visit.",
        hashtags=["#PuneRealEstate", "#RERA"],
        visual_prompts=["Clean architectural floor plan walkthrough"],
        thumbnail_concept="Minimal slate thumbnail reading Kharadi Buyer Brief",
        claims_requiring_verification=["Confirm unit availability with sales desk."],
    )
    unverified_price_reel = _GeminiReelOutput(
        hook="2 BHK in Pune Kharadi starts at ₹99 Lakhs — limited offer",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="Unverified price quote of ₹99 Lakhs for premium units.",
                on_screen_text="₹99 Lakhs Only",
                visual_direction="Clean card",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Guaranteed ROI of 15% per year for early buyers.",
                on_screen_text="Guaranteed ROI",
                visual_direction="Chart graphic",
            ),
        ],
        caption="Exclusive offer at ₹99 Lakhs with guaranteed ROI.",
        cta="Message us today for details.",
        hashtags=["#PuneRealEstate", "#Homebuying"],
        visual_prompts=["Modern apartment exterior"],
        thumbnail_concept="Minimal skyline cover",
        claims_requiring_verification=["Verify pricing"],
    )

    fake_gemini = FakeGeminiClient(
        payloads=[
            verified_reel,
            _sample_qc_pass_review(),
            unverified_price_reel,
        ]
    )
    gemini_service = GeminiService(settings=test_settings, client=fake_gemini)
    client = make_test_client(gemini_service=gemini_service)

    # Seed verified facts for real_estate
    assert (
        client.post(
            "/businesses/real_estate/knowledge",
            json={
                "category": "Approved Pricing",
                "title": "Kharadi 2 BHK Price",
                "content": "Starting price ₹75 Lakhs for 2 BHK residences.",
                "source_label": "Official Brochure",
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/businesses/real_estate/knowledge",
            json={
                "category": "RERA Details",
                "title": "Registered RERA Code",
                "content": "Approved RERA Registration No: PRM/KA/RERA/1251/001.",
                "source_label": "MahaRERA Filing",
            },
        ).status_code
        == 201
    )

    # 1. Generate grounded package -> verify prompt contains VERIFIED COMPANY FACTS
    gen_res = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune Kharadi RERA verified 2 BHK residential property buyer briefing",
            "creation_mode": "Standalone",
        },
    )
    assert gen_res.status_code == 201
    pkg_id = gen_res.json()["id"]

    generation_prompt = fake_gemini.models.calls[0]["contents"]
    assert "VERIFIED COMPANY FACTS (Approved for Direct Use" in generation_prompt
    assert "Starting price ₹75 Lakhs" in generation_prompt
    assert "PRM/KA/RERA/1251/001" in generation_prompt

    # 2. Run QC on grounded package -> verified price & RERA ID pass guardrails
    qc_res = client.post(f"/content/{pkg_id}/quality-check")
    assert qc_res.status_code == 200
    report = qc_res.json()["qc_results"]
    check_map = {c["check_name"]: c["status"] for c in report["checks"]}
    assert check_map["verified_knowledge_grounding"] == "PASS"
    assert check_map["real_estate_guardrails"] == "PASS"
    assert "real_estate_pricing_guardrail" not in check_map
    assert "real_estate_rera_guardrail" not in check_map
    assert qc_res.json()["qc_status"] in {"PASS", "WARNING"}

    # 3. QC on unverified pricing (₹99 Lakhs) + prohibited ROI guarantee -> MUST STILL FAIL
    bad_res = client.post(
        "/content/generate",
        json={
            "business_id": "real_estate",
            "channel_id": "real_estate_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Pune Kharadi residential property investment buyer briefing",
            "creation_mode": "Standalone",
        },
    )
    assert bad_res.status_code == 201
    bad_id = bad_res.json()["id"]

    bad_qc = client.post(f"/content/{bad_id}/quality-check")
    assert bad_qc.status_code == 200
    bad_report = bad_qc.json()["qc_results"]
    bad_checks = {c["check_name"]: c["status"] for c in bad_report["checks"]}
    assert bad_checks["real_estate_pricing_guardrail"] == "FAIL"
    assert bad_checks["real_estate_roi_guardrail"] == "FAIL"
    assert bad_qc.json()["qc_status"] == "FAIL"


def test_numerology_qc_grounds_verified_fee_but_blocks_guarantees(make_test_client, test_settings):
    num_reel = _GeminiReelOutput(
        hook="Understanding Life Path 7 in traditional numerology",
        scenes=[
            InstagramReelScene(
                scene_number=1,
                duration_seconds=6,
                voiceover="In traditional symbolic numerology, number 7 reflects introspection and study.",
                on_screen_text="Traditional Symbolic View",
                visual_direction="Calm gold-on-slate card",
            ),
            InstagramReelScene(
                scene_number=2,
                duration_seconds=7,
                voiceover="Our personal consultation fee is ₹2100 for a 45-minute reflective session.",
                on_screen_text="Consultation ₹2100",
                visual_direction="Minimalist booking summary",
            ),
        ],
        caption="Traditional numerology insights for personal reflection. Consultation fee ₹2100 with Megha Maurya - Numerology & Astro.",
        cta="Book a traditional reading via the link in bio.",
        hashtags=["#Numerology", "#LifePath7"],
        visual_prompts=["Warm minimalist brass compass on dark slate"],
        thumbnail_concept="Number 7 symbolic reflection cover",
        claims_requiring_verification=["Confirm session calendar slots."],
    )
    fake_gemini = FakeGeminiClient(
        payloads=[
            num_reel,
            _sample_qc_pass_review(),
        ]
    )
    gemini_service = GeminiService(settings=test_settings, client=fake_gemini)
    client = make_test_client(gemini_service=gemini_service)

    assert (
        client.post(
            "/businesses/numerology/knowledge",
            json={
                "category": "Approved Pricing",
                "title": "1:1 Consultation Fee",
                "content": "Personal consultation fee is ₹2100 for 45 minutes.",
                "source_label": "Studio Rate Card",
            },
        ).status_code
        == 201
    )

    gen = client.post(
        "/content/generate",
        json={
            "business_id": "numerology",
            "channel_id": "numerology_instagram",
            "content_format": "Reels",
            "language": "English",
            "topic": "Life path 7 numerology symbolism and consultation guidance",
            "creation_mode": "Standalone",
        },
    )
    assert gen.status_code == 201
    pkg_id = gen.json()["id"]

    qc = client.post(f"/content/{pkg_id}/quality-check")
    assert qc.status_code == 200
    checks = {c["check_name"]: c["status"] for c in qc.json()["qc_results"]["checks"]}
    assert checks["verified_knowledge_grounding"] == "PASS"
    assert checks["numerology_guardrails"] == "PASS"
    assert "numerology_service_pricing_guardrail" not in checks
