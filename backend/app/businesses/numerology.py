"""Business B profile: Megha Maurya - Numerology & Astro."""

from app.schemas.business import BusinessProfileSchema

NUMEROLOGY_BUSINESS = BusinessProfileSchema(
    business_id="numerology",
    company_name="Megha Maurya - Numerology & Astro",
    business_types=[
        "Numerology consultations",
        "Courses and workshops",
        "Numerology products and services",
    ],
    social_accounts={
        "instagram": "https://www.instagram.com/meghamaurya001/",
        "youtube": "https://www.youtube.com/@MeghaMauryaNumerologyVaastu",
    },
    target_market="Pan India",
    supported_languages=["English", "Hindi", "Hinglish"],
    business_goals=[
        "Brand growth",
        "Service and consultation enquiries",
        "Brand awareness",
        "Consistent publishing",
    ],
    content_categories=[
        "Numerology education",
        "Number meanings and interpretations",
        "Numerology concepts and traditions",
        "General astrology-related educational topics where supported by company expertise",
        "Consultation awareness",
        "Courses and workshops",
        "Product and service promotion",
        "Audience engagement and FAQs",
    ],
    accuracy_guardrails=[
        "Clearly distinguish numerology and astrology interpretations, beliefs and traditions from scientifically established facts.",
        "Do not promise guaranteed predictions, financial outcomes, health outcomes, relationship outcomes or life changes.",
        "Use company-approved service information.",
        "Do not invent consultation prices, course details, product details, credentials or customer testimonials.",
    ],
    verified_knowledge_status="Pending verified company documents in data/business_knowledge/numerology/",
)
