# AI Marketing Studio — Frontend Dashboard

Modern SaaS-style Streamlit command center connected to the existing FastAPI backend at `http://127.0.0.1:8000`.

> **Scope Note**: Social media scheduling and automatic publishing are intentionally out of scope. All packages require QC verification and human approval before manual publishing.

## Features

- **Overview**: Marketing Command Center with greeting, date, active workspace indicator, 5 KPI cards, QC pipeline summary, two dedicated business workspace showcase cards, platform activity cards, and recent content cards.
- **Create Content (6-Step Guided Studio)**:
  - Business → Channel (business-scoped, derived platform) → Backend Format (`Reels`, `Carousel posts`, `Stories`, `Static posts`, `Long-form videos`, `YouTube Shorts`, `Community posts`) → Language (`English` / `Hindi`).
  - Content Brief with **Topic Fit Validation** (`POST /topics/validate`) classifying `relevant`, `ambiguous` (warning confirmation + alternatives), and `unrelated` / cross-business mismatches (blocked unless explicitly overridden with an audited reason).
  - Three explicit Grounding Modes: **Standalone**, **Research-Backed** (`POST /research`), and **Research + Strategy-Backed** (`POST /strategy`), with inline research findings/sources inspection, guardrail callouts, and structured Strategy preview before generating.
- **Content Library**: Visual gallery (`Grid` / `List` modes) with `GET /content` pagination, keyword search, and combinable filters.
- **Content Details, Editor & Selective Regeneration**:
  - Dedicated previews for all 7 formats with one-click copy controls across hooks, scripts, captions, CTAs, tags, visual prompts, thumbnail concepts, sources, and verification claims.
  - Edit draft/revision packages via `PATCH /content/{id}` with version bumps, QC/approval resets, and HTTP 409 lock protection.
  - **Regenerate Section** tab powered by `POST /content/{id}/regenerate-section` to refine a hook, CTA, caption, thumbnail, single scene/slide/frame, YouTube title option, or translate a section to Hindi without overwriting the whole package.
- **Quality Control**: Trigger `POST /content/{id}/quality-check` and inspect color-coded status (`PASS` / `WARNING` / `FAIL` / `NOT_RUN`), scores, prominent blocking issues, and grouped deterministic vs. Gemini qualitative checks.
- **Approval Center**: Review queue + split-view preview with QC-gated submission (`POST /content/{id}/submit`), human-confirmed approval (`POST /content/{id}/approve`), and reason-required rejection (`POST /content/{id}/reject`).
- **Settings**: Backend `/health` check and live business/channel reference cards without exposing API keys.

## Windows Setup & Running

### 1. Start the FastAPI Backend (Terminal 1)

```powershell
cd D:\Desktop\vscode\RGC\Multi_AI_Content\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

### 2. Install & Start the Streamlit Frontend (Terminal 2)

```powershell
cd D:\Desktop\vscode\RGC\Multi_AI_Content\frontend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501
```

Open in browser:
- Frontend UI: http://localhost:8501
- Backend Swagger: http://127.0.0.1:8000/docs

## Running Frontend Tests

```powershell
cd D:\Desktop\vscode\RGC\Multi_AI_Content\frontend
.\.venv\Scripts\python.exe -m pytest
```
