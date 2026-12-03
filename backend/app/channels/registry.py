"""Unified lookup registry for all four channel profiles."""

from typing import Dict, List, Optional

from app.channels.instagram import INSTAGRAM_CHANNELS
from app.channels.youtube import YOUTUBE_CHANNELS
from app.schemas.channel import ChannelProfileSchema

CHANNEL_REGISTRY: Dict[str, ChannelProfileSchema] = {
    "real_estate_instagram": INSTAGRAM_CHANNELS["real_estate_instagram"],
    "real_estate_youtube": YOUTUBE_CHANNELS["real_estate_youtube"],
    "numerology_instagram": INSTAGRAM_CHANNELS["numerology_instagram"],
    "numerology_youtube": YOUTUBE_CHANNELS["numerology_youtube"],
}


def list_channel_profiles(business_id: Optional[str] = None) -> List[ChannelProfileSchema]:
    """Return configured channels, optionally filtered by business_id."""
    channels = list(CHANNEL_REGISTRY.values())
    if business_id is not None:
        normalized = business_id.strip()
        channels = [c for c in channels if c.business_id == normalized]
    return channels


def get_channel_profile(channel_id: str) -> ChannelProfileSchema:
    """Return the channel profile for channel_id or raise KeyError."""
    normalized = channel_id.strip()
    if normalized not in CHANNEL_REGISTRY:
        raise KeyError(f"Unknown channel_id: '{channel_id}'")
    return CHANNEL_REGISTRY[normalized]
