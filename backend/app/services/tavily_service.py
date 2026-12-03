"""Wrapper around the Tavily Python SDK for grounded web research."""

import logging
from typing import Any, List, Optional

from tavily import TavilyClient

from app.config import Settings, get_settings
from app.schemas.research import SourceReference
from app.services.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


class TavilyService:
    """Safe, timeout-enforced wrapper for Tavily web search."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        client: Optional[Any] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._injected_client = client

    def _get_client(self) -> Any:
        if self._injected_client is not None:
            return self._injected_client
        api_key = self._settings.get_tavily_api_key()
        if not api_key:
            raise ExternalServiceError(
                service="tavily",
                message="Tavily API key is not configured. Set TAVILY_API_KEY in backend/.env.",
                error_code="tavily_not_configured",
                status_code=503,
                retryable=False,
            )
        return TavilyClient(api_key=api_key)

    def search(
        self,
        query: str,
        *,
        max_results: Optional[int] = None,
        search_depth: Optional[str] = None,
    ) -> List[SourceReference]:
        """Run a Tavily web search and return validated SourceReference records."""
        client = self._get_client()
        resolved_max = max_results or self._settings.tavily_max_results
        resolved_depth = search_depth or self._settings.tavily_search_depth

        try:
            logger.info("Running Tavily search", extra={"service": "tavily"})
            raw = client.search(
                query=query,
                search_depth=resolved_depth,
                max_results=resolved_max,
                include_answer=False,
                timeout=float(self._settings.tavily_timeout_seconds),
            )
        except ExternalServiceError:
            raise
        except TimeoutError as exc:
            logger.error("Tavily request timed out")
            raise ExternalServiceError(
                service="tavily",
                message="Tavily web research request timed out.",
                error_code="tavily_timeout",
                status_code=504,
                retryable=True,
            ) from exc
        except Exception as exc:
            logger.error("Tavily search failed: %s", type(exc).__name__)
            raise ExternalServiceError(
                service="tavily",
                message="Tavily web research request failed.",
                error_code="tavily_request_failed",
                status_code=502,
                retryable=True,
                detail=type(exc).__name__,
            ) from exc

        return self._normalize_results(raw)

    @staticmethod
    def _normalize_results(raw: Any) -> List[SourceReference]:
        if not isinstance(raw, dict):
            raise ExternalServiceError(
                service="tavily",
                message="Tavily returned an unexpected response format.",
                error_code="tavily_invalid_response",
                status_code=502,
                retryable=True,
            )

        items = raw.get("results") or []
        sources: List[SourceReference] = []
        seen_urls = set()

        for item in items:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "").strip()
            if not (url.startswith("http://") or url.startswith("https://")):
                continue
            if url in seen_urls:
                continue
            seen_urls.add(url)

            title = str(item.get("title") or "Untitled Source").strip()
            snippet = str(item.get("content") or item.get("snippet") or "").strip()
            score_raw = item.get("score")
            score = float(score_raw) if isinstance(score_raw, (int, float)) else None

            sources.append(
                SourceReference(
                    title=title[:300],
                    url=url,
                    snippet=snippet[:1200],
                    score=score,
                )
            )
        return sources
