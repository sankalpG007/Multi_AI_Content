"""Vercel Python serverless entrypoint for the FastAPI backend."""

from pathlib import Path
import sys

ROOT_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT_DIR / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app as _fastapi_app  # noqa: E402


class _StripApiPrefixMiddleware:
    """Strip leading /api prefix when Vercel forwards /api/* requests to this function."""

    def __init__(self, asgi_app):
        self._app = asgi_app

    async def __call__(self, scope, receive, send):
        if scope.get("type") in ("http", "websocket"):
            path = scope.get("path", "")
            if path == "/api":
                scope = dict(scope, path="/")
            elif path.startswith("/api/"):
                scope = dict(scope, path=path[4:])
        await self._app(scope, receive, send)


app = _StripApiPrefixMiddleware(_fastapi_app)
