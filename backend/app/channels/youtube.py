"""YouTube channel profile definitions loaded from data/channel_profiles."""

from typing import Dict, List

from app.channels.loader import load_channel_profiles
from app.schemas.channel import ChannelProfileSchema

YOUTUBE_SUPPORTED_FORMATS: List[str] = [
    "Long-form videos",
    "YouTube Shorts",
    "Community posts",
]

YOUTUBE_CHANNELS: Dict[str, ChannelProfileSchema] = load_channel_profiles(
    channel_ids=("real_estate_youtube", "numerology_youtube"),
    expected_platform="youtube",
)
