# Cloud Deployment Guide — Streamlit Community Cloud + Supabase PostgreSQL (100% Free Tier)

This guide deploys **Multi-Agent AI Marketing Studio** as a single free-tier Streamlit Community Cloud app backed by persistent **Supabase PostgreSQL**, while keeping local SQLite development untouched.

---

## 1. Create a Free Supabase PostgreSQL Database

1. Sign in to [Supabase](https://supabase.com/) and create a new **Free** project.
2. Open **Project Settings → Database** (or click **Connect** at the top of the project dashboard).
3. Under **Connection string**, select **Session Pooler** (or **Transaction Pooler**) so you get an **IPv4-compatible** URI:
   - Streamlit Community Cloud containers run on IPv4 networks, whereas Supabase's direct `db.<ref>.supabase.co` host is IPv6-only unless IPv4 add-on is purchased. Always copy the **Pooler** URI (`aws-0-<region>.pooler.supabase.com:5432` or `:6543`).
4. Replace `[YOUR-PASSWORD]` with your database password:
   ```text
   postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres
   ```
   > **Note:** The backend automatically normalizes `postgres://` and `postgresql://` to `postgresql+psycopg://` with `pool_pre_ping=True`.

---

## 2. Deploy on Streamlit Community Cloud

1. Push this repository to GitHub (including `streamlit_app.py`, `requirements.txt`, `.streamlit/config.toml`, `backend/`, `frontend/`, and `data/`).
2. Go to [share.streamlit.io](https://share.streamlit.io/) → **New app**.
3. Configure deployment settings:
   - **Repository:** `<your-github-username>/Multi_AI_Content`
   - **Branch:** `main`
   - **Main file path:** `streamlit_app.py`
4. Open **Advanced settings → Secrets** and paste the following TOML configuration:

```toml
# Supabase IPv4 Session Pooler URL (PostgreSQL)
DATABASE_URL = "postgresql://postgres.<project-ref>:<your-password>@aws-0-<region>.pooler.supabase.com:5432/postgres"

# Embedded FastAPI server (runs automatically on 127.0.0.1:8000 inside Streamlit Cloud)
AUTO_START_BACKEND = "true"

# AI & Search API keys
GEMINI_API_KEY = "your-google-ai-studio-api-key"
TAVILY_API_KEY = "your-tavily-api-key"

# Optional model override (default: gemini-2.5-flash)
GEMINI_MODEL = "gemini-2.5-flash"

# Optional team passcode screen (leave empty/omit to disable)
APP_ACCESS_PASSCODE = "choose-a-strong-team-passcode"
```

5. Click **Deploy!**. On first boot, `streamlit_app.py` launches FastAPI in the background, initializes all SQLite/PostgreSQL tables via SQLAlchemy, seeds both brand workspaces (`real_estate` and `numerology`), and unlocks the Neo-Brutalist Studio UI.

---

## 3. Notes on Persistence & Local Development

- **PostgreSQL Persistence:** All brands, channel guidelines, verified company facts, content packages, QC reports, approval records, IST schedules, templates, and post performance metrics persist in Supabase across container restarts.
- **Ephemeral Media Disk:** Uploaded logos and visuals saved to `data/brand_assets` / `data/generated_media` live on Streamlit Cloud's ephemeral container filesystem and reset if the app reboots.
- **Local Dev Unchanged:** Running the backend (`uvicorn app.main:app --reload`) and frontend (`streamlit run app.py`) locally with default `sqlite:///marketing_studio.db` and `AUTO_START_BACKEND` unset continues to behave identically.
