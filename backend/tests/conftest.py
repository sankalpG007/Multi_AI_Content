"""Shared pytest fixtures using isolated temporary SQLite databases and mocked clients."""

from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from app.config import Settings
from app.database import create_db_engine, init_db
from app.main import (
    create_app,
    get_db,
    get_gemini_service,
    get_tavily_service,
)
from app.services.gemini_service import GeminiService
from app.services.tavily_service import TavilyService


class FakeTavilyClient:
    """Deterministic fake Tavily client for offline tests."""

    def __init__(self, results: List[Dict[str, Any]] | None = None, error: Exception | None = None) -> None:
        self.results = results if results is not None else [
            {
                "title": "India Real Estate Buyer Guide",
                "url": "https://example.com/india-real-estate-guide",
                "content": "Overview of RERA registration checks, stamp duty, and homebuyer due diligence across India.",
                "score": 0.92,
            },
            {
                "title": "Home Buying Checklist India",
                "url": "https://example.com/home-buying-checklist",
                "content": "Key verification steps before booking residential property in India.",
                "score": 0.88,
            },
        ]
        self.error = error
        self.queries: List[str] = []

    def search(self, query: str, **_kwargs: Any) -> Dict[str, Any]:
        self.queries.append(query)
        if self.error is not None:
            raise self.error
        return {"results": self.results}


class FakeGeminiModels:
    """Fake client.models interface matching google-genai SDK."""

    def __init__(self, payloads: List[Any] | None = None, error: Exception | None = None) -> None:
        self._payloads = list(payloads or [])
        self.error = error
        self.calls: List[Dict[str, Any]] = []

    def generate_content(self, *, model: str, contents: str, config: Any) -> Any:
        self.calls.append({"model": model, "contents": contents, "config": config})
        if self.error is not None:
            raise self.error
        if not self._payloads:
            raise AssertionError("FakeGeminiModels ran out of queued responses.")
        next_item = self._payloads.pop(0)
        if isinstance(next_item, str):
            return SimpleNamespace(parsed=None, text=next_item)
        return SimpleNamespace(parsed=next_item, text=None)


class FakeGeminiClient:
    """Fake google-genai Client."""

    def __init__(self, payloads: List[Any] | None = None, error: Exception | None = None) -> None:
        self.models = FakeGeminiModels(payloads=payloads, error=error)


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    db_path = tmp_path / "test_marketing_studio.db"
    return Settings(
        database_url=f"sqlite:///{db_path.as_posix()}",
        gemini_api_key="test-gemini-placeholder-avoid",
        gemini_model="gemini-2.5-flash",
        tavily_api_key="test-tavily-placeholder-avoid",
        log_level="WARNING",
    )


@pytest.fixture()
def db_session_factory(test_settings: Settings):
    engine = create_db_engine(test_settings.database_url)
    session_factory = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    init_db(target_engine=engine, session_factory=session_factory)
    yield session_factory
    engine.dispose()


@pytest.fixture()
def db_session(db_session_factory):
    with db_session_factory() as session:
        yield session


@pytest.fixture()
def make_test_client(db_session_factory, test_settings: Settings):
    """Build a FastAPI TestClient with isolated DB and optionally injected fake services."""

    def _factory(
        *,
        tavily_service: TavilyService | None = None,
        gemini_service: GeminiService | None = None,
    ) -> TestClient:
        app = create_app()

        def _override_get_db():
            with db_session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = _override_get_db
        if tavily_service is not None:
            app.dependency_overrides[get_tavily_service] = lambda: tavily_service
        if gemini_service is not None:
            app.dependency_overrides[get_gemini_service] = lambda: gemini_service

        return TestClient(app)

    return _factory
