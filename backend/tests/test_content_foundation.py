"""Stage 2 tests for SQLite path anchoring, migrations, schemas, and ContentRepository."""

from datetime import datetime, timezone
from pathlib import Path
import sqlite3

import pytest
from pydantic import ValidationError
from sqlalchemy import inspect
from sqlalchemy.orm import sessionmaker

from app.config import BACKEND_DIR, Settings, normalize_database_url, resolve_database_url
from app import database as db_module
from app.database import create_db_engine, init_db
from app.repositories import CampaignRepository, ContentRepository
from app.schemas.content import (
    ContentGenerateRequest,
    ContentUpdateRequest,
    QualityCheckItem,
    QualityControlReport,
    validate_format_payload,
)
from app.schemas.research import SourceReference
from app.services.exceptions import InvalidStateTransitionError, ResourceNotFoundError


def _sample_qc_report(status: str = "PASS") -> QualityControlReport:
    return QualityControlReport(
        overall_status=status,  # type: ignore[arg-type]
        checks=[
            QualityCheckItem(
                check_name="format_check",
                status=status,  # type: ignore[arg-type]
                detail=f"Checked with status {status}",
            )
        ],
        blocking_issues=["Blocking issue"] if status == "FAIL" else [],
        warnings=["Missing brand guidelines"] if status == "WARNING" else [],
        actionable_feedback=[],
        checked_at=datetime.now(timezone.utc),
    )


def _sample_reel_payload() -> dict:
    return {
        "format_type": "Reels",
        "hook": "3 legal checks before booking a flat in India",
        "scenes": [
            {
                "scene_number": 1,
                "duration_seconds": 6,
                "voiceover": "Always check the project RERA ID first.",
                "on_screen_text": "1. Verify RERA ID",
                "visual_direction": "Close-up of RERA portal checklist",
            }
        ],
        "caption": "Homebuyer legal checklist for India.",
        "cta": "Save this post for your next site visit.",
        "hashtags": ["#RealEstateIndia", "#RERA"],
    }


def test_relative_sqlite_url_anchored_regardless_of_cwd(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    settings = Settings(database_url="sqlite:///./marketing_studio.db")
    expected = f"sqlite:///{(BACKEND_DIR / 'marketing_studio.db').resolve().as_posix()}"
    assert settings.database_url == expected


def test_absolute_and_memory_sqlite_urls_preserved(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    abs_db = (tmp_path / "custom.db").resolve().as_posix()
    assert Settings(database_url=f"sqlite:///{abs_db}").database_url == f"sqlite:///{abs_db}"
    assert Settings(database_url="sqlite:///:memory:").database_url == "sqlite:///:memory:"
    assert resolve_database_url("sqlite:////var/data/app.db") == "sqlite:////var/data/app.db"


def test_additive_migration_preserves_phase1_data_and_upgrades_content_table(tmp_path: Path) -> None:
    db_file = tmp_path / "phase1_legacy.db"
    db_url = f"sqlite:///{db_file.as_posix()}"

    # Simulate an existing Phase 1 DB with an older partial content_packages table
    raw = sqlite3.connect(db_file)
    raw.execute(
        """
        CREATE TABLE content_packages (
            id VARCHAR(36) PRIMARY KEY,
            business_id VARCHAR(64) NOT NULL,
            channel_id VARCHAR(64) NOT NULL,
            campaign_id VARCHAR(36),
            research_id VARCHAR(36),
            topic VARCHAR(300) NOT NULL,
            objective TEXT,
            language VARCHAR(32) NOT NULL,
            platform VARCHAR(32) NOT NULL,
            content_format VARCHAR(64) NOT NULL,
            hook TEXT NOT NULL,
            main_body TEXT NOT NULL,
            format_payload JSON NOT NULL,
            caption_or_description TEXT NOT NULL,
            cta TEXT NOT NULL,
            hashtags_or_keywords JSON NOT NULL,
            visual_prompts JSON NOT NULL,
            created_at DATETIME NOT NULL
        )
        """
    )
    raw.commit()
    raw.close()

    engine = create_db_engine(db_url)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    init_db(target_engine=engine, session_factory=session_factory)

    cols = {col["name"] for col in inspect(engine).get_columns("content_packages")}
    assert {"research_ids", "qc_status", "qc_results", "approval_status", "version", "updated_at"}.issubset(cols)
    engine.dispose()


@pytest.mark.parametrize(
    ("platform", "content_format", "payload"),
    [
        ("instagram", "Reels", _sample_reel_payload()),
        (
            "instagram",
            "Carousel posts",
            {
                "cover_headline": "5 RERA Checks",
                "slides": [
                    {
                        "slide_number": 1,
                        "headline": "Check RERA Registration",
                        "body_text": "Look up the project on the state RERA website.",
                        "visual_direction": "Clean checklist card",
                    },
                    {
                        "slide_number": 2,
                        "headline": "Verify Title Deed",
                        "body_text": "Confirm clear marketable title.",
                        "visual_direction": "Document icon graphic",
                    },
                ],
                "caption": "Save these checks before booking.",
                "cta": "Message for verified project information.",
                "hashtags": ["#HomeBuyingIndia"],
            },
        ),
        (
            "instagram",
            "Stories",
            {
                "frames": [
                    {
                        "frame_number": 1,
                        "text_overlay": "Planning to buy your first home?",
                        "visual_direction": "Warm minimal background",
                        "sticker_or_poll_idea": "Poll: Yes this year / Researching",
                    }
                ],
                "interactive_engagement_idea": "Run a 2-option buyer readiness poll",
                "cta": "Reply with your city for general buying tips.",
            },
        ),
        (
            "instagram",
            "Static posts",
            {
                "headline": "What is Mulank in Numerology?",
                "post_copy": "Traditional numerology interprets birth dates symbolically.",
                "visual_composition": "Calm mandala accent with clean typography",
                "caption": "Reflective overview of traditional number symbolism.",
                "cta": "DM for consultation enquiry details.",
                "hashtags": ["#NumerologyIndia"],
            },
        ),
        (
            "youtube",
            "Long-form videos",
            {
                "title_options": ["Complete India Homebuyer Checklist (RERA & Legal Checks)"],
                "hook": "Before paying a booking token, check these five records.",
                "chapters": [
                    {
                        "chapter_number": 1,
                        "timestamp_hint": "00:00",
                        "title": "Why Legal Checks Matter",
                        "key_points": ["RERA verification", "Title chain"],
                    }
                ],
                "structured_script": [
                    {
                        "section": "Intro",
                        "spoken_script": "Welcome back to the channel.",
                        "b_roll_or_visual_note": "Host on camera with title card",
                    }
                ],
                "description": "Educational guide for Pan-India homebuyers.",
                "keywords": ["RERA check India", "home buying guide"],
                "cta": "Subscribe for more educational buyer guides.",
                "thumbnail_concept": "Bold checklist badge with '5 LEGAL CHECKS' text.",
            },
        ),
        (
            "youtube",
            "YouTube Shorts",
            {
                "short_hook": "Do not skip this RERA check!",
                "scenes": [
                    {
                        "scene_number": 1,
                        "duration_seconds": 8,
                        "spoken_line": "Search the RERA ID on your state portal.",
                        "on_screen_text": "Check State RERA Portal",
                        "visual_direction": "Vertical screen mockup",
                    }
                ],
                "caption_or_description": "Quick reminder for Indian homebuyers.",
                "cta": "Subscribe for part 2.",
                "hashtags": ["#Shorts", "#RealEstateIndia"],
                "thumbnail_concept": "Vertical text: RERA CHECK",
            },
        ),
        (
            "youtube",
            "Community posts",
            {
                "post_text": "Which home-buying topic should we cover next?",
                "poll_options": ["RERA checks", "Stamp duty basics"],
                "visual_prompt": "Minimalist poll banner",
                "cta": "Vote in the poll and comment your questions.",
            },
        ),
    ],
)
def test_all_seven_format_payloads_validate_cleanly(
    platform: str,
    content_format: str,
    payload: dict,
) -> None:
    validated = validate_format_payload(platform, content_format, payload)
    assert validated.model_dump()["format_type"] == content_format


def test_mismatched_platform_and_format_rejected() -> None:
    with pytest.raises(ValueError):
        validate_format_payload("youtube", "Reels", _sample_reel_payload())


def test_content_generate_request_requires_topic_or_campaign() -> None:
    with pytest.raises(ValidationError):
        ContentGenerateRequest(
            business_id="real_estate",
            channel_id="real_estate_instagram",
            language="English",
            content_format="Reels",
        )


def test_content_repository_crud_filtering_and_approval_lifecycle(db_session) -> None:
    campaign_repo = CampaignRepository(db_session)
    campaign = campaign_repo.create_campaign(
        business_id="real_estate",
        channel_id="real_estate_instagram",
        topic="RERA checks in India",
        objective="Homebuyer awareness",
        language="English",
        input_type="manual",
        status="researched",
    )
    research = campaign_repo.create_research_result(
        campaign=campaign,
        search_query="RERA checks India",
        research_summary="Summary of RERA verification steps.",
        sources=[
            SourceReference(
                title="RERA Guide",
                url="https://example.com/rera",
                snippet="State RERA portal check.",
            )
        ],
        key_findings=["Check state RERA registration"],
        potential_content_angles=["3-step RERA Reel"],
        relevant_keywords=["RERA India"],
        claims_requiring_company_verification=["Company project RERA ID"],
        research_limitations=["General market overview"],
    )

    repo = ContentRepository(db_session)
    created = repo.create_content_package(
        business_id="real_estate",
        channel_id="real_estate_instagram",
        platform="instagram",
        content_format="Reels",
        language="English",
        topic="RERA checks in India",
        objective="Homebuyer awareness",
        hook="3 legal checks before booking a flat in India",
        main_body="Scene 1: Verify RERA ID on the state portal.",
        format_payload=_sample_reel_payload(),
        caption_or_description="Homebuyer legal checklist for India.",
        cta="Save this post for your next site visit.",
        hashtags_or_keywords=["#RealEstateIndia", "#RERA"],
        visual_prompts=["Close-up of buyer reviewing RERA certificate"],
        thumbnail_concept="3 RERA Checks",
        campaign_id=campaign.id,
        research_id=research.id,
        source_references=[
            SourceReference(
                title="RERA Guide",
                url="https://example.com/rera",
                snippet="State RERA portal check.",
            )
        ],
        claims_requiring_verification=["Company project RERA ID"],
    )

    assert created.version == 1
    assert created.qc_status == "NOT_RUN"
    assert created.approval_status == "draft"
    assert created.research_ids == [research.id]

    # Filtering
    listed = repo.list_content_packages(business_id="real_estate", content_format="Reels")
    assert len(listed) == 1
    assert repo.list_content_packages(business_id="numerology") == []

    # Cannot submit with QC NOT_RUN
    with pytest.raises(InvalidStateTransitionError) as not_run_exc:
        repo.submit_for_approval(created.id)
    assert not_run_exc.value.error_code == "qc_gate_blocked"

    # Cannot submit with QC FAIL
    repo.save_quality_control_result(created.id, _sample_qc_report("FAIL"))
    with pytest.raises(InvalidStateTransitionError) as fail_exc:
        repo.submit_for_approval(created.id)
    assert fail_exc.value.error_code == "qc_gate_blocked"

    # WARNING is allowed into human review
    repo.save_quality_control_result(created.id, _sample_qc_report("WARNING"))
    submitted = repo.submit_for_approval(created.id, notes="Ready for human review")
    assert submitted.approval_status == "pending_review"

    # Reject with revision_requested -> needs_revision; editing in needs_revision resets QC & bumps version
    needs_rev = repo.reject_content(
        created.id,
        reviewed_by="Dr. Amol Mourya",
        reviewer_notes="Clarify CTA wording",
        revision_requested=True,
    )
    assert needs_rev.approval_status == "needs_revision"

    edited = repo.update_content_package(
        created.id,
        ContentUpdateRequest(cta="DM us for verified buyer checklists"),
    )
    assert edited.version == 2
    assert edited.approval_status == "draft"
    assert edited.qc_status == "NOT_RUN"
    assert edited.qc_results is None
    assert edited.reviewed_by is None

    # Re-run QC, resubmit, and approve; approved packages cannot be silently edited
    repo.save_quality_control_result(created.id, _sample_qc_report("PASS"))
    resubmitted = repo.submit_for_approval(created.id)
    assert resubmitted.approval_status == "pending_review"
    approved = repo.approve_content(
        created.id,
        reviewed_by="Dr. Amol Mourya",
        reviewer_notes="Approved for manual posting",
    )
    assert approved.approval_status == "approved"
    assert approved.reviewed_by == "Dr. Amol Mourya"
    assert approved.reviewed_at is not None

    with pytest.raises(InvalidStateTransitionError) as edit_locked_exc:
        repo.update_content_package(
            created.id,
            ContentUpdateRequest(cta="Silent unapproved edit"),
        )
    assert edit_locked_exc.value.error_code == "content_edit_locked"

    with pytest.raises(ResourceNotFoundError):
        repo.submit_for_approval("missing-id")


def test_postgresql_url_normalization_and_engine_args(monkeypatch) -> None:
    assert (
        normalize_database_url("postgres://user:pw@pooler.supabase.com:5432/postgres")
        == "postgresql+psycopg://user:pw@pooler.supabase.com:5432/postgres"
    )
    assert (
        normalize_database_url("postgresql://user:pw@pooler.supabase.com:5432/postgres")
        == "postgresql+psycopg://user:pw@pooler.supabase.com:5432/postgres"
    )
    assert (
        normalize_database_url("postgresql+psycopg://user:pw@pooler.supabase.com:5432/postgres")
        == "postgresql+psycopg://user:pw@pooler.supabase.com:5432/postgres"
    )

    pg_settings = Settings(database_url="postgresql://user:pw@host:5432/postgres")
    assert pg_settings.database_url == "postgresql+psycopg://user:pw@host:5432/postgres"

    captured: dict = {}

    class _DummyEngine:
        pass

    def _fake_create_engine(url: str, **kwargs):
        captured["url"] = url
        captured["kwargs"] = kwargs
        return _DummyEngine()

    monkeypatch.setattr(db_module, "create_engine", _fake_create_engine)
    create_db_engine("postgresql://user:pw@pooler.supabase.com:6543/postgres")
    assert captured["url"] == "postgresql+psycopg://user:pw@pooler.supabase.com:6543/postgres"
    assert captured["kwargs"]["connect_args"] == {"connect_timeout": 5}
    assert captured["kwargs"]["pool_pre_ping"] is True
    assert "check_same_thread" not in captured["kwargs"]["connect_args"]
