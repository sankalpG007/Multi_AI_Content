"""Instagram channel profile definitions loaded from data/channel_profiles."""

from typing import Dict, List

from app.channels.loader import load_channel_profiles
from app.schemas.channel import ChannelProfileSchema

INSTAGRAM_SUPPORTED_FORMATS: List[str] = [
    "Reels",
    "Carousel posts",
    "Static posts",
    "Stories",
]

INSTAGRAM_CHANNELS: Dict[str, ChannelProfileSchema] = load_channel_profiles(
    channel_ids=("real_estate_instagram", "numerology_instagram"),
    expected_platform="instagram",
)
