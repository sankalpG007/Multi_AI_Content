"""Custom domain and service exceptions for safe error handling."""

from typing import Any, Dict, Optional


class MarketingStudioError(Exception):
    """Base exception for application errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "application_error",
        status_code: int = 400,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.details = details


class ValidationRoutingError(MarketingStudioError):
    """Raised when business, channel, language, or routing validation fails."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "invalid_routing",
        status_code: int = 400,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message, error_code=error_code, status_code=status_code, details=details)


class ResourceNotFoundError(MarketingStudioError):
    """Raised when a requested entity does not exist."""

    def __init__(self, message: str, *, error_code: str = "not_found") -> None:
        super().__init__(message, error_code=error_code, status_code=404)


class InvalidStateTransitionError(MarketingStudioError):
    """Raised when an approval or QC workflow state transition is not permitted."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "invalid_state_transition",
    ) -> None:
        super().__init__(message, error_code=error_code, status_code=409)


class ExternalServiceError(MarketingStudioError):
    """Raised when Tavily or Gemini is unconfigured, times out, or fails safely."""

    def __init__(
        self,
        service: str,
        message: str,
        *,
        error_code: str = "external_service_error",
        status_code: int = 502,
        retryable: bool = True,
        detail: Optional[str] = None,
    ) -> None:
        super().__init__(message, error_code=error_code, status_code=status_code)
        self.service = service
        self.retryable = retryable
        self.detail = detail
