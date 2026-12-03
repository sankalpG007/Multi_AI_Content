# Architecture — Multi-Agent AI Marketing Studio (Phase 1)

## Overview

Phase 1 implements a deterministic, single-orchestrator FastAPI backend for two independent businesses, four social media channels, and two languages (`English` and `Hindi`).

Key architectural principles:
1. **Strict Brand Isolation**: The `OrchestratorAgent` deterministically validates `business_id`, `channel_id`, channel ownership, active status, and supported language before any LLM call runs. An LLM never selects or switches business/channel context.
2. **Grounded Research**: `ResearchAgent` fetches live web sources from Tavily first, then synthesizes findings with Google Gemini (`google-genai`). Returned source references are verified against actual Tavily URLs so citations cannot be fabricated.
3. **Accuracy & Compliance Guardrails**:
   - **Real Estate** (`real_estate`): Separates general market research from company-specific claims (pricing, RERA approvals, availability, amenities, ROI, location claims, achievements) and flags unverified company claims.
   - **Numerology** (`numerology`): Distinguishes numerology/astrology traditions and beliefs from scientifically established facts, prohibits outcome guarantees, and flags service/pricing/credential claims for company verification.
4. **Pending Channel Rules Preserved**: Unconfirmed channel attributes (`target_audience`, `brand_tone`, `posting_frequency`, `visual_guidelines`, `hashtag_and_keyword_guidelines`) remain explicitly marked pending; `StrategyAgent` labels target audience outputs as hypotheses until confirmed.
5. **Local Workflow Automation**: n8n runs locally via Docker Compose (`127.0.0.1:5678`) and reaches the Windows-hosted FastAPI backend via `http://host.docker.internal:8000`.

## System Architecture Diagram

```mermaid
flowchart LR
    User["User / Swagger UI / Client"] --> API["FastAPI Backend (Windows :8000)"]
    N8N["n8n Docker Container (:5678)"] -->|"http://host.docker.internal:8000"| API

    API --> Orch["OrchestratorAgent (Deterministic Validation & Routing)"]
    Orch --> Profiles["Business & Channel Registries + JSON Profiles"]
    Orch --> Research["ResearchAgent"]
    Orch --> Strategy["StrategyAgent"]

    Research --> Tavily["TavilyService (Tavily Web Search)"]
    Research --> Gemini["GeminiService (google-genai SDK)"]
    Strategy --> Gemini

    API --> DB[("SQLite Database (SQLAlchemy)")]
    Orch --> DB
```

## Persistence Model (SQLite)

Tables initialized automatically on startup via `init_db()`:
- `business_profiles`: Synced reference records for `real_estate` and `numerology`.
- `channel_profiles`: Synced reference records for `real_estate_instagram`, `real_estate_youtube`, `numerology_instagram`, and `numerology_youtube`.
- `campaigns`: Campaign records (`manual` from `/research`, `ai_suggested` from `/campaigns/ideas`).
- `research_results`: Tavily query, summary, structured sources, findings, content angles, keywords, verification claims, and limitations.
- `strategy_results`: Strategy outputs linked to a campaign and saved research result.
