"""Shared loader for channel profile JSON files."""

import json
from pathlib import Path
from typing import Dict, Iterable, Literal

from app.config import BACKEND_DIR, DATA_DIR, PROJECT_ROOT
from app.schemas.channel import ChannelProfileSchema


def _resolve_channel_profiles_dir() -> Path:
    for candidate in (
        BACKEND_DIR / "data" / "channel_profiles",
        DATA_DIR / "channel_profiles",
        PROJECT_ROOT / "data" / "channel_profiles",
    ):
        if candidate.is_dir():
            return candidate
    return BACKEND_DIR / "data" / "channel_profiles"


CHANNEL_PROFILES_DIR = _resolve_channel_profiles_dir()


def load_channel_profiles(
    channel_ids: Iterable[str],
    expected_platform: Literal["instagram", "youtube"],
) -> Dict[str, ChannelProfileSchema]:
    """Load and validate channel profiles for the expected platform."""
    profiles: Dict[str, ChannelProfileSchema] = {}
    for channel_id in channel_ids:
        path = CHANNEL_PROFILES_DIR / f"{channel_id}.json"
        with path.open("r", encoding="utf-8") as handle:
            payload = json.load(handle)
        profile = ChannelProfileSchema.model_validate(payload)
        if profile.platform != expected_platform:
            raise ValueError(
                f"Expected {expected_platform} platform for {channel_id}, got {profile.platform}"
            )
        profiles[channel_id] = profile
    return profiles
