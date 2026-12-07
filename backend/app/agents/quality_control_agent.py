"""Independent QualityControlAgent combining deterministic guardrails and Gemini review."""

from datetime import datetime, timezone
import json
import re
from typing import Any, Dict, List, Literal, Optional, Set, Tuple

from pydantic import BaseModel, Field

from app.agents.language_adapter import LanguageAdapter
from app.schemas.brand_studio import BrandKnowledgeResponse
from app.schemas.business import BusinessProfileSchema
from app.schemas.channel import ChannelProfileSchema
from app.schemas.content import (
    ContentPackageResponse,
    QualityCheckItem,
    QualityControlReport,
    validate_format_payload,
)
from app.services.exceptions import ExternalServiceError
from app.services.gemini_service import GeminiService

_PLACEHOLDER_RE = re.compile(r"\[COMPANY CONFIRMATION REQUIRED:[^\]]*\]", re.IGNORECASE)
_CURRENCY_OR_PRICE_RE = re.compile(
    r"(?:₹\s*\d|\brs\.?\s*\d|\binr\s*\d|\b\d+(?:\.\d+)?\s*(?:lakh|lakhs|crore|crores)\b|\d+\s*(?:लाख|करोड़))",
    re.IGNORECASE,
)
_RE_GUARANTEED_ROI_RE = re.compile(
    r"(?:\b(?:guaranteed|assured|fixed|100%|pakka|nishchit)\s+(?:roi|return|returns|appreciation|profit)\b|निश्चित\s+रिटर्न|गारंटीड\s+रिटर्न)",
    re.IGNORECASE,
)
_RE_UNVERIFIED_RERA_RE = re.compile(
    r"(?:\brera\s+approved\b|\brera\s+registered\s+project\b|\brera\s+(?:id|no|number)\s*[:#]?\s*(?=[a-z0-9\-/]*\d)[a-z0-9\-/]{5,}|रेरा\s+अप्रूव्ड)",
    re.IGNORECASE,
)
_RE_ACHIEVEMENT_RE = re.compile(
    r"(?:\b(?:awarded|voted|#1|no\.?\s*1|best)\s+(?:builder|developer|agency|broker)\b|\b100%\s+happy\s+(?:clients|customers)\b)",
    re.IGNORECASE,
)

_NUM_NEGATED_SCIENCE_RE = re.compile(
    r"(?:not\s+scientifically\s+proven|not\s+a\s+scientific\s+fact|rather\s+than\s+scientifically|"
    r"never\s+claim\s+scientific\s+proof|न\s+कि\s+किसी\s+वैज्ञानिक\s+तथ्य|वैज्ञानिक\s+तथ्य\s+नहीं|वैज्ञानिक\s+रूप\s+से\s+सिद्ध\s+नहीं)",
    re.IGNORECASE,
)
_NUM_SCIENTIFIC_PROOF_RE = re.compile(
    r"(?:\bscientifically\s+proven\b|\bproven\s+by\s+science\b|\bscientific\s+fact\b|\bscientifically\s+established\b|"
    r"वैज्ञानिक\s+रूप\s+से\s+सिद्ध|वैज्ञानिक\s+प्रमाण\s+है)",
    re.IGNORECASE,
)
_NUM_GUARANTEE_RE = re.compile(
    r"(?:\bguarantee[sd]?\b|\b100%\s+(?:success|results?|accurate|certain|sure)\b|"
    r"\bdefinitely\s+(?:change|improve|attract|bring)\s+(?:wealth|health|money|love|marriage|life)\b|"
    r"\b(?:pakka|nishchit)\s+(?:labh|fayda|parinam|safalta|results?)\b|"
    r"गारंटी|पक्का\s+(?:लाभ|परिणाम|उपाय)|निश्चित\s+सफलता)",
    re.IGNORECASE,
)
_NUM_SERVICE_CLAIM_RE = re.compile(
    r"(?:₹\s*\d|\brs\.?\s*\d|\binr\s*\d|\bconsultation\s+(?:fee|price|cost)\s*(?:is|:)?\s*\d+|"
    r"\bawarded\s+best\s+(?:numerologist|astrologer)\b)",
    re.IGNORECASE,
)
_NUM_TRADITIONAL_FRAMING_RE = re.compile(
    r"(?:\b(?:traditional|tradition|symbolic|spiritual|belief|beliefs|perspective|paramparik|pratik|manyata|adhyatmik)\b|"
    r"पारंपरिक|प्रतीकात्मक|आध्यात्मिक|मान्यता|मान्यताएं|दृष्टिकोण)",
    re.IGNORECASE,
)


def _normalize_for_fact_lookup(text: str) -> str:
    lowered = re.sub(r"\s+", " ", text.strip().lower())
    lowered = re.sub(r"₹\s+", "₹", lowered)
    lowered = re.sub(r"\brs\.?\s+", "rs ", lowered)
    lowered = re.sub(r"\binr\s+", "inr ", lowered)
    return lowered


def _build_verified_corpus(verified_knowledge: Optional[List[BrandKnowledgeResponse]]) -> str:
    if not verified_knowledge:
        return ""
    parts = [
        f"{item.title} {item.content} {item.source_label or ''}"
        for item in verified_knowledge
        if item.is_active
    ]
    return _normalize_for_fact_lookup(" ".join(parts))


def _token_in_corpus(candidate: str, verified_corpus: str) -> bool:
    if not verified_corpus:
        return False
    norm = _normalize_for_fact_lookup(candidate)
    if not norm:
        return False
    pattern = re.escape(norm)
    if norm[0].isalnum():
        pattern = r"(?<!\w)" + pattern
    if norm[-1].isdigit():
        pattern += r"(?!\d)"
    elif norm[-1].isalnum():
        pattern += r"(?!\w)"
    return re.search(pattern, verified_corpus) is not None


def _has_unverified_match(
    text: str,
    regex: re.Pattern[str],
    verified_corpus: str,
    *,
    expand_currency: bool = False,
    extract_rera_id: bool = False,
) -> bool:
    for match in regex.finditer(text):
        snippet = match.group(0)
        if expand_currency:
            trailing = re.match(
                r"[\d,]*(?:\.\d+)?(?:\s*(?:lakhs?|crores?|लाख|करोड़)\b)?",
                text[match.end() :],
                re.IGNORECASE,
            )
            if trailing:
                snippet = text[match.start() : match.end() + trailing.end()]
        if _token_in_corpus(snippet, verified_corpus):
            continue
        if extract_rera_id:
            id_match = re.search(r"([a-z0-9\-/]{5,})$", snippet.strip(), re.IGNORECASE)
            if id_match and any(ch.isdigit() for ch in id_match.group(1)):
                if _token_in_corpus(id_match.group(1), verified_corpus):
                    continue
        return True
    return False


class _GeminiQCFinding(BaseModel):
    category: str = Field(..., min_length=2)
    severity: Literal["INFO", "LOW", "MEDIUM", "HIGH", "CRITICAL"]
    status: Literal["PASS", "WARNING", "FAIL"]
    affected_field: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=4)
    recommendation: str = Field(..., min_length=2)


class _GeminiQCReview(BaseModel):
    clarity_score: int = Field(..., ge=1, le=10)
    audience_relevance_score: int = Field(..., ge=1, le=10)
    hook_strength_score: int = Field(..., ge=1, le=10)
    structure_readability_score: int = Field(..., ge=1, le=10)
    brand_voice_score: int = Field(..., ge=1, le=10)
    cta_relevance_score: int = Field(..., ge=1, le=10)
    platform_suitability_score: int = Field(..., ge=1, le=10)
    claims_needing_verification: List[str] = Field(default_factory=list)
    findings: List[_GeminiQCFinding] = Field(..., min_length=1)
    actionable_feedback: List[str] = Field(default_factory=list)


class QualityControlAgent:
    """Evaluates persisted ContentPackages via deterministic rules plus Gemini qualitative review."""

    def __init__(
        self,
        gemini_service: GeminiService,
        language_adapter: Optional[LanguageAdapter] = None,
    ) -> None:
        self._gemini = gemini_service
        self._language_adapter = language_adapter or LanguageAdapter()

    def evaluate(
        self,
        *,
        package: ContentPackageResponse,
        business: Optional[BusinessProfileSchema],
        channel: Optional[ChannelProfileSchema],
        linked_research_urls: Optional[Set[str]] = None,
        verified_knowledge: Optional[List[BrandKnowledgeResponse]] = None,
    ) -> QualityControlReport:
        """Run deterministic validation first, then Gemini qualitative review if eligible."""
        checks: List[QualityCheckItem] = []
        provenance_status = self._run_deterministic_checks(
            package=package,
            business=business,
            channel=channel,
            linked_research_urls=linked_research_urls,
            verified_knowledge=verified_knowledge,
            checks=checks,
        )

        deterministic_failed = any(item.status == "FAIL" for item in checks)
        qualitative_status: Literal["COMPLETED", "SKIPPED_ON_DETERMINISTIC_FAIL", "UNAVAILABLE"]
        qualitative_scores: Dict[str, int] = {}
        overall_score: Optional[int] = None
        verification_requirements = list(package.claims_requiring_verification)

        if deterministic_failed:
            qualitative_status = "SKIPPED_ON_DETERMINISTIC_FAIL"
        elif business is None or channel is None:
            qualitative_status = "SKIPPED_ON_DETERMINISTIC_FAIL"
        else:
            review = self._run_gemini_review(
                package=package,
                business=business,
                channel=channel,
                provenance_status=provenance_status,
                verified_knowledge=verified_knowledge,
            )
            if review is None:
                qualitative_status = "UNAVAILABLE"
                checks.append(
                    QualityCheckItem(
                        check_name="qualitative_gemini_review",
                        status="WARNING",
                        detail="Gemini qualitative quality review was unavailable or returned malformed output; deterministic checks were preserved.",
                        category="qualitative_review",
                        severity="MEDIUM",
                        affected_field="package",
                        recommendation="Re-run quality control when Gemini is available or complete manual editorial review.",
                    )
                )
            else:
                qualitative_status = "COMPLETED"
                qualitative_scores = {
                    "clarity": review.clarity_score,
                    "audience_relevance": review.audience_relevance_score,
                    "hook_strength": review.hook_strength_score,
                    "structure_readability": review.structure_readability_score,
                    "brand_voice": review.brand_voice_score,
                    "cta_relevance": review.cta_relevance_score,
                    "platform_suitability": review.platform_suitability_score,
                }
                overall_score = round(
                    sum(qualitative_scores.values()) / len(qualitative_scores) * 10
                )
                verification_requirements.extend(review.claims_needing_verification)
                for idx, finding in enumerate(review.findings, start=1):
                    checks.append(
                        QualityCheckItem(
                            check_name=f"qualitative_{finding.category}_{idx}",
                            status=finding.status,
                            detail=finding.explanation.strip(),
                            category=finding.category.strip(),
                            severity=finding.severity,
                            affected_field=finding.affected_field.strip(),
                            recommendation=finding.recommendation.strip(),
                        )
                    )
                for note in review.actionable_feedback:
                    cleaned = note.strip()
                    if cleaned and not any(c.recommendation == cleaned for c in checks):
                        checks.append(
                            QualityCheckItem(
                                check_name="qualitative_recommendation",
                                status="PASS",
                                detail="Editorial improvement suggestion.",
                                category="editorial",
                                severity="INFO",
                                affected_field="package",
                                recommendation=cleaned,
                            )
                        )

        overall_status: Literal["PASS", "WARNING", "FAIL"]
        if deterministic_failed or any(item.status == "FAIL" for item in checks):
            overall_status = "FAIL"
        elif any(item.status == "WARNING" for item in checks) or qualitative_status != "COMPLETED":
            overall_status = "WARNING"
        else:
            overall_status = "PASS"

        blocking_issues = [
            f"[{c.affected_field}] {c.detail}"
            for c in checks
            if c.status == "FAIL"
        ]
        warnings = [
            f"[{c.affected_field}] {c.detail}"
            for c in checks
            if c.status == "WARNING"
        ]
        actionable_feedback = list(
            dict.fromkeys(
                c.recommendation
                for c in checks
                if c.recommendation and c.recommendation.strip()
            )
        )

        return QualityControlReport(
            overall_status=overall_status,
            checks=checks,
            blocking_issues=blocking_issues,
            warnings=warnings,
            actionable_feedback=actionable_feedback,
            reviewed_version=package.version,
            provenance_status=provenance_status,
            deterministic_passed=not deterministic_failed,
            qualitative_review_status=qualitative_status,
            qualitative_scores=qualitative_scores,
            overall_score=overall_score,
            verification_requirements=list(
                dict.fromkeys(v.strip() for v in verification_requirements if v and v.strip())
            ),
            checked_at=datetime.now(timezone.utc),
        )

    def _run_deterministic_checks(
        self,
        *,
        package: ContentPackageResponse,
        business: Optional[BusinessProfileSchema],
        channel: Optional[ChannelProfileSchema],
        linked_research_urls: Optional[Set[str]],
        checks: List[QualityCheckItem],
        verified_knowledge: Optional[List[BrandKnowledgeResponse]] = None,
    ) -> str:
        # 1. Business & channel ownership and active status
        if business is None or channel is None:
            checks.append(
                QualityCheckItem(
                    check_name="business_channel_ownership",
                    status="FAIL",
                    detail=f"Business '{package.business_id}' or channel '{package.channel_id}' does not exist.",
                    category="routing_ownership",
                    severity="CRITICAL",
                    affected_field="business_id,channel_id",
                    recommendation="Ensure the package belongs to a valid configured business and channel.",
                )
            )
            return "unknown"

        if (
            channel.business_id != business.business_id
            or package.business_id != business.business_id
            or not channel.is_active
            or package.platform != channel.platform
        ):
            checks.append(
                QualityCheckItem(
                    check_name="business_channel_ownership",
                    status="FAIL",
                    detail=(
                        f"Ownership/active check failed for business='{package.business_id}', "
                        f"channel='{package.channel_id}', platform='{package.platform}', is_active={channel.is_active}."
                    ),
                    category="routing_ownership",
                    severity="CRITICAL",
                    affected_field="channel_id",
                    recommendation="Regenerate content using an active channel owned by the target business.",
                )
            )
        else:
            checks.append(
                QualityCheckItem(
                    check_name="business_channel_ownership",
                    status="PASS",
                    detail="Business ownership, active channel status, and platform alignment verified.",
                    category="routing_ownership",
                    severity="INFO",
                    affected_field="channel_id",
                )
            )

        # 2. Platform format and schema validation
        if package.content_format not in channel.content_formats:
            checks.append(
                QualityCheckItem(
                    check_name="format_schema_validation",
                    status="FAIL",
                    detail=f"Format '{package.content_format}' is not supported on '{channel.channel_id}'.",
                    category="format_schema",
                    severity="HIGH",
                    affected_field="content_format",
                    recommendation=f"Use one of the supported formats: {', '.join(channel.content_formats)}.",
                )
            )
        else:
            try:
                validate_format_payload(
                    package.platform,
                    package.content_format,
                    package.format_payload,
                )
                checks.append(
                    QualityCheckItem(
                        check_name="format_schema_validation",
                        status="PASS",
                        detail=f"Format payload matches '{package.platform}/{package.content_format}' schema.",
                        category="format_schema",
                        severity="INFO",
                        affected_field="format_payload",
                    )
                )
            except Exception as exc:
                checks.append(
                    QualityCheckItem(
                        check_name="format_schema_validation",
                        status="FAIL",
                        detail=f"Format payload failed schema validation: {exc}",
                        category="format_schema",
                        severity="HIGH",
                        affected_field="format_payload",
                        recommendation="Fix missing or malformed fields inside format_payload.",
                    )
                )

        # 3. Required core fields
        missing_fields = [
            name
            for name, val in (
                ("topic", package.topic),
                ("hook", package.hook),
                ("main_body", package.main_body),
                ("caption_or_description", package.caption_or_description),
                ("cta", package.cta),
            )
            if not val or not val.strip()
        ]
        if package.content_format == "Long-form videos" and not (package.thumbnail_concept or "").strip():
            missing_fields.append("thumbnail_concept")

        if missing_fields:
            checks.append(
                QualityCheckItem(
                    check_name="required_fields",
                    status="FAIL",
                    detail=f"Missing or empty required fields: {', '.join(missing_fields)}.",
                    category="completeness",
                    severity="HIGH",
                    affected_field=", ".join(missing_fields),
                    recommendation="Populate all required content fields before submitting for approval.",
                )
            )
        else:
            checks.append(
                QualityCheckItem(
                    check_name="required_fields",
                    status="PASS",
                    detail="All required top-level and format-critical fields are populated.",
                    category="completeness",
                    severity="INFO",
                    affected_field="package",
                )
            )

        # 4. Language & nested script, mixed-language, brand preservation, and readability validation
        if package.language not in channel.supported_languages:
            checks.append(
                QualityCheckItem(
                    check_name="language_consistency",
                    status="FAIL",
                    detail=f"Language '{package.language}' is not supported by channel '{channel.channel_id}'.",
                    category="language",
                    severity="HIGH",
                    affected_field="language",
                    recommendation=f"Switch language to one of: {', '.join(channel.supported_languages)}.",
                )
            )
        else:
            lang_res = self._language_adapter.validate_nested_content(
                language=package.language,
                company_name=business.company_name,
                content_fields={
                    "hook": package.hook,
                    "main_body": package.main_body,
                    "caption_or_description": package.caption_or_description,
                    "cta": package.cta,
                    "format_payload": package.format_payload,
                },
            )
            if lang_res.missing_devanagari_paths:
                checks.append(
                    QualityCheckItem(
                        check_name="language_consistency",
                        status="FAIL",
                        detail=(
                            f"Nested fields lack Devanagari Hindi script: "
                            f"{', '.join(lang_res.missing_devanagari_paths[:6])}."
                        ),
                        category="language",
                        severity="HIGH",
                        affected_field=", ".join(lang_res.missing_devanagari_paths[:3]),
                        recommendation="Rewrite the flagged nested fields in natural Devanagari Hindi.",
                    )
                )
            elif package.language in ("English", "Hinglish") and lang_res.mixed_language_paths:
                detail_msg = (
                    f"English package contains non-English Devanagari script in nested fields: "
                    f"{', '.join(lang_res.mixed_language_paths[:6])}."
                    if package.language == "English"
                    else f"Hinglish package contains Devanagari script instead of Roman-alphabet Hinglish: "
                    f"{', '.join(lang_res.mixed_language_paths[:6])}."
                )
                rec_msg = (
                    "Ensure all narrative fields are cleanly written in English."
                    if package.language == "English"
                    else "Rewrite the flagged sections strictly in Roman-script Hinglish (English alphabet), without Devanagari characters."
                )
                checks.append(
                    QualityCheckItem(
                        check_name="language_consistency",
                        status="FAIL",
                        detail=detail_msg,
                        category="language",
                        severity="HIGH",
                        affected_field=", ".join(lang_res.mixed_language_paths[:3]),
                        recommendation=rec_msg,
                    )
                )
            else:
                checks.append(
                    QualityCheckItem(
                        check_name="language_consistency",
                        status="PASS",
                        detail=f"Language script consistency verified for '{package.language}' across nested fields.",
                        category="language",
                        severity="INFO",
                        affected_field="language",
                    )
                )

            if package.language == "Hindi" and lang_res.mixed_language_paths:
                checks.append(
                    QualityCheckItem(
                        check_name="language_mixed_script",
                        status="WARNING",
                        detail=(
                            f"Hindi fields show excessive mixed English words instead of conversational Devanagari: "
                            f"{', '.join(lang_res.mixed_language_paths[:5])}."
                        ),
                        category="language",
                        severity="MEDIUM",
                        affected_field=", ".join(lang_res.mixed_language_paths[:3]),
                        recommendation="Rewrite the flagged sections into natural conversational Hindi while keeping only technical terms.",
                    )
                )

            if lang_res.translated_brand_name_paths:
                checks.append(
                    QualityCheckItem(
                        check_name="brand_name_preservation",
                        status="WARNING",
                        detail=(
                            f"Official brand name '{business.company_name}' appears translated/transliterated in: "
                            f"{', '.join(lang_res.translated_brand_name_paths[:4])}."
                        ),
                        category="language",
                        severity="MEDIUM",
                        affected_field=", ".join(lang_res.translated_brand_name_paths[:3]),
                        recommendation=f"Keep official brand name untranslated as '{business.company_name}'.",
                    )
                )

            if lang_res.readability_issues:
                checks.append(
                    QualityCheckItem(
                        check_name="narrative_readability",
                        status="WARNING",
                        detail=" ".join(lang_res.readability_issues),
                        category="language",
                        severity="LOW",
                        affected_field="format_payload",
                        recommendation="Vary wording across scenes/slides/script sections so each unit adds unique value.",
                    )
                )

        # 5. Provenance & source references
        provenance_status = self._check_provenance(
            package=package,
            linked_research_urls=linked_research_urls,
            checks=checks,
        )

        # 6. Verification claims tracking
        if not package.claims_requiring_verification:
            checks.append(
                QualityCheckItem(
                    check_name="verification_tracking",
                    status="WARNING",
                    detail="No company verification notes are recorded on this content package.",
                    category="verification",
                    severity="LOW",
                    affected_field="claims_requiring_verification",
                    recommendation="Confirm whether any brand-specific claims require verification before approval.",
                )
            )
        else:
            checks.append(
                QualityCheckItem(
                    check_name="verification_tracking",
                    status="PASS",
                    detail=f"{len(package.claims_requiring_verification)} verification note(s) tracked for reviewer.",
                    category="verification",
                    severity="INFO",
                    affected_field="claims_requiring_verification",
                )
            )

        # 7. Brand-specific deterministic guardrails
        self._check_business_guardrails(
            package=package,
            business=business,
            checks=checks,
            verified_knowledge=verified_knowledge,
        )
        return provenance_status

    @staticmethod
    def _check_provenance(
        *,
        package: ContentPackageResponse,
        linked_research_urls: Optional[Set[str]],
        checks: List[QualityCheckItem],
    ) -> str:
        has_research_link = bool(package.research_id or package.research_ids)
        if has_research_link:
            if not package.source_references:
                checks.append(
                    QualityCheckItem(
                        check_name="research_provenance",
                        status="FAIL",
                        detail="Package references a research record but contains zero source_references.",
                        category="provenance",
                        severity="HIGH",
                        affected_field="source_references",
                        recommendation="Re-attach verified Tavily sources from the linked research record.",
                    )
                )
                return "missing_expected_sources"

            invalid_urls = [
                src.url
                for src in package.source_references
                if not src.url.startswith(("http://", "https://")) or not src.title.strip() or not src.snippet.strip()
            ]
            if invalid_urls:
                checks.append(
                    QualityCheckItem(
                        check_name="research_provenance",
                        status="FAIL",
                        detail="One or more source references have missing metadata or invalid URLs.",
                        category="provenance",
                        severity="HIGH",
                        affected_field="source_references",
                        recommendation="Ensure every source reference preserves a valid title, snippet, and URL.",
                    )
                )
                return "invalid_sources"

            if linked_research_urls is not None:
                unlinked = [
                    src.url
                    for src in package.source_references
                    if src.url not in linked_research_urls
                ]
                if unlinked:
                    checks.append(
                        QualityCheckItem(
                            check_name="research_provenance",
                            status="FAIL",
                            detail=f"Source URL(s) do not match linked research record(s): {', '.join(unlinked[:3])}.",
                            category="provenance",
                            severity="CRITICAL",
                            affected_field="source_references",
                            recommendation="Remove unverified or fabricated citations and retain only Tavily research URLs.",
                        )
                    )
                    return "fabricated_sources"

            checks.append(
                QualityCheckItem(
                    check_name="research_provenance",
                    status="PASS",
                    detail=f"Research-backed package with {len(package.source_references)} verified source reference(s).",
                    category="provenance",
                    severity="INFO",
                    affected_field="source_references",
                )
            )
            return "research_backed"

        # Standalone mode
        if package.source_references:
            checks.append(
                QualityCheckItem(
                    check_name="research_provenance",
                    status="FAIL",
                    detail="Standalone package without research linkage cannot include unverified source_references.",
                    category="provenance",
                    severity="CRITICAL",
                    affected_field="source_references",
                    recommendation="Link a saved Tavily research record or remove unverified source_references.",
                )
            )
            return "unlinked_sources"

        checks.append(
            QualityCheckItem(
                check_name="research_provenance",
                status="WARNING",
                detail="Standalone content generated without linked Tavily research; verify any factual claims manually.",
                category="provenance",
                severity="MEDIUM",
                affected_field="research_id",
                recommendation="Run /research for factual topics or verify statements against approved company documents.",
            )
        )
        return "standalone"

    @classmethod
    def _collect_text_for_guardrails(cls, package: ContentPackageResponse) -> str:
        parts: List[str] = [
            package.topic,
            package.hook,
            package.main_body,
            package.caption_or_description,
            package.cta,
            package.thumbnail_concept or "",
        ]

        def _walk(node: Any) -> None:
            if isinstance(node, str):
                parts.append(node)
            elif isinstance(node, list):
                for item in node:
                    _walk(item)
            elif isinstance(node, dict):
                for k, v in node.items():
                    if k != "format_type":
                        _walk(v)

        _walk(package.format_payload)
        return "\n".join(p for p in parts if p)

    def _check_business_guardrails(
        self,
        *,
        package: ContentPackageResponse,
        business: BusinessProfileSchema,
        checks: List[QualityCheckItem],
        verified_knowledge: Optional[List[BrandKnowledgeResponse]] = None,
    ) -> None:
        raw_text = self._collect_text_for_guardrails(package)
        sanitized_text = _PLACEHOLDER_RE.sub(" ", raw_text)
        active_knowledge = [item for item in (verified_knowledge or []) if item.is_active]
        verified_corpus = _build_verified_corpus(active_knowledge)

        if active_knowledge:
            checks.append(
                QualityCheckItem(
                    check_name="verified_knowledge_grounding",
                    status="PASS",
                    detail=(
                        f"{len(active_knowledge)} active Verified Company Fact(s) from Brand Studio loaded "
                        "for factual guardrail matching."
                    ),
                    category="brand_guardrails",
                    severity="INFO",
                    affected_field="package",
                )
            )

        if business.business_id == "real_estate":
            violations: List[Tuple[str, str, str]] = []
            if _has_unverified_match(
                sanitized_text,
                _CURRENCY_OR_PRICE_RE,
                verified_corpus,
                expand_currency=True,
            ):
                violations.append(
                    (
                        "real_estate_pricing_guardrail",
                        "Unverified price or currency figure detected outside [COMPANY CONFIRMATION REQUIRED] markers.",
                        "Remove unverified pricing, replace with [COMPANY CONFIRMATION REQUIRED: verified pricing], or save the approved figure in Brand Studio Verified Knowledge.",
                    )
                )
            if _RE_GUARANTEED_ROI_RE.search(sanitized_text):
                violations.append(
                    (
                        "real_estate_roi_guardrail",
                        "Guaranteed return or ROI claim detected, which violates Real Estate accuracy guardrails.",
                        "Remove guaranteed ROI/appreciation promises and stick to factual educational framing.",
                    )
                )
            if _has_unverified_match(
                sanitized_text,
                _RE_UNVERIFIED_RERA_RE,
                verified_corpus,
                extract_rera_id=True,
            ):
                violations.append(
                    (
                        "real_estate_rera_guardrail",
                        "Specific RERA approval or registration ID claim detected without verified document backing.",
                        "Replace project-specific approval claims with general RERA education, [COMPANY CONFIRMATION REQUIRED: RERA ID], or add the official RERA record to Brand Studio Verified Knowledge.",
                    )
                )
            if _has_unverified_match(
                sanitized_text,
                _RE_ACHIEVEMENT_RE,
                verified_corpus,
            ):
                violations.append(
                    (
                        "real_estate_achievement_guardrail",
                        "Unverified company award, #1 ranking, or testimonial claim detected.",
                        "Remove unverified company achievements or confirm against approved company profile.",
                    )
                )

            if violations:
                for check_name, detail, rec in violations:
                    checks.append(
                        QualityCheckItem(
                            check_name=check_name,
                            status="FAIL",
                            detail=detail,
                            category="brand_guardrails",
                            severity="CRITICAL",
                            affected_field="main_body,caption_or_description",
                            recommendation=rec,
                        )
                    )
            else:
                checks.append(
                    QualityCheckItem(
                        check_name="real_estate_guardrails",
                        status="PASS",
                        detail="No invented Real Estate prices, RERA approvals, ROI guarantees, or achievements detected.",
                        category="brand_guardrails",
                        severity="INFO",
                        affected_field="package",
                    )
                )
            return

        if business.business_id == "numerology":
            text_without_negated_science = _NUM_NEGATED_SCIENCE_RE.sub(" ", sanitized_text)
            num_violations: List[Tuple[str, str, str]] = []
            if _NUM_SCIENTIFIC_PROOF_RE.search(text_without_negated_science):
                num_violations.append(
                    (
                        "numerology_scientific_claim_guardrail",
                        "Content claims numerology is scientifically proven or a scientific fact.",
                        "Reframe interpretations explicitly as traditional beliefs, symbolic systems, or spiritual perspectives.",
                    )
                )
            if _NUM_GUARANTEE_RE.search(sanitized_text):
                num_violations.append(
                    (
                        "numerology_guarantee_guardrail",
                        "Content promises guaranteed health, financial, relationship, or life outcomes.",
                        "Remove all outcome guarantees and use reflective, non-deterministic framing.",
                    )
                )
            if _has_unverified_match(
                sanitized_text,
                _NUM_SERVICE_CLAIM_RE,
                verified_corpus,
                expand_currency=True,
            ):
                num_violations.append(
                    (
                        "numerology_service_pricing_guardrail",
                        "Unverified consultation price or practitioner award claim detected.",
                        "Replace unverified pricing/awards with [COMPANY CONFIRMATION REQUIRED: approved service details] or save them in Brand Studio Verified Knowledge.",
                    )
                )

            if num_violations:
                for check_name, detail, rec in num_violations:
                    checks.append(
                        QualityCheckItem(
                            check_name=check_name,
                            status="FAIL",
                            detail=detail,
                            category="brand_guardrails",
                            severity="CRITICAL",
                            affected_field="main_body,caption_or_description",
                            recommendation=rec,
                        )
                    )
            else:
                checks.append(
                    QualityCheckItem(
                        check_name="numerology_guardrails",
                        status="PASS",
                        detail="No prohibited scientific claims, outcome guarantees, or invented pricing detected.",
                        category="brand_guardrails",
                        severity="INFO",
                        affected_field="package",
                    )
                )

            if not _NUM_TRADITIONAL_FRAMING_RE.search(raw_text):
                checks.append(
                    QualityCheckItem(
                        check_name="numerology_epistemic_framing",
                        status="WARNING",
                        detail="Content does not explicitly state that numerology reflects traditional beliefs or symbolic perspectives.",
                        category="brand_guardrails",
                        severity="MEDIUM",
                        affected_field="main_body,caption_or_description",
                        recommendation="Add explicit traditional/symbolic framing so interpretations are not read as scientific fact.",
                    )
                )

    def _run_gemini_review(
        self,
        *,
        package: ContentPackageResponse,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        provenance_status: str,
        verified_knowledge: Optional[List[BrandKnowledgeResponse]] = None,
    ) -> Optional[_GeminiQCReview]:
        guardrails = "\n".join(f"- {rule}" for rule in business.accuracy_guardrails)
        active_knowledge = [item for item in (verified_knowledge or []) if item.is_active]
        knowledge_guidance = ""
        if active_knowledge:
            knowledge_guidance = (
                "\nApproved company facts in verified_company_facts below are pre-verified by Brand Studio; "
                "flag only claims that contradict or extend beyond them."
            )
        hinglish_guidance = (
            "\nNote: This package is written in Hinglish (spoken Hindi in Roman/English script). "
            "Evaluate Roman-script Hinglish readability, clarity, and natural conversational tone "
            "without penalizing Hinglish for mixing Hindi and English words in Latin script."
            if package.language == "Hinglish"
            else ""
        )
        system_instruction = (
            "You are an independent Quality Control reviewer for social media marketing content.\n"
            "Evaluate clarity, audience relevance, hook strength, structure/readability, brand voice, "
            "repetition, CTA relevance, platform suitability, and unsupported or exaggerated claims.\n"
            "IMPORTANT: Do NOT certify factual truth. Flag any factual or company-specific claims that require verification."
            f"{knowledge_guidance}"
            f"{hinglish_guidance}\n"
            f"Remember channel brand tone is '{channel.brand_tone}' and target audience is '{channel.target_audience}'.\n"
            f"Mandatory business guardrails:\n{guardrails}"
        )
        payload = {
            "business_id": business.business_id,
            "company_name": business.company_name,
            "channel_id": channel.channel_id,
            "platform": package.platform,
            "content_format": package.content_format,
            "language": package.language,
            "provenance_status": provenance_status,
            "source_count": len(package.source_references),
            "topic": package.topic,
            "objective": package.objective,
            "hook": package.hook,
            "main_body": package.main_body,
            "caption_or_description": package.caption_or_description,
            "cta": package.cta,
            "hashtags_or_keywords": package.hashtags_or_keywords,
            "format_payload": package.format_payload,
            "claims_requiring_verification": package.claims_requiring_verification,
        }
        if active_knowledge:
            payload["verified_company_facts"] = [
                {
                    "category": item.category,
                    "title": item.title,
                    "content": item.content,
                    "source_label": item.source_label,
                }
                for item in active_knowledge
            ]
        prompt = (
            "Review the following content package independently and return a structured JSON quality review:\n\n"
            f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
        )
        try:
            return self._gemini.generate_structured(
                prompt,
                response_model=_GeminiQCReview,
                system_instruction=system_instruction,
                temperature=0.1,
            )
        except (ExternalServiceError, Exception):
            return None
