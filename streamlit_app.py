"""Single-container cloud entrypoint for Streamlit Community Cloud + Supabase PostgreSQL."""

import importlib.util
import os
from pathlib import Path
import sys
import threading
import time
from typing import Any

import httpx
import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"
BACKEND_DIR = ROOT_DIR / "backend"

for path_entry in (str(FRONTEND_DIR), str(BACKEND_DIR)):
    if path_entry not in sys.path:
        sys.path.append(path_entry)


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


def _sync_secrets_to_env() -> None:
    """Expose top-level scalar Streamlit secrets as environment variables for FastAPI Settings."""
    try:
        secrets_obj: Any = st.secrets
        keys = list(secrets_obj.keys())
    except Exception:
        return

    for key in keys:
        try:
            val = secrets_obj[key]
        except Exception:
            continue
        if isinstance(val, (str, int, float, bool)):
            os.environ.setdefault(str(key), str(val))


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


@st.cache_resource
def _launch_embedded_uvicorn() -> threading.Thread:
    """Start FastAPI (app.main:app) once per container on 127.0.0.1:8000 in a daemon thread."""
    import uvicorn

    config = uvicorn.Config(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        log_level="warning",
    )
    server = uvicorn.Server(config)
    # Signal handlers can only be registered on the main interpreter thread.
    server.install_signal_handlers = lambda: None

    thread = threading.Thread(target=server.run, name="embedded-fastapi", daemon=True)
    thread.start()
    return thread


def maybe_start_embedded_backend(max_wait_seconds: float = 8.0) -> None:
    """When AUTO_START_BACKEND/EMBED_BACKEND is enabled, ensure FastAPI is live on 127.0.0.1:8000."""
    _sync_secrets_to_env()
    if not _should_auto_start_backend():
        return
    if _is_backend_healthy(timeout=0.5):
        return

    _launch_embedded_uvicorn()
    deadline = time.monotonic() + max_wait_seconds
    while time.monotonic() < deadline:
        if _is_backend_healthy(timeout=0.5):
            return
        time.sleep(0.25)


def run_studio() -> None:
    maybe_start_embedded_backend()
    frontend_app.main()


if __name__ == "__main__":
    run_studio()
