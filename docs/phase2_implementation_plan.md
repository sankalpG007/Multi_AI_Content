# Phase 2 Implementation Plan

This plan sequences Phase 2 into incremental, independently testable stages on top of Phase 1 (`D:\Desktop\vscode\RGC\Multi_AI_Content`).

---

## Stage 2 — Content Package Foundation
**Files to create / modify:**
- Modify `backend/app/services/exceptions.py`: add `InvalidStateTransitionError` (`409 Conflict`).
- Modify `backend/app/models/entities.py`: add `ContentPackage` ORM model (`content_packages`) without altering Phase 1 tables.
- Create `backend/app/schemas/content.py`:
  - Per-format payload Pydantic models (`InstagramReelPayload`, `InstagramCarouselPayload`, `InstagramStoryPayload`, `InstagramStaticPayload`, `YouTubeLongFormPayload`, `YouTubeShortsPayload`, `YouTubeCommunityPayload`)
  - Request/response models (`ContentGenerateRequest`, `ContentUpdateRequest`, `ContentPackageResponse`, `ContentListResponse`, `QualityControlReport`, `QualityCheckItem`, `ApprovalSubmitRequest`, `ApprovalDecisionRequest`)
- Modify `backend/app/schemas/__init__.py`: export Phase 2 schemas.
- Create `backend/app/repositories/content_repository.py`: CRUD, filtering, version increment on edit, QC persistence, and approval-state updates.
- Modify `backend/app/repositories/__init__.py`: export `ContentRepository`.

**Verification:** `init_db()` cleanly creates `content_packages` alongside existing SQLite tables; unit tests verify CRUD and filtering.

---

## Stage 3 — Language Adapter & Instagram Content Generation
**Files to create:**
- Create `backend/app/agents/language_adapter.py`: English & natural Devanagari Hindi instructions, domain vocabulary hints, and Devanagari script verification helper.
- Create `backend/app/agents/instagram_content_agent.py`: generates `Reels`, `Carousel posts`, `Stories`, and `Static posts` via `GeminiService.generate_structured(...)`, enforcing business guardrails and preserving Tavily `source_references`.

**Verification:** Unit tests with mocked `GeminiService` for `real_estate_instagram` and `numerology_instagram` across all 4 Instagram formats in both English and Hindi.

---

## Stage 4 — YouTube Content Generation
**Files to create:**
- Create `backend/app/agents/youtube_content_agent.py`: generates `Long-form videos`, `YouTube Shorts`, and `Community posts` via `GeminiService.generate_structured(...)` with structured chapters, title options, thumbnail concepts, keywords, and domain guardrails.

**Verification:** Unit tests for `real_estate_youtube` and `numerology_youtube` across Long-form, Shorts, and Community posts in English and Hindi.

---

## Stage 5 — Quality Control Agent
**Files to create:**
- Create `backend/app/agents/quality_control_agent.py`:
  - Deterministic checks: ownership, allowed format, required fields per format, Devanagari Hindi script validation, research/source preservation, Real Estate unverified-claims check, Numerology guaranteed-outcomes / scientific-fact check.
  - Semantic checks via `GeminiService`: unsupported claims, research alignment, brand voice note, generic/repetitive copy, CTA and keyword relevance.
  - Aggregates `PASS`, `WARNING`, or `FAIL` with structured actionable feedback.

**Verification:** Unit tests confirming `FAIL` on invented prices/RERA claims or guaranteed numerology outcomes, `WARNING` when research is missing or brand guidelines are pending, and `PASS` on compliant research-backed packages.

---

## Stage 6 — Orchestrator Integration & API Endpoints
**Files to modify:**
- Modify `backend/app/agents/orchestrator.py`:
  - Add `generate_content(...)`, `run_quality_check(...)`, `update_content(...)`, `submit_for_approval(...)`, `approve_content(...)`, `reject_content(...)`.
  - Enforce cross-business isolation across `business_id`, `channel_id`, `campaign_id`, `research_id`, and `strategy_id`.
- Modify `backend/app/agents/__init__.py`: export new agents.
- Modify `backend/app/main.py`: add the 8 Phase 2 endpoints (`/content/generate`, `/content`, `/content/{content_id}`, `/content/{content_id}/quality-check`, `/content/{content_id}/submit`, `/content/{content_id}/approve`, `/content/{content_id}/reject`).

**Verification:** API tests covering generation, editing (version bump + QC/approval reset), QC gating on submit, human approve/reject, and 400/404/409/502 error paths.

---

## Stage 7 — Full Test Suite, Documentation & Verification
**Files to create / modify:**
- Create `backend/tests/test_content_generation.py`
- Create `backend/tests/test_quality_control.py`
- Create `backend/tests/test_content_api.py`
- Update `docs/api.md` and `README.md` with Phase 2 endpoints and examples.
- Run full `pytest` suite (all existing 25 Phase 1 tests + new Phase 2 tests).
- Optional Phase 2.5 live smoke check against real Gemini (`gemini-2.5-flash`) + persisted Phase 1.5 research records once approved.

---

## Identified Risks & Mitigations

1. **Pending Brand Tone & Knowledge Documents**: Both `brand_tone` (`"Pending brand-guideline review"`) and `data/business_knowledge/*` are unpopulated. *Mitigation*: Content agents explicitly insert `[COMPANY CONFIRMATION REQUIRED: ...]` markers instead of inventing brand facts, and QC flags missing brand guidelines as `WARNING` rather than silently fabricating voice rules.
2. **Relative SQLite Path Split (`marketing_studio.db`)**: Running scripts from the repo root vs `backend/` with `DATABASE_URL=sqlite:///./marketing_studio.db` creates separate `.db` files depending on working directory. *Mitigation*: Document running from `backend/` or resolve relative SQLite paths consistently against `BACKEND_DIR` if approved.
3. **LLM Schema Drift on Complex Nested Formats**: Nested format payloads (e.g., Reels scenes, YouTube chapters) can occasionally fail strict Pydantic validation or return English keywords inside Hindi sections. *Mitigation*: Use `GeminiService.generate_structured` with explicit Pydantic schemas per format, plus deterministic post-validation and `QualityControlAgent` checks.
4. **Stale Approval After Manual Edits**: Editing a package after QC or approval could allow unreviewed text to remain `approved`. *Mitigation*: `PATCH /content/{id}` deterministically resets `approval_status` to `"draft"` and `qc_status` to `"NOT_RUN"`.
5. **No Database Migrations (Alembic) in Phase 1**: *Mitigation*: Keep Phase 1 tables untouched and add `content_packages` as a new table so `Base.metadata.create_all()` initializes safely without breaking existing SQLite data.
