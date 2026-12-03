"""Structured logging configuration with secret redaction."""

import json
import logging
import re
from datetime import datetime, timezone
from typing import Iterable, List


class SecretRedactionFilter(logging.Filter):
    """Mask known API key values and common key patterns before log emission."""

    _PATTERN = re.compile(r"(AIza[0-9A-Za-z\-_]{20,}|tvly-[0-9A-Za-z\-_]{10,})")

    def __init__(self, secrets: Iterable[str] = ()) -> None:
        super().__init__()
        self._secrets: List[str] = [s for s in secrets if s and len(s) >= 8]

    def _redact(self, text: str) -> str:
        sanitized = self._PATTERN.sub("[REDACTED_KEY]", text)
        for secret in self._secrets:
            if secret in sanitized:
                sanitized = sanitized.replace(secret, "[REDACTED]")
        return sanitized

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = self._redact(record.msg)
        if record.args:
            if isinstance(record.args, dict):
                record.args = {
                    k: self._redact(v) if isinstance(v, str) else v
                    for k, v in record.args.items()
                }
            elif isinstance(record.args, tuple):
                record.args = tuple(
                    self._redact(arg) if isinstance(arg, str) else arg
                    for arg in record.args
                )
        return True


class JsonLogFormatter(logging.Formatter):
    """Emit structured JSON log lines for easier parsing and observability."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in ("request_id", "business_id", "channel_id", "campaign_id", "service"):
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False)


def configure_logging(log_level: str = "INFO", secrets: Iterable[str] = ()) -> None:
    """Configure root logger with structured JSON formatting and secret redaction."""
    root = logging.getLogger()
    level = getattr(logging, log_level.upper(), logging.INFO)
    root.setLevel(level)

    handler = logging.StreamHandler()
    handler.setLevel(level)
    handler.setFormatter(JsonLogFormatter())
    handler.addFilter(SecretRedactionFilter(secrets=secrets))

    root.handlers.clear()
    root.addHandler(handler)
