# Setup Guide (Windows)

## 1. Prerequisites

- Windows 10 / 11
- Python 3.10+ (tested locally with Python 3.10.0; compatible with Python 3.11+)
- Docker Desktop (required only to run n8n locally)
- API keys (kept locally in `backend/.env`, never committed):
  - Google Gemini API key (`GEMINI_API_KEY`)
  - Tavily API key (`TAVILY_API_KEY`)

## 2. Python Virtual Environment & Dependencies

From the project root (`D:\Desktop\vscode\RGC\Multi_AI_Content`):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 3. Environment Configuration

Copy `.env.example` to `.env` inside `backend\`:

```powershell
Copy-Item .env.example .env
```

Edit `backend\.env` and set your real credentials:
- `GEMINI_API_KEY`
- `TAVILY_API_KEY`
- `GEMINI_MODEL` (defaults to `gemini-2.5-flash`)

### Changing or Verifying the Gemini Model

Set `GEMINI_MODEL` in `backend\.env`. To check which models are enabled for your API key with the installed `google-genai` SDK:

```powershell
.\.venv\Scripts\python.exe -c "import os; from dotenv import load_dotenv; from google import genai; load_dotenv('.env'); client = genai.Client(api_key=os.environ['GEMINI_API_KEY']); print([m.name for m in client.models.list()])"
```

## 4. Database Initialization

SQLite tables and business/channel reference rows are created automatically when FastAPI starts (`init_db()`). You can also initialize the database manually:

```powershell
.\.venv\Scripts\python.exe -c "from app.database import init_db; init_db()"
```

## 5. Start the FastAPI Backend

From `backend\`:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open Swagger UI in your browser:
- http://127.0.0.1:8000/docs

## 6. Start n8n with Docker Compose

From `n8n\`:

```powershell
cd ..\n8n
docker compose up -d
```

Open n8n locally:
- http://localhost:5678

Import `n8n/workflows/phase1_research_workflow.json` inside the n8n UI. The HTTP Request node is pre-configured to call:
- `http://host.docker.internal:8000/research`

To stop n8n:

```powershell
docker compose down
```

## 7. Run Automated Tests (No Real API Keys Required)

From `backend\`:

```powershell
.\.venv\Scripts\python.exe -m pytest
```
