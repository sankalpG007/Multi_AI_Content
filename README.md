# Multi-Agent AI Marketing Studio (Phase 1)

Phase 1 backend and local automation foundation for a Multi-Agent AI Marketing Studio serving two independent brands, four social media channels, and two languages (`English` and `Hindi`).

## Brands & Channels

| Business ID | Company Name | Channels | Target Market | Languages |
|---|---|---|---|---|
| `real_estate` | Real Game Changer by Dr. Amol Mourya | `real_estate_instagram`, `real_estate_youtube` | Pan India | English, Hindi |
| `numerology` | Megha Maurya - Numerology & Astro | `numerology_instagram`, `numerology_youtube` | Pan India | English, Hindi |

## Architecture Summary

- **Deterministic Orchestrator** (`app/agents/orchestrator.py`): Validates `business_id`, `channel_id`, channel ownership, active status, and `language` before routing to research or strategy agents.
- **Research Agent** (`app/agents/research_agent.py`): Runs Tavily web search and synthesizes grounded findings with Google Gemini (`google-genai`), filtering citations to actual Tavily URLs and attaching company verification reminders and epistemic limitations.
- **Strategy Agent** (`app/agents/strategy_agent.py`): Generates AI campaign ideas and research-backed Phase 1 strategies constrained to channel-specific formats, labeling unconfirmed target audiences as hypotheses.
- **Persistence** (`app/database.py`, `app/models/entities.py`): SQLite + SQLAlchemy tables for `BusinessProfile`, `ChannelProfile`, `Campaign`, `ResearchResult`, and `StrategyResult`.
- **Workflow Automation** (`n8n/docker-compose.yml`): Local Dockerized n8n calling Windows FastAPI via `http://host.docker.internal:8000`.

See [docs/architecture.md](docs/architecture.md) for the Mermaid system diagram.

## Directory Structure

```text
Multi_AI_Content/
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── logging_config.py
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── agents/
│   │   ├── businesses/
│   │   ├── channels/
│   │   ├── services/
│   │   └── repositories/
│   ├── tests/
│   ├── requirements.txt
│   ├── pytest.ini
│   └── .env.example
├── data/
│   ├── channel_profiles/
│   ├── business_knowledge/
│   ├── brand_assets/
│   └── campaigns/
├── n8n/
│   ├── docker-compose.yml
│   └── workflows/
├── docs/
│   ├── architecture.md
│   ├── setup.md
│   └── api.md
├── .gitignore
└── README.md
```

## Prerequisites

- Python 3.10+ (3.11+ supported)
- Docker Desktop (for running n8n)
- Google Gemini API key (`GEMINI_API_KEY`)
- Tavily API key (`TAVILY_API_KEY`)

## Windows Setup

1. **Create and activate virtual environment**:
   ```powershell
   cd D:\Desktop\vscode\RGC\Multi_AI_Content\backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies**:
   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```
3. **Configure environment variables**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Set `GEMINI_API_KEY`, `TAVILY_API_KEY`, and optionally `GEMINI_MODEL` (default `gemini-2.5-flash`) inside `backend\.env`.

## Starting FastAPI & Swagger UI

From `backend\`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- Health check: http://127.0.0.1:8000/health
- Swagger docs: http://127.0.0.1:8000/docs


cd D:\Desktop\vscode\RGC\Multi_AI_Content\frontend
.\.venv\Scripts\python.exe -m streamlit run app.py --server.port 8501

## Starting n8n (Docker Compose)

From `n8n\`:

```powershell
docker compose up -d
```

- n8n UI (bound to localhost only): http://localhost:5678
- Workflow template: `n8n/workflows/phase1_research_workflow.json` (calls `http://host.docker.internal:8000/research`)

## API Examples

Check health and profiles:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
Invoke-RestMethod http://127.0.0.1:8000/businesses
Invoke-RestMethod http://127.0.0.1:8000/channels
```

Run topic research:

```powershell
$body = @{
  business_id = "real_estate"
  channel_id  = "real_estate_instagram"
  topic       = "RERA verification checklist for Indian homebuyers"
  language    = "English"
  objective   = "Home-buying awareness"
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/research -ContentType "application/json" -Body $body
```

## Running Tests

Tests use an isolated temporary SQLite database and mocked Tavily/Gemini clients (no paid API calls or real keys needed):

```powershell
cd D:\Desktop\vscode\RGC\Multi_AI_Content\backend
.\.venv\Scripts\python.exe -m pytest
```

## Troubleshooting

- **`503 gemini_not_configured` or `tavily_not_configured`**: Ensure `backend\.env` exists and placeholder values were replaced with valid keys.
- **Gemini model error (`404` / unsupported model)**: Update `GEMINI_MODEL` in `backend\.env` after listing models available to your key (see [docs/setup.md](docs/setup.md)).
- **n8n cannot reach FastAPI**: Confirm FastAPI was started with `--host 0.0.0.0 --port 8000` (not `127.0.0.1` only) and Windows Firewall allows local Docker bridge traffic to port `8000`.
- **PowerShell execution policy blocks `Activate.ps1`**: Invoke `.\.venv\Scripts\python.exe` directly or run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
