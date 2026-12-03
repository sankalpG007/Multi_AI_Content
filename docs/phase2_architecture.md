# Phase 2 Architecture — AI Content Generation Engine

## 1. Goals & Scope

Phase 2 extends the Phase 1 Multi-Agent AI Marketing Studio (`D:\Desktop\vscode\RGC\Multi_AI_Content`) with format-specific Instagram and YouTube content generation, natural English/Hindi adaptation, automated Quality Control (QC), and a gated human-approval lifecycle.

Phase 2 strictly preserves:
- All Phase 1 endpoints, database tables, and tests.
- Strict isolation between `real_estate` and `numerology`.
- Grounded Tavily research citations (no invented URLs, prices, RERA approvals, credentials, testimonials, or guaranteed outcomes).
- No LangGraph, no automatic social-media publishing, and no secret logging.

---

## 2. Phase 1 Reuse vs. Phase 2 Additions

### Existing Phase 1 Modules Reused
| Module | Reuse Role in Phase 2 |
|---|---|
| [config.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/config.py) | Central environment config (`GEMINI_MODEL`, timeouts, key safety) |
| [logging_config.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/logging_config.py) | Structured JSON logging + secret redaction |
| [database.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/database.py) | SQLite engine, session dependency, and `init_db()` table creation |
| [businesses/](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/businesses/__init__.py) & [channels/](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/channels/__init__.py) | Authoritative brand guardrails, languages, and allowed `content_formats` |
| [gemini_service.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/services/gemini_service.py) | Structured JSON generation for content agents, language adaptation, and QC |
| [exceptions.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/services/exceptions.py) | Typed domain/service error handling (extended with `InvalidStateTransitionError`) |
| [catalog_repository.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/repositories/catalog_repository.py) & [campaign_repository.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/repositories/campaign_repository.py) | Loading validated businesses, channels, campaigns, research, and strategies |
| [orchestrator.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/agents/orchestrator.py) | Deterministic validation/routing extended with Phase 2 content & QC orchestration |
| [main.py](file:///d:/Desktop/vscode/RGC/Multi_AI_Content/backend/app/main.py) | Existing routes kept intact; Phase 2 routes added |

### New Phase 2 Modules
| Module | Responsibility |
|---|---|
| `backend/app/models/entities.py` (addition) | `ContentPackage` SQLAlchemy ORM table (`content_packages`) |
| `backend/app/schemas/content.py` | Format-specific payload schemas, generate/update requests, QC report, and approval schemas |
| `backend/app/repositories/content_repository.py` | CRUD, filtering, version bumping, QC persistence, and approval-state persistence |
| `backend/app/agents/language_adapter.py` | English & natural Devanagari Hindi style rules, glossary guidance, and script validation |
| `backend/app/agents/instagram_content_agent.py` | Generates Reels, Carousel posts, Stories, and Static posts |
| `backend/app/agents/youtube_content_agent.py` | Generates Long-form videos, YouTube Shorts, and Community posts |
| `backend/app/agents/quality_control_agent.py` | Deterministic + Gemini QC checks returning `PASS` / `WARNING` / `FAIL` and actionable feedback |

---

## 3. Orchestration Flow

```mermaid
flowchart TD
    Req["POST /content/generate"] --> Orch["OrchestratorAgent"]
    Orch --> Val["1. Validate business_id, channel_id, ownership, language, content_format"]
    Val --> Lineage["2. Load Campaign / ResearchResult / StrategyResult (verify same business & channel)"]
    Lineage --> Route{"3. channel.platform?"}
    Route -->|instagram| IG["InstagramContentAgent + LanguageAdapter"]
    Route -->|youtube| YT["YouTubeContentAgent + LanguageAdapter"]
    IG --> Gem1["GeminiService (structured JSON)"]
    YT --> Gem1
    Gem1 --> Persist["4. Persist ContentPackage (approval_status=draft)"]
    Persist --> QC["5. QualityControlAgent (deterministic rules + Gemini review)"]
    QC --> SaveQC["6. Persist qc_status (PASS / WARNING / FAIL) & qc_results"]
    SaveQC --> Resp["Return ContentPackageResponse"]
```

---

## 4. Content Package Data Model (`content_packages`)

To support Instagram and YouTube cleanly without forcing irrelevant columns (such as YouTube chapters on an Instagram Story), `ContentPackage` combines **shared top-level columns** (for filtering, indexing, and common display) with a **typed JSON `format_payload`** validated by Pydantic per `content_format`:

### Table Columns
- **Identity & Lineage**:
  - `id` (`String(36)`, PK UUID)
  - `business_id` (`String(64)`, FK -> `business_profiles.id`, indexed)
  - `channel_id` (`String(64)`, FK -> `channel_profiles.id`, indexed)
  - `campaign_id` (`String(36)`, nullable FK -> `campaigns.id`, indexed)
  - `research_id` (`String(36)`, nullable FK -> `research_results.id`, indexed)
  - `research_ids` (`JSON`, list of referenced `research_results.id` values)
  - `strategy_id` (`String(36)`, nullable FK -> `strategy_results.id`)
- **Content Fields**:
  - `topic` (`String(300)`, not null)
  - `objective` (`Text`, nullable)
  - `language` (`String(32)`, `"English"` or `"Hindi"`)
  - `platform` (`String(32)`, `"instagram"` or `"youtube"`)
  - `content_format` (`String(64)`, e.g. `"Reels"`, `"Carousel posts"`, `"Stories"`, `"Static posts"`, `"Long-form videos"`, `"YouTube Shorts"`, `"Community posts"`)
  - `hook` (`Text`, not null)
  - `main_body` (`Text`, not null — readable full script/body summary)
  - `format_payload` (`JSON`, not null — structured per-format fields, see Section 5)
  - `caption_or_description` (`Text`, not null)
  - `cta` (`Text`, not null)
  - `hashtags_or_keywords` (`JSON`, list of strings)
  - `visual_prompts` (`JSON`, list of image/video generation prompts)
  - `thumbnail_concept` (`Text`, nullable — used for YouTube Long-form/Shorts and Reels cover; optional/null for Stories/Static)
  - `source_references` (`JSON`, list of verified Tavily `SourceReference` objects copied from linked research)
  - `claims_requiring_verification` (`JSON`, list of strings flagging unverified company facts)
- **Quality Control & Human Approval**:
  - `qc_status` (`String(16)`, default `"NOT_RUN"` — `"NOT_RUN" | "PASS" | "WARNING" | "FAIL"`)
  - `qc_results` (`JSON`, nullable — structured `QualityControlReport`)
  - `approval_status` (`String(32)`, default `"draft"` — `"draft" | "pending_review" | "approved" | "rejected" | "needs_revision"`)
  - `reviewer_notes` (`Text`, nullable)
  - `reviewed_by` (`String(120)`, nullable)
  - `reviewed_at` (`DateTime(timezone=True)`, nullable)
  - `version` (`Integer`, default `1`)
  - `created_at` (`DateTime(timezone=True)`)
  - `updated_at` (`DateTime(timezone=True)`)

---

## 5. Format-Specific `format_payload` Schemas

Validated via Pydantic discriminated union / format validator in `app/schemas/content.py`:

### Instagram Formats
1. **Reels** (`content_format = "Reels"`):
   - `hook`: str
   - `scenes`: list of `{scene_number, duration_seconds, voiceover, on_screen_text, visual_direction}`
   - `caption`: str
   - `cta`: str
   - `hashtags`: list[str]
2. **Carousels** (`content_format = "Carousel posts"`):
   - `cover_headline`: str
   - `slides`: list of `{slide_number, headline, body_text, visual_direction}`
   - `caption`: str
   - `cta`: str
   - `hashtags`: list[str]
3. **Stories** (`content_format = "Stories"`):
   - `frames`: list of `{frame_number, text_overlay, visual_direction, sticker_or_poll_idea}`
   - `interactive_engagement_idea`: str
   - `cta`: str
4. **Static Posts** (`content_format = "Static posts"`):
   - `headline`: str
   - `post_copy`: str
   - `visual_composition`: str
   - `caption`: str
   - `cta`: str
   - `hashtags`: list[str]

### YouTube Formats
1. **Long-form Video** (`content_format = "Long-form videos"`):
   - `title_options`: list[str] (3–5 options)
   - `hook`: str
   - `chapters`: list of `{chapter_number, timestamp_hint, title, key_points}`
   - `structured_script`: list of `{section, spoken_script, b_roll_or_visual_note}`
   - `description`: str
   - `keywords`: list[str]
   - `cta`: str
   - `thumbnail_concept`: str
2. **YouTube Shorts** (`content_format = "YouTube Shorts"`):
   - `short_hook`: str
   - `scenes`: list of `{scene_number, duration_seconds, spoken_line, on_screen_text, visual_direction}`
   - `caption_or_description`: str
   - `cta`: str
   - `hashtags`: list[str]
   - `thumbnail_concept`: Optional[str]
3. **Community Posts** (`content_format = "Community posts"`):
   - `post_text`: str
   - `poll_options`: Optional[list[str]]
   - `visual_prompt`: Optional[str]
   - `cta`: str

---

## 6. Agent Responsibilities & Language Adaptation

### `LanguageAdapter`
- Enforces `English` or natural **Devanagari Hindi** (`\u0900-\u097F`).
- Instructs Gemini to write idiomatic, conversational Indian social-media Hindi (preserving domain terms naturally, e.g., `रेरा (RERA)`, `रजिस्ट्री`, `अंकशास्त्र`, `मूलांक`, `भाग्यांक`) rather than stiff word-for-word translation.
- Provides a deterministic Devanagari presence check used by `QualityControlAgent`.

### `InstagramContentAgent` & `YouTubeContentAgent`
- Accept validated `BusinessProfileSchema`, `ChannelProfileSchema`, `language`, `content_format`, `topic`, `objective`, optional `ResearchResponse`, and optional `StrategyResponse`.
- Embed mandatory accuracy guardrails in system instructions:
  - Never invent company prices, availability, RERA approvals, legal clearances, amenities, returns, achievements, consultation fees, course schedules, credentials, or testimonials.
  - Use `[COMPANY CONFIRMATION REQUIRED: ...]` markers when company-specific details are missing.
  - Copy verified Tavily `source_references` directly from linked `ResearchResponse` rather than generating URLs in the LLM.

### `QualityControlAgent`
Runs **two layers of checks** and returns `overall_status` (`PASS`, `WARNING`, or `FAIL`), structured `checks[]`, `blocking_issues[]`, `warnings[]`, and `actionable_feedback[]`:

1. **Deterministic Checks**:
   - Business/channel ownership & active status.
   - `content_format` allowed for the channel's `platform` and `content_formats`.
   - Required format fields present and non-empty (e.g., scenes for Reels, slides for Carousels, frames + interactive idea for Stories, title options + chapters + thumbnail concept for YouTube Long-form).
   - Language script check (Hindi content must contain Devanagari text in hook/body/caption).
   - Source alignment check: if `research_id` is linked, `source_references` must be preserved and non-empty; if no research is linked, emit a `WARNING` noting lack of Tavily research backing.
   - Heuristic compliance scan:
     - **Real Estate**: flags unverified currency amounts (`₹`, `Rs`, `Lakh`, `Crore`), guaranteed ROI percentages, or unverified RERA approval claims as `FAIL` (or `WARNING` if explicitly marked `[COMPANY CONFIRMATION REQUIRED]`).
     - **Numerology**: flags guaranteed outcomes (`100% guarantee`, `पक्का लाभ`, `guaranteed success`) or scientific-fact claims as `FAIL`; checks that traditional/symbolic framing is present (`WARNING` or `FAIL` if missing).
2. **Gemini Semantic QC Check**:
   - Evaluates unsupported factual claims, alignment with research summary, brand voice appropriateness (noting pending brand-guideline status), repetition/generic filler, CTA relevance, and hashtag/keyword relevance.

---

## 7. Human Approval Lifecycle

```mermaid
stateDiagram-v2
    [*] --> draft: POST /content/generate
    draft --> pending_review: POST /submit (requires qc_status in PASS or WARNING)
    needs_revision --> pending_review: POST /submit (requires fresh QC)
    pending_review --> approved: POST /approve (human reviewer)
    pending_review --> rejected: POST /reject (human reviewer + reason)
    pending_review --> needs_revision: POST /reject (revision_requested=true)
    approved --> draft: PATCH /content/{id} (any edit resets approval & QC)
    rejected --> draft: PATCH /content/{id}
    needs_revision --> draft: PATCH /content/{id}
```

Rules:
- Human approval (`POST /approve` or `POST /reject`) is required; no agent can mark `approval_status = "approved"`.
- `POST /submit` returns `409 Conflict` if `qc_status` is `"NOT_RUN"` or `"FAIL"`.
- Any `PATCH /content/{id}` increments `version`, resets `approval_status` to `"draft"`, and resets `qc_status` to `"NOT_RUN"` so stale QC cannot approve edited copy.

---

## 8. API Endpoints (Phase 2)

| Method & Path | Purpose | Status Codes |
|---|---|---|
| `POST /content/generate` | Generate & persist a format-specific content package (optionally auto-runs QC) | `201`, `400`, `404`, `422`, `502/503/504` |
| `GET /content` | List content packages with optional `business_id`, `channel_id`, `campaign_id`, `content_format`, `language`, `approval_status`, `qc_status` filters | `200` |
| `GET /content/{content_id}` | Retrieve one content package with full `format_payload`, sources, and QC results | `200`, `404` |
| `PATCH /content/{content_id}` | Edit content fields (`hook`, `main_body`, `format_payload`, `caption_or_description`, `cta`, `hashtags_or_keywords`, `visual_prompts`, `thumbnail_concept`) | `200`, `404`, `422` |
| `POST /content/{content_id}/quality-check` | Run or re-run `QualityControlAgent` and save results | `200`, `404`, `502/503/504` |
| `POST /content/{content_id}/submit` | Submit package for human review (requires `qc_status` in `PASS`/`WARNING`) | `200`, `404`, `409` |
| `POST /content/{content_id}/approve` | Mark package `approved` with `reviewed_by` & optional `reviewer_notes` | `200`, `404`, `409`, `422` |
| `POST /content/{content_id}/reject` | Reject package (`rejected` or `needs_revision`) with required `reviewer_notes` | `200`, `404`, `409`, `422` |

### Error Handling
- `400 Bad Request`: Invalid business/channel/format/language routing or cross-business campaign/research linkage (`ValidationRoutingError`).
- `404 Not Found`: Missing `content_id`, `campaign_id`, `research_id`, or `strategy_id` (`ResourceNotFoundError`).
- `409 Conflict`: Invalid approval transition or attempting to submit with `qc_status` equal to `NOT_RUN` or `FAIL` (`InvalidStateTransitionError`).
- `422 Unprocessable Entity`: Schema validation errors on `format_payload` or approval inputs.
- `502 / 503 / 504`: Safe sanitized `ExternalServiceError` when Gemini fails or times out; zero secrets exposed.
