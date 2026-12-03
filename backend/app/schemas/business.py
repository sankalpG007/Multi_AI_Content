"""Pydantic schemas for business profiles."""

from typing import Dict, List

from pydantic import BaseModel, Field, HttpUrl


class BusinessProfileSchema(BaseModel):
    """Canonical representation of an independent brand/business."""

    business_id: str = Field(..., description="Unique business identifier")
    company_name: str = Field(..., description="Official company or brand name")
    business_types: List[str] = Field(..., min_length=1)
    social_accounts: Dict[str, HttpUrl] = Field(...)
    target_market: str = Field(...)
    supported_languages: List[str] = Field(..., min_length=1)
    business_goals: List[str] = Field(..., min_length=1)
    content_categories: List[str] = Field(..., min_length=1)
    accuracy_guardrails: List[str] = Field(..., min_length=1)
    verified_knowledge_status: str = Field(
        default="Pending verified company documents",
        description="Status of verified company knowledge assets",
    )


class BusinessListResponse(BaseModel):
    """API response containing all configured business profiles."""

    businesses: List[BusinessProfileSchema]
    total: int
