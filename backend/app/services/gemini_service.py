"""Wrapper around the official Google GenAI SDK (google-genai)."""

import base64
import io
import logging
from typing import Any, Optional, Tuple, Type, TypeVar

from google import genai
from google.genai import errors as genai_errors
from google.genai import types
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, ValidationError

from app.config import Settings, get_settings
from app.services.exceptions import ExternalServiceError

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_TEXT_FALLBACK_MODELS: Tuple[str, ...] = (
    "gemini-2.5-flash",
    "gemini-3.8-flash",
    "gemini-3.1-flash-lite",
    "gemini-2.5-flash-lite",
)

_IMAGE_FALLBACK_MODELS: Tuple[str, ...] = (
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-lite-image",
)


class GeminiService:
    """Safe, timeout-enforced wrapper for structured Gemini generation."""

    def __init__(
        self,
        settings: Optional[Settings] = None,
        client: Optional[Any] = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._injected_client = client

    @property
    def model_name(self) -> str:
        return self._settings.gemini_model

    @property
    def image_model_name(self) -> str:
        return self._settings.gemini_image_model

    def _get_client(self) -> Any:
        if self._injected_client is not None:
            return self._injected_client
        api_key = self._settings.get_gemini_api_key()
        if not api_key:
            raise ExternalServiceError(
                service="gemini",
                message="Gemini API key is not configured. Set GEMINI_API_KEY in backend/.env.",
                error_code="gemini_not_configured",
                status_code=503,
                retryable=False,
            )
        timeout_ms = self._settings.gemini_timeout_seconds * 1000
        return genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=timeout_ms),
        )

    def generate_structured(
        self,
        prompt: str,
        *,
        response_model: Type[T],
        system_instruction: str,
        temperature: float = 0.2,
        image_bytes: Optional[bytes] = None,
        image_mime_type: Optional[str] = None,
    ) -> T:
        """Generate structured JSON validated against a Pydantic response_model with model fallback."""
        client = self._get_client()
        config = types.GenerateContentConfig(
            system_instruction=system_instruction,
            temperature=temperature,
            response_mime_type="application/json",
            response_schema=response_model,
        )
        request_contents: Any = prompt
        if image_bytes:
            request_contents = [
                prompt,
                types.Part.from_bytes(
                    data=image_bytes,
                    mime_type=image_mime_type or "image/png",
                ),
            ]

        response: Any = None
        last_error: Optional[Tuple[Optional[int], str, str]] = None

        for candidate_model in self._candidate_text_models():
            try:
                logger.info(
                    "Calling Gemini structured generation",
                    extra={"service": "gemini", "model": candidate_model},
                )
                response = client.models.generate_content(
                    model=candidate_model,
                    contents=request_contents,
                    config=config,
                )
                break
            except ExternalServiceError:
                raise
            except genai_errors.APIError as exc:
                err_code, err_reason = self._extract_api_error_info(exc)
                logger.warning(
                    "Gemini API error on %s: status=%s reason=%s",
                    candidate_model,
                    err_code,
                    err_reason,
                )
                last_error = (err_code, err_reason, candidate_model)
                if err_code in (404, 429, 503):
                    continue
                raise self._build_api_error(
                    code=err_code,
                    reason=err_reason,
                    model_name=candidate_model,
                    operation="generation",
                ) from exc
            except TimeoutError as exc:
                logger.error("Gemini request timed out")
                raise ExternalServiceError(
                    service="gemini",
                    message="Gemini request timed out.",
                    error_code="gemini_timeout",
                    status_code=504,
                    retryable=True,
                ) from exc
            except Exception as exc:
                logger.error("Unexpected Gemini client error: %s", type(exc).__name__)
                raise ExternalServiceError(
                    service="gemini",
                    message="Gemini generation failed unexpectedly.",
                    error_code="gemini_unexpected_error",
                    status_code=502,
                    retryable=True,
                    detail=type(exc).__name__,
                ) from exc

        if response is None:
            if last_error is not None:
                code, reason, failed_model = last_error
                raise self._build_api_error(
                    code=code,
                    reason=reason,
                    model_name=failed_model,
                    operation="generation",
                )
            raise ExternalServiceError(
                service="gemini",
                message="Gemini generation failed across all candidate models.",
                error_code="gemini_api_error",
                status_code=502,
                retryable=True,
            )

        return self._parse_response(response, response_model)

    @staticmethod
    def _ordered_unique_models(
        primary: Optional[str],
        fallbacks: Tuple[str, ...],
    ) -> Tuple[str, ...]:
        configured = (primary or "").strip()
        ordered = []
        if configured:
            ordered.append(configured)
        ordered.extend(fallbacks)
        return tuple(dict.fromkeys(ordered))

    def _candidate_text_models(self) -> Tuple[str, ...]:
        return self._ordered_unique_models(
            self._settings.gemini_model,
            _TEXT_FALLBACK_MODELS,
        )

    def _candidate_image_models(self) -> Tuple[str, ...]:
        return self._ordered_unique_models(
            self._settings.gemini_image_model,
            _IMAGE_FALLBACK_MODELS,
        )

    def _extract_api_error_info(
        self,
        exc: genai_errors.APIError,
    ) -> Tuple[Optional[int], str]:
        raw_code = getattr(exc, "code", None)
        code = int(raw_code) if isinstance(raw_code, int) else None
        raw_msg = str(getattr(exc, "message", None) or str(exc) or "Upstream API error").strip()
        secret = self._settings.get_gemini_api_key()
        if secret:
            raw_msg = raw_msg.replace(secret, "[REDACTED]")
        concise_reason = " ".join(raw_msg.split())[:220]
        return code, concise_reason

    def _build_api_error(
        self,
        *,
        code: Optional[int],
        reason: str,
        model_name: str,
        operation: str = "image generation",
    ) -> ExternalServiceError:
        code_label = f"HTTP {code}" if code is not None else "Upstream error"
        status_code = 429 if code == 429 else 502
        error_code = "gemini_quota_exceeded" if code == 429 else "gemini_api_error"
        return ExternalServiceError(
            service="gemini",
            message=f"Gemini {operation} failed on {model_name} ({code_label}): {reason}",
            error_code=error_code,
            status_code=status_code,
            retryable=True,
            detail=code_label,
        )

    def generate_image(
        self,
        prompt: str,
        *,
        aspect_ratio: str = "1:1",
    ) -> Tuple[bytes, str]:
        """Generate an image via native Gemini image output with model fallback and Pillow validation."""
        client = self._get_client()
        primary_config = types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio=aspect_ratio),
        )

        response: Any = None
        last_error: Optional[Tuple[Optional[int], str, str]] = None

        for candidate_model in self._candidate_image_models():
            try:
                logger.info(
                    "Calling Gemini native image generation",
                    extra={"service": "gemini", "model": candidate_model},
                )
                response = client.models.generate_content(
                    model=candidate_model,
                    contents=prompt,
                    config=primary_config,
                )
                break
            except ExternalServiceError:
                raise
            except genai_errors.APIError as exc:
                err_code, err_reason = self._extract_api_error_info(exc)
                logger.warning(
                    "Gemini image API error on %s: status=%s reason=%s",
                    candidate_model,
                    err_code,
                    err_reason,
                )
                lowered_reason = err_reason.lower()
                if err_code == 400 and (
                    "image_config" in lowered_reason or "aspect_ratio" in lowered_reason
                ):
                    retry_prompt = f"{prompt} (Aspect ratio: {aspect_ratio})"
                    retry_config = types.GenerateContentConfig(response_modalities=["IMAGE"])
                    try:
                        response = client.models.generate_content(
                            model=candidate_model,
                            contents=retry_prompt,
                            config=retry_config,
                        )
                        break
                    except genai_errors.APIError as retry_exc:
                        err_code, err_reason = self._extract_api_error_info(retry_exc)
                        logger.warning(
                            "Gemini image retry without image_config failed on %s: status=%s reason=%s",
                            candidate_model,
                            err_code,
                            err_reason,
                        )
                    except TimeoutError as retry_to:
                        logger.error("Gemini image request timed out")
                        raise ExternalServiceError(
                            service="gemini",
                            message="Gemini image generation timed out.",
                            error_code="gemini_timeout",
                            status_code=504,
                            retryable=True,
                        ) from retry_to

                last_error = (err_code, err_reason, candidate_model)
                if err_code in (404, 503):
                    continue
                raise self._build_api_error(
                    code=err_code,
                    reason=err_reason,
                    model_name=candidate_model,
                ) from exc
            except TimeoutError as exc:
                logger.error("Gemini image request timed out")
                raise ExternalServiceError(
                    service="gemini",
                    message="Gemini image generation timed out.",
                    error_code="gemini_timeout",
                    status_code=504,
                    retryable=True,
                ) from exc
            except Exception as exc:
                logger.error("Unexpected Gemini image client error: %s", type(exc).__name__)
                raise ExternalServiceError(
                    service="gemini",
                    message="Gemini image generation failed unexpectedly.",
                    error_code="gemini_unexpected_error",
                    status_code=502,
                    retryable=True,
                    detail=type(exc).__name__,
                ) from exc

        if response is None:
            if last_error is not None:
                code, reason, failed_model = last_error
                raise self._build_api_error(
                    code=code,
                    reason=reason,
                    model_name=failed_model,
                )
            raise ExternalServiceError(
                service="gemini",
                message="Gemini image generation failed across all candidate models.",
                error_code="gemini_api_error",
                status_code=502,
                retryable=True,
            )

        image_bytes, raw_mime = self._extract_image_part(response)
        try:
            with Image.open(io.BytesIO(image_bytes)) as img:
                img.load()
                detected_fmt = (img.format or "PNG").upper()
                mime_map = {
                    "PNG": "image/png",
                    "JPEG": "image/jpeg",
                    "JPG": "image/jpeg",
                    "WEBP": "image/webp",
                }
                mime_type = raw_mime or mime_map.get(detected_fmt, "image/png")
        except (UnidentifiedImageError, OSError, Exception) as exc:
            raise ExternalServiceError(
                service="gemini",
                message="Gemini returned corrupted or unreadable image data.",
                error_code="gemini_invalid_image",
                status_code=502,
                retryable=True,
            ) from exc

        return image_bytes, mime_type

    @staticmethod
    def _extract_image_part(response: Any) -> Tuple[bytes, Optional[str]]:
        candidates = getattr(response, "candidates", None) or []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            parts = getattr(content, "parts", None) or []
            for part in parts:
                inline = getattr(part, "inline_data", None)
                if inline is None:
                    continue
                data = getattr(inline, "data", None)
                if not data:
                    continue
                if isinstance(data, bytearray):
                    data = bytes(data)
                elif isinstance(data, str):
                    data = base64.b64decode(data)
                if isinstance(data, bytes) and data:
                    mime_type = getattr(inline, "mime_type", None)
                    return data, str(mime_type) if mime_type else None

        raise ExternalServiceError(
            service="gemini",
            message="Gemini response did not contain any generated image data.",
            error_code="gemini_empty_image",
            status_code=502,
            retryable=True,
        )

    @staticmethod
    def _parse_response(response: Any, response_model: Type[T]) -> T:
        parsed = getattr(response, "parsed", None)
        if isinstance(parsed, response_model):
            return parsed
        if isinstance(parsed, dict):
            try:
                return response_model.model_validate(parsed)
            except ValidationError as exc:
                raise ExternalServiceError(
                    service="gemini",
                    message="Gemini returned structured data that failed schema validation.",
                    error_code="gemini_invalid_output",
                    status_code=502,
                    retryable=True,
                ) from exc

        raw_text = getattr(response, "text", None)
        if not raw_text or not isinstance(raw_text, str):
            raise ExternalServiceError(
                service="gemini",
                message="Gemini returned an empty response.",
                error_code="gemini_empty_response",
                status_code=502,
                retryable=True,
            )
        try:
            return response_model.model_validate_json(raw_text)
        except ValidationError as exc:
            logger.error("Gemini JSON validation error")
            raise ExternalServiceError(
                service="gemini",
                message="Gemini returned invalid JSON for the requested schema.",
                error_code="gemini_invalid_json",
                status_code=502,
                retryable=True,
            ) from exc
