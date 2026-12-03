"""Lookup registry for configured businesses."""

from typing import Dict, List

from app.businesses.numerology import NUMEROLOGY_BUSINESS
from app.businesses.real_estate import REAL_ESTATE_BUSINESS
from app.schemas.business import BusinessProfileSchema

BUSINESS_REGISTRY: Dict[str, BusinessProfileSchema] = {
    REAL_ESTATE_BUSINESS.business_id: REAL_ESTATE_BUSINESS,
    NUMEROLOGY_BUSINESS.business_id: NUMEROLOGY_BUSINESS,
}


def list_business_profiles() -> List[BusinessProfileSchema]:
    """Return all configured business profiles in deterministic order."""
    return list(BUSINESS_REGISTRY.values())


def get_business_profile(business_id: str) -> BusinessProfileSchema:
    """Return the business profile for business_id or raise KeyError."""
    normalized = business_id.strip()
    if normalized not in BUSINESS_REGISTRY:
        raise KeyError(f"Unknown business_id: '{business_id}'")
    return BUSINESS_REGISTRY[normalized]
