"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
_BACKEND_DATA_DIR = BACKEND_DIR / "data"
DATA_DIR = _BACKEND_DATA_DIR if _BACKEND_DATA_DIR.exists() else (PROJECT_ROOT / "data")
ENV_FILE = BACKEND_DIR / ".env"

# Load .env into process environment only if present; never fail when absent.
if ENV_FILE.exists():
    load_dotenv(dotenv_path=ENV_FILE, override=False)

_PLACEHOLDER_PREFIXES = ("your_", "replace_", "changeme", "placeholder")


def _is_real_secret(secret: Optional[SecretStr]) -> bool:
    """Return True if a secret is set and not a placeholder value."""
    if secret is None:
        return False
    raw = secret.get_secret_value().strip()
    if not raw:
        return False
    lowered = raw.lower()
    return not any(lowered.startswith(prefix) for prefix in _PLACEHOLDER_PREFIXES)


def resolve_database_url(database_url: str, base_dir: Path = BACKEND_DIR) -> str:
    """Anchor relative SQLite file URLs to base_dir while preserving absolute and in-memory URLs."""
    cleaned = database_url.strip()
    scheme, sep, rest = cleaned.partition(":///")
    if not sep or not scheme.lower().startswith("sqlite"):
        return cleaned
    if not rest or rest.startswith(":") or rest.startswith("file:"):
        return cleaned
    # Windows drive-letter path (e.g. D:/...), POSIX/4-slash root (/...), or UNC (\\...)
    if (
        rest.startswith(("/", "\\"))
        or (len(rest) >= 2 and rest[1] == ":")
        or Path(rest).is_absolute()
    ):
        return cleaned
    resolved = (base_dir / rest).resolve().as_posix()
    return f"{scheme}:///{resolved}"


def normalize_database_url(database_url: str, base_dir: Path = BACKEND_DIR) -> str:
    """Normalize SQLite relative paths and rewrite postgres:// or postgresql:// to postgresql+psycopg://."""
    cleaned = database_url.strip()
    if cleaned.startswith("postgres://"):
        return "postgresql+psycopg://" + cleaned[len("postgres://") :]
    if cleaned.startswith("postgresql://"):
        return "postgresql+psycopg://" + cleaned[len("postgresql://") :]
    return resolve_database_url(cleaned, base_dir=base_dir)


class Settings(BaseSettings):
    """Centralized application settings backed by environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = Field(default="Multi-Agent AI Marketing Studio")
    app_env: str = Field(default="development")
    app_version: str = Field(default="0.1.0")
    log_level: str = Field(default="INFO")

    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000, ge=1, le=65535)

    database_url: str = Field(default=f"sqlite:///{(BACKEND_DIR / 'marketing_studio.db').as_posix()}")

    @field_validator("database_url", mode="before")
    @classmethod
    def anchor_relative_sqlite_path(cls, value: str) -> str:
        if not isinstance(value, str):
            return value
        return normalize_database_url(value)

    gemini_api_key: Optional[SecretStr] = Field(default=None)
    gemini_model: str = Field(default="gemini-2.5-flash")
    gemini_image_model: str = Field(default="gemini-2.5-flash-image")

    data_dir: Path = Field(default=DATA_DIR)
    brand_assets_dir: Path = Field(default=DATA_DIR / "brand_assets")
    generated_media_dir: Path = Field(default=DATA_DIR / "generated_media")

    tavily_api_key: Optional[SecretStr] = Field(default=None)
    tavily_search_depth: str = Field(default="advanced")
    tavily_max_results: int = Field(default=5, ge=1, le=20)

    request_timeout_seconds: int = Field(default=30, ge=1, le=300)
    gemini_timeout_seconds: int = Field(default=45, ge=1, le=300)
    tavily_timeout_seconds: int = Field(default=20, ge=1, le=120)

    @property
    def is_gemini_configured(self) -> bool:
        return _is_real_secret(self.gemini_api_key)

    @property
    def is_tavily_configured(self) -> bool:
        return _is_real_secret(self.tavily_api_key)

    def get_gemini_api_key(self) -> Optional[str]:
        if not self.is_gemini_configured or self.gemini_api_key is None:
            return None
        return self.gemini_api_key.get_secret_value().strip()

    def get_tavily_api_key(self) -> Optional[str]:
        if not self.is_tavily_configured or self.tavily_api_key is None:
            return None
        return self.tavily_api_key.get_secret_value().strip()

    def ensure_media_directories(
        self,
        business_ids: tuple[str, ...] = ("real_estate", "numerology"),
    ) -> None:
        """Safely ensure media root and per-business subdirectories exist on disk."""
        self.brand_assets_dir.mkdir(parents=True, exist_ok=True)
        self.generated_media_dir.mkdir(parents=True, exist_ok=True)
        for bid in business_ids:
            (self.brand_assets_dir / bid).mkdir(parents=True, exist_ok=True)
            (self.generated_media_dir / bid).mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
