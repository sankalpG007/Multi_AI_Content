# API Reference — Phase 1, Phase 2 & Phase 9

Base URL (local Windows): `http://127.0.0.1:8000`
From Dockerized n8n: `http://host.docker.internal:8000`

> **Scope Note**: Social media scheduling and automatic publishing are **not** implemented. Human approval is required via the approval endpoints.

---

## Phase 1 & Topic Validation Endpoints

### `GET /health`
Returns backend health, SQLite connection state, configured Gemini model name, and boolean readiness flags (`gemini_configured`, `tavily_configured`).

### `GET /businesses`
Returns both configured business profiles (`real_estate` and `numerology`).

### `GET /channels`
Returns all four channel profiles. Optional query parameter: `?business_id=real_estate` or `?business_id=numerology`.

### `GET /channels/{channel_id}`
Returns one channel profile (`real_estate_instagram`, `real_estate_youtube`, `numerology_instagram`, `numerology_youtube`) or `404` if unknown.

### `POST /topics/validate`
Validates whether a proposed topic aligns with the selected business (`real_estate` vs `numerology`) without modifying the user's topic. Combines deterministic domain rules with optional Gemini semantic classification (`use_llm: true` by default).

Request:
```json
{
  "business_id": "numerology",
  "channel_id": "numerology_instagram",
  "language": "English",
  "topic": "3 RERA checks before booking a residential flat",
  "use_llm": true
}
```
Response (`200 OK`): returns `classification` (`"relevant"` | `"ambiguous"` | `"unrelated"`), `is_cross_business_mismatch`, `detected_other_business_id`, `can_proceed`, `requires_warning_confirmation`, `requires_override`, `reason`, and `suggested_alternatives`.

### `POST /campaigns/ideas`
Generates AI-suggested campaign ideas for a validated business, channel, and language (`save_campaigns: true` by default).

### `POST /research`
Runs Tavily web search + Gemini synthesis for a manual topic, enforces business-topic relevance and domain accuracy guardrails, and saves a `Campaign` (`input_type: "manual"`) and `ResearchResult` in SQLite. Clear cross-business or unrelated topics return `400` unless `topic_override_authorized: true` and a non-empty `topic_override_reason` are provided (audited into claims/limitations).

### `POST /strategy`
Generates a campaign strategy from saved research (`campaign_id`, plus optional `research_id` and `language`) and persists a `StrategyResult`.

### `GET /campaigns`
Lists saved campaigns. Optional query filters: `?business_id=...&channel_id=...`.

### `GET /campaigns/{campaign_id}`
Retrieves a saved campaign along with its `research_results` and `strategies`.

---

## Phase 2 & Phase 9 Content, Selective Regeneration & Quality Control Endpoints

### `POST /content/generate`
Generates and persists a format-specific Instagram (`Reels`, `Carousel posts`, `Stories`, `Static posts`) or YouTube (`Long-form videos`, `YouTube Shorts`, `Community posts`) content package in `approval_status="draft"` and `qc_status="NOT_RUN"`.

Request:
```json
{
  "business_id": "real_estate",
  "channel_id": "real_estate_instagram",
  "language": "English",
  "content_format": "Reels",
  "topic": "3 legal checks before booking a flat in India",
  "objective": "Homebuyer awareness",
  "target_audience": "First-time residential buyers in India",
  "tone_style": "Clear, calm educator",
  "campaign_id": null,
  "research_id": null,
  "strategy_id": null,
  "acknowledge_topic_warning": false,
  "topic_override_authorized": false,
  "topic_override_reason": null
}
```
Response: `201 Created` returning `ContentPackageResponse`.

### `GET /content`
Lists persisted content packages (newest first) with SQL-level pagination and combinable filters.

Query parameters:
- `business_id`, `channel_id`, `platform` (`instagram` | `youtube`), `content_format`, `language` (`English` | `Hindi`), `qc_status` (`NOT_RUN` | `PASS` | `WARNING` | `FAIL`), `approval_status` (`draft` | `pending_review` | `approved` | `rejected` | `needs_revision`), `campaign_id`, `created_after`, `created_before`
- `page` (`>= 1`, default `1`), `page_size` (`1..100`, default `20`)

### `GET /content/{content_id}`
Retrieves a single `ContentPackageResponse` including `format_payload`, `source_references`, `claims_requiring_verification`, current `qc_results`, `version`, and `approval_status`. Stale QC reports from previous versions are never returned.

### `PATCH /content/{content_id}`
Edits an eligible package (`draft`, `needs_revision`, or `rejected`). Locked packages (`pending_review` or `approved`) return `409 Conflict`.
- Validates `format_payload` against `(platform, content_format)`.
- Preserves `business_id`, `channel_id`, and `platform`.
- Increments `version`, resets `qc_status` to `"NOT_RUN"`, clears `qc_results`, and resets `approval_status` to `"draft"`.

### `POST /content/{content_id}/regenerate-section`
Safely regenerates (or translates) a single section of a `draft`, `needs_revision`, or `rejected` package while preserving all unaffected fields and source references. Enforces business/channel ownership and returns `409 Conflict` if `pending_review` or `approved`.

Allowed `section` values: `hook`, `cta`, `caption_or_description`, `thumbnail_concept`, `scene_or_item` (with optional 1-based `item_number`), `youtube_title_options` (`Long-form videos` only). Optional `target_language` (`English` | `Hindi`) enables single-section translation.

Request:
```json
{
  "business_id": "real_estate",
  "section": "hook",
  "instruction": "Make the opening question sharper for first-time flat buyers",
  "target_language": "Hindi"
}
```
Response (`200 OK`): Updated `ContentPackageResponse` with incremented `version`, `"qc_status": "NOT_RUN"`, cleared `qc_results`, and `"approval_status": "draft"`.

### `POST /content/{content_id}/quality-check`
Runs the independent `QualityControlAgent` (deterministic rules—including nested Hindi/English consistency, brand-name preservation, readability, provenance, and domain guardrails—plus Gemini qualitative review when eligible) and persists the version-stamped `QualityControlReport`.

---

## Human Approval Workflow

### Approval Lifecycle & QC Prerequisites

- **States**: `draft` → `pending_review` → `approved` | `needs_revision` (or `rejected`).
- **QC Prerequisite**: Packages may only enter `pending_review` or be `approved` when `qc_status` is `"PASS"` or `"WARNING"` **and** `qc_results.reviewed_version == package.version`.
- **Blocked QC States**: `"NOT_RUN"`, `"FAIL"`, or stale QC reports from older versions are blocked with `409 Conflict`.

### `POST /content/{content_id}/submit`
Transitions a package from `draft`, `needs_revision`, or `rejected` → `pending_review`.

Request (optional):
```json
{
  "submitted_by": "Content Ops",
  "notes": "Ready for founder review"
}
```
Response (`200 OK`): Updated `ContentPackageResponse` with `"approval_status": "pending_review"`.

### `POST /content/{content_id}/approve`
Transitions a package from `pending_review` → `approved` (requires valid current-version QC in `PASS` or `WARNING`).

Request:
```json
{
  "reviewed_by": "Dr. Amol Mourya",
  "reviewer_notes": "Approved for manual publishing"
}
```
Response (`200 OK`): Updated `ContentPackageResponse` with `"approval_status": "approved"`, `reviewed_by`, `reviewed_at`, and updated `updated_at`.

### `POST /content/{content_id}/reject`
Transitions a package from `pending_review` → `needs_revision` (default) or `rejected` (`revision_requested: false`). Requires a non-empty, trimmed rejection reason (`reviewer_notes` or `reason`) stored in `reviewer_notes` without overwriting `qc_results`.

Request:
```json
{
  "reviewed_by": "Dr. Amol Mourya",
  "reviewer_notes": "Clarify the CTA before publishing",
  "revision_requested": true
}
```
Response (`200 OK`): Updated `ContentPackageResponse` with `"approval_status": "needs_revision"`, `reviewer_notes`, `reviewed_by`, `reviewed_at`, and updated `updated_at`.

---

## Error Codes

- `400 Bad Request`: Invalid business/channel/format/language routing, topic mismatch, or invalid regeneration target (`unknown_business`, `unknown_channel`, `business_channel_mismatch`, `platform_channel_mismatch`, `unsupported_content_format`, `unsupported_language`, `invalid_date_range`, `topic_business_mismatch`, `unrelated_topic`, `missing_override_reason`, `invalid_regeneration_target`).
- `404 Not Found`: Unknown `channel_id`, `campaign_id`, `research_id`, `strategy_id`, or `content_id` (`content_not_found`).
- `409 Conflict`: Lifecycle or QC gate violation (`qc_gate_blocked`, `stale_qc_report`, `invalid_approval_transition`, `content_edit_locked`, `qc_version_mismatch`).
- `422 Unprocessable Entity`: Request schema validation error (including missing/blank rejection reason or invalid `format_payload`).
- `502 / 503 / 504`: External Tavily or Gemini configuration, upstream API, language mismatch (`gemini_language_mismatch`), or timeout failure (`service`: `"tavily"` or `"gemini"`).
