"""Smart business-topic relevance validation combining deterministic rules and Gemini classification."""

import json
import re
from typing import Dict, List, Literal, Optional, Sequence, Tuple

from pydantic import BaseModel, Field

from app.schemas.business import BusinessProfileSchema
from app.schemas.topic import TopicValidationResponse
from app.services.exceptions import ExternalServiceError
from app.services.gemini_service import GeminiService


class _GeminiTopicClassification(BaseModel):
    """Structured semantic relevance judgment from Gemini."""

    classification: Literal["relevant", "ambiguous", "unrelated"]
    is_cross_business_mismatch: bool = False
    detected_other_business_id: Optional[Literal["real_estate", "numerology"]] = None
    reason: str = Field(..., min_length=10)
    suggested_alternatives: List[str] = Field(default_factory=list)


_REAL_ESTATE_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:real\s*estate|property|properties|rera|maha\s*rera|flat|flats|apartment|apartments|"
        r"villa|villas|plot|plots|home\s*buy(?:er|ers|ing)|house\s*buy(?:er|ers|ing)|"
        r"ghar\s*khareed|ghar\s*kharid|makan|zameen|carpet\s*area|"
        r"residential|commercial\s*(?:space|property|project)|stamp\s*duty|"
        r"super\s*built[\s-]?up|occupancy\s*certificate|completion\s*certificate|title\s*deed|"
        r"encumbrance|home\s*loan|housing\s*loan|mortgage|emi|builder|developer|broker|township|"
        r"possession|booking\s*(?:a\s*)?(?:flat|home|property)|project\s*(?:tour|launch|review)|"
        r"infrastructure|metro\s*corridor|floor\s*plan|amenities|due\s*diligence|sale\s*agreement|"
        r"conveyance\s*deed|bhk|2\s*bhk|3\s*bhk|sqft|sq\.?\s*ft)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:रियल\s*एस्टेट|प्रॉपर्टी|संपत्ति|रेरा|फ्लैट|मकान|घर\s*खरीद|स्टाम्प\s*ड्यूटी|"
        r"रजिस्ट्री|टाइटल\s*डीड|कार्पेट\s*एरिया|होम\s*लोन|कब्जा|ओसी|बिल्डर)",
        re.IGNORECASE,
    ),
)

_NUMEROLOGY_PATTERNS: Tuple[re.Pattern[str], ...] = (
    re.compile(
        r"\b(?:numerology|numerologist|birth\s*number|life\s*path|destiny\s*number|psychic\s*number|"
        r"mulank|moolank|bhagyank|ankshastra|ank\s*jyotish|bhagyoday|chaldean|pythagorean|lo\s*shu|name\s*(?:spelling|correction|number)|"
        r"angel\s*numbers?|master\s*numbers?|personal\s*year|astrolog(?:y|er|ical)|kundli|kundali|"
        r"horoscope|zodiac|nakshatra|planetary\s*(?:period|dasha|transit)|tarot|palmistry|"
        r"spiritual\s*(?:guidance|numbers)|lucky\s*number|expression\s*number|soul\s*urge|"
        r"number\s*[1-9]\s*(?:power|traits|meaning|vibration|destiny|lucky))\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"(?:अंकशास्त्र|अंक\s*ज्योतिष|मूलांक|भाग्यांक|जन्म\s*तिथि\s*(?:के\s*)?अंक|"
        r"ज्योतिष|कुंडली|राशिफल|नक्षत्र|ग्रह\s*गोचर|भाग्योदय\s*अंक)",
        re.IGNORECASE,
    ),
)

_CLEAR_OFF_DOMAIN_PATTERN = re.compile(
    r"\b(?:recipe|biryani|pasta|cake\s*bak(?:e|ing)|cricket\s*(?:match|score|ipl)|football\s*match|"
    r"smartphone\s*(?:review|unboxing)|iphone\s*\d+|android\s*phone|laptop\s*review|video\s*game|"
    r"netflix\s*movie|film\s*review|makeup\s*tutorial|skincare\s*routine|python\s*programming|"
    r"javascript\s*tutorial|car\s*mileage|pet\s*grooming|dog\s*training)\b",
    re.IGNORECASE,
)

_AMBIGUOUS_BRIDGE_PATTERN = re.compile(
    r"\b(?:vastu|vaastu|feng\s*shui|wealth|success\s*mindset|investment|money\s*habits|"
    r"goals?\s*\d{4}|festival\s*tips|diwali|mindset|productivity|waastu)\b|"
    r"(?:वास्तु|सफलता|निवेश|धन|लक्ष्य)",
    re.IGNORECASE,
)

_SUGGESTED_ALTERNATIVES: Dict[Tuple[str, str], List[str]] = {
    ("real_estate", "English"): [
        "5 RERA and title-deed checks before booking a residential flat in India",
        "Carpet area vs. built-up area: what every first-time homebuyer should verify",
        "How upcoming metro and highway infrastructure shapes long-term residential demand",
    ],
    ("real_estate", "Hindi"): [
        "भारत में घर या फ्लैट बुक करने से पहले 5 जरूरी रेरा (RERA) और टाइटल जांच",
        "कार्पेट एरिया और सुपर बिल्ट-अप एरिया में अंतर: पहली बार घर खरीदने वालों के लिए गाइड",
        "नए बुनियादी ढांचे और कनेक्टिविटी का आवासीय क्षेत्र की मांग पर असर",
    ],
    ("real_estate", "Hinglish"): [
        "Flat book karne se pehle 5 zaroori RERA aur title-deed checks in India",
        "Carpet area vs built-up area kya hota hai: first-time homebuyers ke liye simple guide",
        "Naye metro aur highway projects ka real estate demand par kya asar padta hai",
    ],
    ("numerology", "English"): [
        "Traditional meaning of Birth Number (Mulank) and Life Path Number in numerology",
        "How Chaldean and Pythagorean numerology differ as traditional symbolic systems",
        "What to expect in a beginner numerology workshop (tradition vs. personal reflection)",
    ],
    ("numerology", "Hindi"): [
        "पारंपरिक अंकशास्त्र में मूलांक और भाग्यांक का प्रतीकात्मक अर्थ",
        "जन्म तिथि के आधार पर संख्याओं की पारंपरिक व्याख्या: शुरुआती मार्गदर्शन",
        "अंकशास्त्र कार्यशाला और परामर्श से पहले जानने योग्य पारंपरिक बातें",
    ],
    ("numerology", "Hinglish"): [
        "Traditional ankshastra mein Mulank aur Life Path number ka symbolic matlab",
        "Chaldean aur Pythagorean numerology mein kya difference hai (traditional guide)",
        "Beginner numerology workshop join karne se pehle kya jaanna zaroori hai",
    ],
}


def _count_matches(text: str, patterns: Sequence[re.Pattern[str]]) -> int:
    total = 0
    for pattern in patterns:
        total += len(pattern.findall(text))
    return total


class TopicValidator:
    """Validates whether a topic matches the selected business without mutating user input."""

    def __init__(self, gemini_service: Optional[GeminiService] = None) -> None:
        self._gemini = gemini_service

    @staticmethod
    def alternatives_for(business_id: str, language: str) -> List[str]:
        low = language.strip().lower()
        if low in ("hindi", "hi"):
            normalized_lang = "Hindi"
        elif low in ("hinglish", "hi-latn", "roman hindi"):
            normalized_lang = "Hinglish"
        else:
            normalized_lang = "English"
        return list(_SUGGESTED_ALTERNATIVES.get((business_id, normalized_lang), []))

    def validate(
        self,
        *,
        business: BusinessProfileSchema,
        topic: str,
        language: str = "English",
        objective: Optional[str] = None,
        use_llm: bool = False,
    ) -> TopicValidationResponse:
        """Evaluate business-topic relevance; never mutates the returned `topic` string."""
        re_hits = _count_matches(topic, _REAL_ESTATE_PATTERNS)
        num_hits = _count_matches(topic, _NUMEROLOGY_PATTERNS)
        off_domain_hits = len(_CLEAR_OFF_DOMAIN_PATTERN.findall(topic))
        bridge_hits = len(_AMBIGUOUS_BRIDGE_PATTERN.findall(topic))

        baseline = self._deterministic_baseline(
            business=business,
            topic=topic,
            language=language,
            re_hits=re_hits,
            num_hits=num_hits,
            off_domain_hits=off_domain_hits,
            bridge_hits=bridge_hits,
        )

        # Clear deterministic cross-business misuse or off-domain topics are rejected immediately
        # without risking an LLM false-positive override. For relevant/ambiguous when use_llm=True,
        # Gemini enriches classification & catches subtle semantic mismatches.
        should_call_llm = (
            use_llm
            and self._gemini is not None
            and not baseline.is_cross_business_mismatch
            and off_domain_hits == 0
        )

        if should_call_llm:
            llm_result = self._classify_with_gemini(
                business=business,
                topic=topic,
                language=language,
                objective=objective,
            )
            if llm_result is not None:
                return self._build_response(
                    business=business,
                    topic=topic,
                    language=language,
                    classification=llm_result.classification,
                    is_cross_business_mismatch=llm_result.is_cross_business_mismatch,
                    detected_other_business_id=llm_result.detected_other_business_id,
                    reason=llm_result.reason.strip(),
                    alternatives=(
                        [a.strip() for a in llm_result.suggested_alternatives if a.strip()][:4]
                        or self.alternatives_for(business.business_id, language)
                    ),
                    used_llm=True,
                )

        return baseline

    def _deterministic_baseline(
        self,
        *,
        business: BusinessProfileSchema,
        topic: str,
        language: str,
        re_hits: int,
        num_hits: int,
        off_domain_hits: int,
        bridge_hits: int,
    ) -> TopicValidationResponse:
        bid = business.business_id
        alts = self.alternatives_for(bid, language)

        # Cross-business checks
        if bid == "real_estate" and num_hits > 0 and re_hits == 0:
            return self._build_response(
                business=business,
                topic=topic,
                language=language,
                classification="unrelated",
                is_cross_business_mismatch=True,
                detected_other_business_id="numerology",
                reason=(
                    f"This topic focuses on numerology/astrology concepts rather than "
                    f"Real Estate ({business.company_name}). Switch to the 'numerology' workspace "
                    "or choose a Pan-India property topic."
                ),
                alternatives=alts,
                used_llm=False,
            )

        if bid == "numerology" and re_hits > 0 and num_hits == 0:
            return self._build_response(
                business=business,
                topic=topic,
                language=language,
                classification="unrelated",
                is_cross_business_mismatch=True,
                detected_other_business_id="real_estate",
                reason=(
                    f"This topic focuses on Real Estate property buying/documentation rather than "
                    f"Numerology & Astro ({business.company_name}). Switch to the 'real_estate' workspace "
                    "or choose a numerology/astrology topic."
                ),
                alternatives=alts,
                used_llm=False,
            )

        # Explicit off-domain topic (recipes, cricket, tech gadget reviews, etc.)
        if off_domain_hits > 0 and (
            (bid == "real_estate" and re_hits == 0) or (bid == "numerology" and num_hits == 0)
        ):
            return self._build_response(
                business=business,
                topic=topic,
                language=language,
                classification="unrelated",
                is_cross_business_mismatch=False,
                detected_other_business_id=None,
                reason=(
                    f"This topic appears unrelated to {business.company_name}'s allowed categories "
                    f"({', '.join(business.content_categories[:4])})."
                ),
                alternatives=alts,
                used_llm=False,
            )

        # Mixed signals (both real estate & numerology) or bridge topics (e.g. Vastu/mindset)
        if re_hits > 0 and num_hits > 0:
            return self._build_response(
                business=business,
                topic=topic,
                language=language,
                classification="ambiguous",
                is_cross_business_mismatch=False,
                detected_other_business_id=None,
                reason=(
                    f"This topic mixes both real estate and numerology/astrology themes. Confirm that "
                    f"the framing stays squarely within {business.company_name}'s domain and guardrails."
                ),
                alternatives=alts,
                used_llm=False,
            )

        if bid == "real_estate" and re_hits > 0:
            return self._build_response(
                business=business,
                topic=topic,
                language=language,
                classification="relevant",
                reason=f"Topic aligns clearly with {business.company_name} ({', '.join(business.content_categories[:3])}).",
                alternatives=alts,
                used_llm=False,
            )

        if bid == "numerology" and num_hits > 0:
            return self._build_response(
                business=business,
                topic=topic,
                language=language,
                classification="relevant",
                reason=f"Topic aligns clearly with {business.company_name} ({', '.join(business.content_categories[:3])}).",
                alternatives=alts,
                used_llm=False,
            )

        # Neither explicitly matching nor clearly unrelated/off-domain -> ambiguous
        extra_note = (
            " Broad themes like Vastu, mindset, or wealth can fit only if explicitly framed for this business's audience."
            if bridge_hits > 0
            else ""
        )
        return self._build_response(
            business=business,
            topic=topic,
            language=language,
            classification="ambiguous",
            reason=(
                f"Topic alignment with {business.company_name} is ambiguous or broad.{extra_note} "
                "Consider tightening the topic toward your selected business categories before generating."
            ),
            alternatives=alts,
            used_llm=False,
        )

    @staticmethod
    def _build_response(
        *,
        business: BusinessProfileSchema,
        topic: str,
        language: str,
        classification: Literal["relevant", "ambiguous", "unrelated"],
        reason: str,
        alternatives: List[str],
        is_cross_business_mismatch: bool = False,
        detected_other_business_id: Optional[str] = None,
        used_llm: bool = False,
    ) -> TopicValidationResponse:
        if classification == "relevant":
            can_proceed = True
            requires_warning = False
            requires_override = False
        elif classification == "ambiguous":
            can_proceed = True
            requires_warning = True
            requires_override = False
        else:
            can_proceed = False
            requires_warning = False
            requires_override = True

        return TopicValidationResponse(
            business_id=business.business_id,
            company_name=business.company_name,
            topic=topic,
            language=language,
            classification=classification,
            is_cross_business_mismatch=is_cross_business_mismatch,
            detected_other_business_id=detected_other_business_id,
            can_proceed=can_proceed,
            requires_warning_confirmation=requires_warning,
            requires_override=requires_override,
            used_llm_classification=used_llm,
            reason=reason,
            suggested_alternatives=alternatives if classification != "relevant" else [],
        )

    def _classify_with_gemini(
        self,
        *,
        business: BusinessProfileSchema,
        topic: str,
        language: str,
        objective: Optional[str],
    ) -> Optional[_GeminiTopicClassification]:
        if self._gemini is None:
            return None

        system_instruction = (
            "You are a strict business-domain classifier for Multi-Agent AI Marketing Studio.\n"
            "Businesses are strictly isolated:\n"
            "1) 'real_estate' (Real Game Changer by Dr. Amol Mourya): Property buying/selling, homebuyer education, "
            "property investment education, real estate projects/tours, locations/infrastructure, documentation/due diligence, "
            "real estate FAQs, property lead generation.\n"
            "2) 'numerology' (Megha Maurya - Numerology & Astro): Numerology education, birth/life path numbers, "
            "traditional number interpretations, numerology consultations, workshops/courses, traditional astrology education.\n"
            "Classify the proposed topic for the SELECTED business ONLY as:\n"
            "- 'relevant': clearly belongs to selected business\n"
            "- 'ambiguous': broad/borderline topic that could fit if tailored carefully\n"
            "- 'unrelated': belongs to the other business (cross-business mismatch) or an unrelated outside industry\n"
            "Never suggest changing the topic silently; provide a clear explanation and 3 tailored alternatives."
        )
        payload = {
            "selected_business_id": business.business_id,
            "selected_company_name": business.company_name,
            "allowed_categories": business.content_categories,
            "topic": topic,
            "objective": objective or "Not specified",
            "preferred_alternative_language": language,
        }
        prompt = (
            "Evaluate whether the topic fits the selected business and return structured JSON:\n\n"
            f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
        )
        try:
            return self._gemini.generate_structured(
                prompt,
                response_model=_GeminiTopicClassification,
                system_instruction=system_instruction,
                temperature=0.0,
            )
        except (ExternalServiceError, Exception):
            return None
