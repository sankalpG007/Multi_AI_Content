"""Tests for business and channel profile loading."""

from app.businesses import get_business_profile, list_business_profiles
from app.channels import get_channel_profile, list_channel_profiles


def test_business_profiles_load() -> None:
    businesses = list_business_profiles()
    assert len(businesses) == 2

    ids = {biz.business_id for biz in businesses}
    assert ids == {"real_estate", "numerology"}

    real_estate = get_business_profile("real_estate")
    assert real_estate.company_name == "Real Game Changer by Dr. Amol Mourya"
    assert real_estate.target_market == "Pan India"
    assert real_estate.supported_languages == ["English", "Hindi", "Hinglish"]
    assert len(real_estate.accuracy_guardrails) >= 3

    numerology = get_business_profile("numerology")
    assert numerology.company_name == "Megha Maurya - Numerology & Astro"
    assert numerology.target_market == "Pan India"
    assert numerology.supported_languages == ["English", "Hindi", "Hinglish"]
    assert any("scientifically established facts" in rule for rule in numerology.accuracy_guardrails)


def test_four_channel_profiles_load_with_pending_placeholders() -> None:
    channels = list_channel_profiles()
    assert len(channels) == 4

    expected_ids = {
        "real_estate_instagram",
        "real_estate_youtube",
        "numerology_instagram",
        "numerology_youtube",
    }
    assert {ch.channel_id for ch in channels} == expected_ids

    for channel in channels:
        assert channel.is_active is True
        assert channel.target_market == "Pan India"
        assert channel.supported_languages == ["English", "Hindi", "Hinglish"]
        assert channel.target_audience == "Pending company confirmation"
        assert channel.brand_tone == "Pending brand-guideline review"
        assert channel.posting_frequency == "Pending confirmation"
        assert channel.visual_guidelines == "Pending asset review"
        assert channel.hashtag_and_keyword_guidelines == "Pending research"

    re_ig = get_channel_profile("real_estate_instagram")
    assert re_ig.business_id == "real_estate"
    assert re_ig.platform == "instagram"
    assert "Reels" in re_ig.content_formats

    num_yt = get_channel_profile("numerology_youtube")
    assert num_yt.business_id == "numerology"
    assert num_yt.platform == "youtube"
    assert "Long-form videos" in num_yt.content_formats
