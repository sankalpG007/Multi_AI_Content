"""Language adaptation instructions and nested script, consistency, and readability validation."""

from dataclasses import dataclass, field
import re
from typing import Any, Dict, Iterable, List, Optional, Set

from app.schemas.business import BusinessProfileSchema

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_DEVANAGARI_WORD_RE = re.compile(r"[\u0900-\u097F]+")
_LATIN_WORD_RE = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")
_PLACEHOLDER_RE = re.compile(r"\[COMPANY CONFIRMATION REQUIRED:[^\]]*\]", re.IGNORECASE)
_URL_RE = re.compile(r"https?://\S+", re.IGNORECASE)
_HASHTAG_RE = re.compile(r"#\S+")

# Technical, platform, and domain acronyms legitimately preserved in Hindi output.
_ALLOWED_ENGLISH_TERMS_IN_HINDI: Set[str] = {
    "rera",
    "maharera",
    "up-rera",
    "oc",
    "cc",
    "bhk",
    "emi",
    "roi",
    "sqft",
    "sq",
    "ft",
    "carpet",
    "rera-id",
    "id",
    "pan",
    "gst",
    "tds",
    "itr",
    "noc",
    "fdi",
    "kyc",
    "dm",
    "cta",
    "seo",
    "bio",
    "link",
    "comment",
    "subscribe",
    "like",
    "share",
    "save",
    "poll",
    "reel",
    "reels",
    "short",
    "shorts",
    "carousel",
    "story",
    "stories",
    "youtube",
    "instagram",
    "whatsapp",
    "pdf",
    "faq",
    "faqs",
    "ai",
    "vr",
    "vastu",
    "vaastu",
    "chaldean",
    "pythagorean",
    "lo",
    "shu",
    "astro",
    "numerology",
    "mulank",
    "bhagyank",
    "b-roll",
    "vo",
    "india",
    "no",
    "ok",
}

# Non-narrative keys excluded from language checks (IDs, numbers, tags, URLs).
_SKIP_KEYS: Set[str] = {
    "format_type",
    "scene_number",
    "slide_number",
    "frame_number",
    "chapter_number",
    "duration_seconds",
    "timestamp_hint",
    "url",
    "hashtags",
    "keywords",
    "hashtags_or_keywords",
    "visual_prompts",
}


@dataclass(frozen=True)
class LanguageValidationResult:
    """Result of validating script presence, language consistency, and readability across nested fields."""

    language: str
    is_valid: bool
    checked_paths: List[str] = field(default_factory=list)
    missing_devanagari_paths: List[str] = field(default_factory=list)
    mixed_language_paths: List[str] = field(default_factory=list)
    translated_brand_name_paths: List[str] = field(default_factory=list)
    readability_issues: List[str] = field(default_factory=list)


class LanguageAdapter:
    """Provides English/Hindi generation guidelines and validates nested text fields."""

    @staticmethod
    def contains_devanagari(text: str) -> bool:
        """Return True if text contains at least one Devanagari character."""
        return bool(_DEVANAGARI_RE.search(text))

    def build_instructions(
        self,
        *,
        language: str,
        business: BusinessProfileSchema,
    ) -> str:
        """Build domain-aware language instructions preserving brand names and accuracy."""
        if language == "Hindi":
            domain_glossary = (
                "Keep Pan-India real estate terms natural and conversational (e.g., रेरा (RERA), रजिस्ट्री, "
                "ऑक्यूपेंसी सर्टिफिकेट (OC), टाइटल डीड, होम लोन, कार्पेट एरिया) using conversational "
                "Devanagari Hindi rather than stiff literal translation."
                if business.business_id == "real_estate"
                else "Use warm, respectful, conversational Devanagari Hindi for numerology concepts "
                "(e.g., अंकशास्त्र, मूलांक, भाग्यांक, पारंपरिक मान्यताएं, आध्यात्मिक दृष्टिकोण) while "
                "maintaining clear distinction from scientific claims."
            )
            return (
                "Language: Hindi (natural, conversational Devanagari script).\n"
                "- Write EVERY narrative field (hook, scenes/slides/frames/chapters copy, voiceover, "
                "on-screen text, titles, captions, descriptions, poll options, and CTAs) in natural, "
                "conversational Devanagari Hindi spoken by Indian audiences — never stiff word-for-word translation.\n"
                "- Avoid accidental mixed-language English sentences or stray untranslated clauses inside Hindi copy.\n"
                f"- Preserve official brand name EXACTLY untranslated: '{business.company_name}'.\n"
                "- Preserve well-known acronyms (RERA, OC, EMI, ROI, BHK, DM, CTA, SEO) and `[COMPANY CONFIRMATION REQUIRED: ...]` markers.\n"
                f"- {domain_glossary}\n"
                "- Never alter factual meaning or weaken compliance disclaimers during Hindi adaptation."
            )

        if language == "Hinglish":
            domain_glossary = (
                "Keep Pan-India real estate terms natural in conversational Roman Hinglish "
                "(e.g., 'Ghar book karne se pehle state RERA portal, OC aur title deed zaroor check karein'), "
                "keeping technical terms like RERA, ROI, EMI, OC, CC, BHK crisp."
                if business.business_id == "real_estate"
                else "Keep numerology concepts warm, respectful, and conversational in Roman Hinglish "
                "(e.g., 'Traditional ankshastra aur Mulank / Life Path ke symbolic perspective ko samjhein'), "
                "while maintaining clear distinction from scientific claims and avoiding outcome guarantees."
            )
            return (
                "Language: Hinglish (natural, conversational spoken Hindi written strictly in the Roman/English alphabet).\n"
                "- Write EVERY narrative field (hook, scenes/slides/frames/chapters copy, voiceover, on-screen text, "
                "titles, captions, descriptions, poll options, and CTAs) in natural Indian Hinglish — Hindi sentences "
                "and expressions written strictly in English/Latin letters (e.g., \"Aaj hum baat karenge RERA verification "
                "ke 3 sabse zaroori steps ke baare mein\").\n"
                "- NEVER use Devanagari script (हिंदी अक्षर) in Hinglish output.\n"
                "- Keep technical and brand terms (RERA, ROI, EMI, Life Path, Numerology, Dr. Amol Mourya, Megha Maurya) crisp and accurate.\n"
                f"- Preserve official brand name EXACTLY untranslated: '{business.company_name}'.\n"
                "- Preserve `[COMPANY CONFIRMATION REQUIRED: ...]` markers intact.\n"
                f"- {domain_glossary}\n"
                "- Never alter factual meaning or weaken compliance disclaimers."
            )

        return (
            "Language: English (Pan-India audience).\n"
            "- Write crisp, vivid, natural English suited to Indian social media audiences — avoid generic clichés or robotic filler.\n"
            "- Do not leak non-English scripts into English narrative copy.\n"
            f"- Preserve official brand name EXACTLY: '{business.company_name}'.\n"
            "- Never alter factual meaning or weaken compliance disclaimers."
        )

    @staticmethod
    def _strip_allowed_tokens(text: str, company_name: Optional[str]) -> str:
        cleaned = _PLACEHOLDER_RE.sub(" ", text)
        cleaned = _URL_RE.sub(" ", cleaned)
        cleaned = _HASHTAG_RE.sub(" ", cleaned)
        if company_name:
            cleaned = cleaned.replace(company_name, " ")
        # Also remove structural prefixes injected by converter summaries cleanly
        cleaned = re.sub(
            r"\b(?:Scene|Slide|Frame|Voiceover|Visual|B-roll|On-screen text|Engagement Question|Poll Options|Introduction|Conclusion)\b",
            " ",
            cleaned,
        )
        return cleaned

    @staticmethod
    def _detect_translated_brand(text: str, company_name: Optional[str]) -> bool:
        if not company_name:
            return False
        if company_name in text:
            return False
        lowered_brand = company_name.lower()
        if "real game changer" in lowered_brand:
            return any(
                marker in text
                for marker in ("रियल गेम चेंजर", "असली गेम चेंजर", "डॉ. अमोल मौर्य द्वारा")
            )
        if "megha maurya" in lowered_brand:
            return any(
                marker in text
                for marker in ("मेघा मौर्य - अंकशास्त्र", "मेघा मौर्य न्यूमरोलॉजी", "मेघा मौर्य एस्ट्रो")
            )
        return False

    def validate_nested_content(
        self,
        *,
        language: str,
        content_fields: Dict[str, Any],
        company_name: Optional[str] = None,
        required_nested_keys: Iterable[str] = (
            "hook",
            "main_body",
            "caption_or_description",
            "cta",
            "voiceover",
            "on_screen_text",
            "cover_headline",
            "headline",
            "body_text",
            "caption",
            "text_overlay",
            "interactive_engagement_idea",
            "post_copy",
            "title_options",
            "recommended_title",
            "title",
            "key_points",
            "spoken_script",
            "description",
            "thumbnail_text",
            "hook_options",
            "short_hook",
            "spoken_line",
            "post_text",
            "engagement_question",
            "poll_options",
        ),
    ) -> LanguageValidationResult:
        """Recursively verify script presence, mixed-language consistency, brand preservation, and readability."""
        checked: List[str] = []
        missing_devanagari: List[str] = []
        mixed_language: List[str] = []
        translated_brands: List[str] = []
        readability_issues: List[str] = []
        seen_scene_texts: Dict[str, List[str]] = {}
        target_keys = set(required_nested_keys)

        def _walk(node: Any, path: str, current_key: str) -> None:
            if isinstance(node, dict):
                for k, v in node.items():
                    if k in _SKIP_KEYS:
                        continue
                    next_path = f"{path}.{k}" if path else k
                    _walk(v, next_path, k)
            elif isinstance(node, list):
                for idx, item in enumerate(node):
                    _walk(item, f"{path}[{idx}]", current_key)
            elif isinstance(node, str) and current_key in target_keys:
                stripped = node.strip()
                if not stripped:
                    return
                checked.append(path)

                if self._detect_translated_brand(stripped, company_name):
                    translated_brands.append(path)

                cleaned = self._strip_allowed_tokens(stripped, company_name)
                dev_words = _DEVANAGARI_WORD_RE.findall(cleaned)
                latin_words = [
                    w
                    for w in _LATIN_WORD_RE.findall(cleaned)
                    if w.lower() not in _ALLOWED_ENGLISH_TERMS_IN_HINDI and len(w) > 1
                ]

                if language == "Hindi":
                    if not self.contains_devanagari(stripped):
                        missing_devanagari.append(path)
                    elif len(latin_words) >= 4 and len(latin_words) > len(dev_words):
                        mixed_language.append(path)
                elif language == "Hinglish":
                    # Hinglish uses Roman/English alphabet strictly (Devanagari characters must not leak).
                    if dev_words or self.contains_devanagari(stripped):
                        mixed_language.append(path)
                elif language == "English":
                    if len(dev_words) >= 2 or (dev_words and len(dev_words) >= len(latin_words)):
                        mixed_language.append(path)

                # Track repeated identical copy across sibling slides/scenes inside format_payload
                if current_key in ("voiceover", "body_text", "spoken_line", "text_overlay", "spoken_script"):
                    normalized_copy = " ".join(stripped.lower().split())
                    seen_scene_texts.setdefault(current_key, []).append(normalized_copy)

        _walk(content_fields, "", "")

        for field_key, entries in seen_scene_texts.items():
            if len(entries) >= 2 and len(set(entries)) < len(entries):
                readability_issues.append(
                    f"Duplicate or repetitive narrative text detected across '{field_key}' items."
                )

        is_valid = len(missing_devanagari) == 0 and (
            language not in ("English", "Hinglish") or len(mixed_language) == 0
        )
        return LanguageValidationResult(
            language=language,
            is_valid=is_valid,
            checked_paths=checked,
            missing_devanagari_paths=missing_devanagari,
            mixed_language_paths=mixed_language,
            translated_brand_name_paths=translated_brands,
            readability_issues=readability_issues,
        )
