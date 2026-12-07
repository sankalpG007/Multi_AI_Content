"""Business A profile: Real Game Changer by Dr. Amol Mourya."""

from app.schemas.business import BusinessProfileSchema

REAL_ESTATE_BUSINESS = BusinessProfileSchema(
    business_id="real_estate",
    company_name="Real Game Changer by Dr. Amol Mourya",
    business_types=[
        "Real estate builder / property developer",
        "Real estate agency / broker",
    ],
    social_accounts={
        "instagram": "https://www.instagram.com/realestatewithdr.amol/",
        "youtube": "https://www.youtube.com/@dramolmourya",
    },
    target_market="Pan India",
    supported_languages=["English", "Hindi", "Hinglish"],
    business_goals=[
        "Brand growth",
        "Property and real estate lead generation",
        "Brand awareness",
        "Consistent social media publishing",
    ],
    content_categories=[
        "Property education",
        "Home-buying awareness",
        "Real estate market information",
        "Project promotion",
        "Property tours",
        "Location and area guides",
        "Buyer FAQs",
        "Real estate investment education",
        "Lead-generation campaigns",
    ],
    accuracy_guardrails=[
        "Never invent property prices, project approvals, availability, amenities, returns, legal status, location claims or company achievements.",
        "Use verified company documents and approved company information for company-specific claims.",
        "Mark missing information as requiring company confirmation.",
        "Separate general market research from company-specific project claims.",
    ],
    verified_knowledge_status="Pending verified company documents in data/business_knowledge/real_estate/",
)
