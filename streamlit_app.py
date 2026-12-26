"""Single-container cloud entrypoint for Streamlit Community Cloud + Supabase PostgreSQL."""

import importlib.util
import logging
import os
from pathlib import Path
import re
import sys
import threading
import time
import traceback
from typing import Any, Dict, List
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"
BACKEND_DIR = ROOT_DIR / "backend"

for path_entry in (str(BACKEND_DIR), str(FRONTEND_DIR)):
    if path_entry in sys.path:
        sys.path.remove(path_entry)
sys.path.insert(0, str(FRONTEND_DIR))
# Keep BACKEND_DIR ahead of FRONTEND_DIR so `app.*` always resolves to backend/app/.
sys.path.insert(0, str(BACKEND_DIR))


def _load_frontend_app() -> Any:
    """Load frontend/app.py under a unique module name so backend's `app` package never collides."""
    module_name = "marketing_studio_frontend_app"
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, FRONTEND_DIR / "app.py")
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load Streamlit entrypoint at {FRONTEND_DIR / 'app.py'}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


# Loading frontend/app.py executes st.set_page_config() cleanly as the first Streamlit call.
frontend_app = _load_frontend_app()

_HEALTH_URL = "http://127.0.0.1:8000/health"
_TRUTHY = {"1", "true", "yes", "on"}
_DB_PASSWORD_RE = re.compile(r"(postgres(?:ql)?(?:\+[a-zA-Z0-9_]+)?://[^:/\s]+:)([^@/\s]+)(@)")
_SECRET_ENV_KEYS = ("GEMINI_API_KEY", "TAVILY_API_KEY", "APP_ACCESS_PASSCODE")


def _ensure_supabase_sslmode(raw_url: str) -> str:
    """Append sslmode=require for Supabase PostgreSQL hosts when not explicitly specified."""
    cleaned = raw_url.strip()
    if not cleaned:
        return cleaned
    lowered = cleaned.lower()
    if not lowered.startswith(("postgres://", "postgresql://", "postgresql+")):
        return cleaned
    parts = urlsplit(cleaned)
    host = (parts.hostname or "").lower()
    if not (
        host == "supabase.com"
        or host == "supabase.co"
        or host.endswith(".supabase.com")
        or host.endswith(".supabase.co")
    ):
        return cleaned
    query_pairs = parse_qsl(parts.query, keep_blank_values=True)
    if any(k.lower() == "sslmode" for k, _ in query_pairs):
        return cleaned
    query_pairs.append(("sslmode", "require"))
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(query_pairs), parts.fragment)
    )


def _redact_secrets(raw_text: str) -> str:
    """Mask database passwords and API keys before logging or showing errors in UI."""
    redacted = _DB_PASSWORD_RE.sub(r"\1[REDACTED]\3", raw_text or "")
    for env_key in _SECRET_ENV_KEYS:
        secret_val = str(os.getenv(env_key) or "").strip()
        if secret_val and len(secret_val) >= 4:
            redacted = redacted.replace(secret_val, "[REDACTED]")
    return redacted


def _sync_secrets_to_env() -> None:
    """Expose top-level scalar Streamlit secrets as environment variables for FastAPI Settings."""
    try:
        secrets_obj: Any = st.secrets
        keys = list(secrets_obj.keys())
    except Exception:
        keys = []

    for key in keys:
        try:
            val = secrets_obj[key]
        except Exception:
            continue
        if isinstance(val, (str, int, float, bool)):
            os.environ.setdefault(str(key), str(val))

    db_url = os.getenv("DATABASE_URL")
    if db_url:
        normalized_db = _ensure_supabase_sslmode(db_url)
        if normalized_db != db_url:
            os.environ["DATABASE_URL"] = normalized_db


def _is_truthy(raw_value: Any) -> bool:
    return str(raw_value or "").strip().lower() in _TRUTHY


def _should_auto_start_backend() -> bool:
    return _is_truthy(os.getenv("AUTO_START_BACKEND")) or _is_truthy(os.getenv("EMBED_BACKEND"))


def _is_backend_healthy(timeout: float = 0.6) -> bool:
    try:
        resp = httpx.get(_HEALTH_URL, timeout=timeout)
        return resp.status_code == 200
    except httpx.HTTPError:
        return False


class _BufferedErrorLogHandler(logging.Handler):
    """Capture ERROR/CRITICAL log lines (including lifespan tracebacks) during uvicorn boot."""

    def __init__(self, sink: List[str]) -> None:
        super().__init__(level=logging.ERROR)
        self._sink = sink
        self.setFormatter(logging.Formatter("%(levelname)s [%(name)s] %(message)s"))

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            self._sink.append(msg)
        except Exception:
            pass


def _attach_error_handler(
    handler: logging.Handler, logger_names: tuple[str, ...]
) -> List[logging.Logger]:
    """Attach handler to every target logger if not already attached."""
    attached: List[logging.Logger] = []
    for logger_name in logger_names:
        target = logging.getLogger(logger_name)
        if handler not in target.handlers:
            target.addHandler(handler)
        attached.append(target)
    return attached


@st.cache_resource
def _launch_embedded_uvicorn() -> Dict[str, Any]:
    """Start FastAPI (app.main:app) once per container on 127.0.0.1:8000 in a daemon thread."""
    state: Dict[str, Any] = {"thread": None, "error": None, "logs": []}

    def _run_server() -> None:
        captured_logs: List[str] = state["logs"]
        log_handler = _BufferedErrorLogHandler(captured_logs)
        observed_logger_names = ("uvicorn.error", "uvicorn", "app", "sqlalchemy")
        observed_loggers = _attach_error_handler(log_handler, observed_logger_names)
        try:
            existing_app = sys.modules.get("app")
            if existing_app is not None and not hasattr(existing_app, "__path__"):
                sys.modules.pop("app", None)
            if str(BACKEND_DIR) in sys.path:
                sys.path.remove(str(BACKEND_DIR))
            sys.path.insert(0, str(BACKEND_DIR))

            existing_cfg = sys.modules.get("app.config")
            if existing_cfg is not None and hasattr(existing_cfg, "get_settings"):
                existing_cfg.get_settings.cache_clear()

            # Explicitly preflight app.main import & database connectivity before uvicorn
            # so PostgreSQL/Supabase/SQLAlchemy failures surface directly rather than only SystemExit: 3.
            import app.main  # noqa: F401
            from app.database import engine
            from sqlalchemy import text

            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            import uvicorn

            config = uvicorn.Config(
                "app.main:app",
                host="127.0.0.1",
                port=8000,
                log_level="warning",
            )
            # uvicorn.Config(...) resets uvicorn logger handlers via dictConfig; re-attach ours.
            observed_loggers = _attach_error_handler(log_handler, observed_logger_names)
            if hasattr(config, "load") and callable(config.load):
                config.load()
                observed_loggers = _attach_error_handler(log_handler, observed_logger_names)
            server = uvicorn.Server(config)
            # Signal handlers can only be registered on the main interpreter thread.
            server.install_signal_handlers = lambda: None
            server.run()
        except BaseException as exc:  # noqa: BLE001 - capture SystemExit & import/lifespan failures
            tb = traceback.format_exc()
            combined = "\n".join(part for part in [*captured_logs, tb] if part).strip()
            if not combined:
                combined = f"{type(exc).__name__}: {exc}"
            redacted = _redact_secrets(combined)
            state["error"] = redacted
            print(f"[EMBEDDED BACKEND STARTUP ERROR]\n{redacted}", flush=True)
        finally:
            for target_logger in observed_loggers:
                target_logger.removeHandler(log_handler)
            if state["error"] is None and captured_logs:
                redacted = _redact_secrets("\n".join(captured_logs))
                state["error"] = redacted
                print(f"[EMBEDDED BACKEND ERROR LOGS]\n{redacted}", flush=True)

    thread = threading.Thread(target=_run_server, name="embedded-fastapi", daemon=True)
    state["thread"] = thread
    thread.start()
    return state


def maybe_start_embedded_backend(max_wait_seconds: float = 20.0) -> bool:
    """When AUTO_START_BACKEND/EMBED_BACKEND is enabled, ensure FastAPI is live on 127.0.0.1:8000.

    Returns True when the studio UI should proceed normally, or False if the embedded backend
    failed to become healthy and a diagnostic error banner was rendered.
    """
    _sync_secrets_to_env()
    if not _should_auto_start_backend():
        return True
    if _is_backend_healthy(timeout=0.5):
        return True

    state = _launch_embedded_uvicorn()
    thread = state.get("thread")
    deadline = time.monotonic() + max_wait_seconds
    while time.monotonic() < deadline:
        if _is_backend_healthy(timeout=0.5):
            return True
        if state.get("error") and (thread is None or not thread.is_alive()):
            break
        time.sleep(0.25)

    captured_error = str(state.get("error") or "").strip()
    if not captured_error and state.get("logs"):
        captured_error = _redact_secrets("\n".join(str(x) for x in state["logs"]))
    if not captured_error:
        captured_error = (
            f"Embedded FastAPI backend on {_HEALTH_URL} did not become healthy within "
            f"{int(max_wait_seconds)}s and did not report an uncaught traceback. "
            "Check DATABASE_URL, GEMINI_API_KEY, and Manage app logs."
        )

    print(f"[EMBEDDED BACKEND UNREACHABLE]\n{captured_error}", flush=True)
    st.error(
        "Embedded FastAPI backend failed to start or answer `/health` on port 8000. "
        "See the redacted startup diagnostic below:"
    )
    st.code(captured_error, language=None)
    return False


def run_studio() -> None:
    if not maybe_start_embedded_backend():
        return
    frontend_app.main()


if __name__ == "__main__":
    run_studio()
