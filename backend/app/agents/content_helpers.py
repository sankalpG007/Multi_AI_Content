"""Shared helpers for platform content generation agents (Instagram and YouTube)."""

from dataclasses import dataclass
import json
from typing import Any, Dict, List, Optional

from app.agents.language_adapter import LanguageAdapter
from app.schemas.brand_studio import BrandKnowledgeResponse
from app.schemas.business import BusinessProfileSchema
from app.schemas.channel import ChannelProfileSchema
from app.schemas.research import ResearchResponse, SourceReference
from app.schemas.strategy import StrategyResponse
from app.services.exceptions import ExternalServiceError


@dataclass(frozen=True)
class ContentDraft:
    """Generated and schema-validated platform content package ready for persistence."""

    hook: str
    main_body: str
    format_payload: Dict[str, Any]
    caption_or_description: str
    cta: str
    hashtags_or_keywords: List[str]
    visual_prompts: List[str]
    thumbnail_concept: Optional[str]
    source_references: List[SourceReference]
    claims_requiring_verification: List[str]


def build_domain_guardrail_instructions(business: BusinessProfileSchema) -> str:
    """Return mandatory brand-specific accuracy and compliance rules."""
    if business.business_id == "real_estate":
        return (
            "Real Estate Rules:\n"
            "- Separate general Pan-India property education from company-specific project promotions.\n"
            "- Never invent property prices, project availability, approvals, RERA IDs, amenities, locations, legal clearances, ROI, or company achievements.\n"
            "- Insert `[COMPANY CONFIRMATION REQUIRED: <detail>]` whenever company-specific details are needed but missing."
        )
    return (
        "Numerology Rules:\n"
        "- Present numerology and astrology interpretations strictly as traditional beliefs, symbolic systems, or spiritual perspectives.\n"
        "- Never claim scientific proof or guarantee health, financial, relationship, or life outcomes.\n"
        "- Never invent consultation prices, course details, methodologies, practitioner credentials, or testimonials.\n"
        "- Insert `[COMPANY CONFIRMATION REQUIRED: <detail>]` for missing service/pricing details."
    )


def build_system_instruction(
    *,
    role_title: str,
    business: BusinessProfileSchema,
    channel: ChannelProfileSchema,
    language: str,
    guidance: str,
    language_adapter: LanguageAdapter,
) -> str:
    """Compose unified system instruction for content generation agents."""
    guardrails = "\n".join(f"- {rule}" for rule in business.accuracy_guardrails)
    lang_rules = language_adapter.build_instructions(
        language=language,
        business=business,
    )
    domain_rules = build_domain_guardrail_instructions(business)
    return (
        f"You are a {role_title} for '{business.company_name}' ({channel.channel_id}).\n"
        f"Task: {guidance}\n"
        f"Channel note: Brand tone is currently '{channel.brand_tone}', visual guidelines are '{channel.visual_guidelines}'. "
        "Keep tone professional, helpful, and compliant without inventing unconfirmed brand rules.\n"
        "Writing craft rules:\n"
        "- Open directly with a concrete hook — never use generic filler like 'In today's fast-paced world' or 'Welcome back to our channel'.\n"
        "- Make every scene, slide, frame, chapter, and script section distinct and non-repetitive.\n"
        "- Keep outputs 100% consistent with the requested format structure.\n"
        f"{lang_rules}\n"
        f"{domain_rules}\n"
        f"Mandatory accuracy guardrails:\n{guardrails}"
    )


def format_verified_knowledge_section(
    verified_knowledge: Optional[List[BrandKnowledgeResponse]],
) -> Optional[str]:
    """Format active BrandKnowledgeItem records into a prompt-ready block."""
    if not verified_knowledge:
        return None
    active_items = [item for item in verified_knowledge if item.is_active]
    if not active_items:
        return None
    lines = [
        "VERIFIED COMPANY FACTS (Approved for Direct Use — do not contradict or invent beyond these facts):"
    ]
    for item in active_items:
        source_note = f" [Source: {item.source_label}]" if item.source_label else ""
        lines.append(f"- [{item.category}] {item.title}: {item.content}{source_note}")
    return "\n".join(lines)


def build_generation_prompt(
    *,
    business: BusinessProfileSchema,
    channel: ChannelProfileSchema,
    platform: str,
    content_format: str,
    language: str,
    topic: str,
    objective: Optional[str],
    target_audience: Optional[str] = None,
    tone_style: Optional[str] = None,
    research: Optional[ResearchResponse],
    strategy: Optional[StrategyResponse],
    verified_knowledge: Optional[List[BrandKnowledgeResponse]] = None,
    catalog_repo: Optional[Any] = None,
    db: Optional[Any] = None,
) -> str:
    """Build structured JSON prompt with optional audience, tone, research, strategy, and verified brand facts."""
    resolved_knowledge = verified_knowledge
    if resolved_knowledge is None and catalog_repo is not None:
        resolved_knowledge = catalog_repo.list_knowledge_items(
            business.business_id,
            active_only=True,
        )
    elif resolved_knowledge is None and db is not None:
        from app.repositories.catalog_repository import CatalogRepository

        resolved_knowledge = CatalogRepository(db).list_knowledge_items(
            business.business_id,
            active_only=True,
        )

    context: Dict[str, Any] = {
        "business_id": business.business_id,
        "company_name": business.company_name,
        "target_market": business.target_market,
        "channel_id": channel.channel_id,
        "platform": platform,
        "content_format": content_format,
        "language": language,
        "topic": topic,
        "objective": objective or "Brand awareness and audience engagement",
        "target_audience": target_audience or (strategy.suggested_target_audience if strategy else "Pan-India target audience aligned with channel profile"),
        "requested_tone_style": tone_style or channel.brand_tone,
        "provenance_mode": "research_backed" if research is not None else "standalone_without_research",
    }
    if research is not None:
        context["research"] = {
            "research_summary": research.research_summary,
            "key_findings": research.key_findings,
            "potential_content_angles": research.potential_content_angles,
            "relevant_keywords": research.relevant_keywords,
            "claims_requiring_company_verification": research.claims_requiring_company_verification,
            "source_titles_and_urls": [
                {"title": s.title, "url": s.url} for s in research.source_references
            ],
        }
    else:
        context["research_note"] = (
            "No live Tavily research was supplied (standalone mode). "
            "Stick to general educational framing, avoid unverified statistics or factual claims, "
            "and list any factual/company statements needing verification."
        )
    if strategy is not None:
        context["strategy"] = {
            "suggested_campaign_themes": strategy.suggested_campaign_themes,
            "suggested_target_audience": strategy.suggested_target_audience,
            "campaign_objective": strategy.campaign_objective,
            "suggested_content_angles": strategy.suggested_content_angles,
            "recommended_formats": strategy.recommended_formats,
            "potential_cta": strategy.potential_cta,
            "suggested_keywords": strategy.suggested_keywords,
            "compliance_notes": strategy.compliance_notes,
        }

    verified_block = format_verified_knowledge_section(resolved_knowledge)
    if verified_block:
        context["verified_company_facts"] = [
            {
                "category": item.category,
                "title": item.title,
                "content": item.content,
                "source_label": item.source_label,
            }
            for item in (resolved_knowledge or [])
            if item.is_active
        ]

    parts = [
        f"Generate a complete, structured JSON {platform.capitalize()} content package using the context below:\n\n"
        f"{json.dumps(context, ensure_ascii=False, indent=2)}"
    ]
    if verified_block:
        parts.append(verified_block)
    return "\n\n".join(parts)


def merge_research_sources(
    *,
    research: Optional[ResearchResponse],
    extra_sources: Optional[List[SourceReference]],
) -> List[SourceReference]:
    """Combine and deduplicate verified Tavily sources without inventing citations."""
    merged: List[SourceReference] = []
    seen_urls = set()
    candidates = list(research.source_references if research is not None else []) + list(extra_sources or [])
    for src in candidates:
        if src.url not in seen_urls:
            seen_urls.add(src.url)
            merged.append(src)
    return merged


def build_verification_claims(
    *,
    business: BusinessProfileSchema,
    generated_claims: List[str],
    research: Optional[ResearchResponse],
    has_sources: bool,
    verified_knowledge: Optional[List[BrandKnowledgeResponse]] = None,
) -> List[str]:
    """Assemble deduplicated verification claims including standalone provenance notes."""
    claims: List[str] = list(generated_claims)
    if research is not None:
        claims.extend(research.claims_requiring_company_verification)
    if not has_sources:
        claims.append(
            "Standalone generation without Tavily research backing; verify factual claims and add approved references before human approval."
        )
    has_active_knowledge = bool([item for item in (verified_knowledge or []) if item.is_active])
    if business.business_id == "real_estate":
        if has_active_knowledge:
            claims.append(
                "Cross-check any project pricing, RERA approvals, or amenities against the active Verified Company Facts in Brand Studio before approval."
            )
        else:
            claims.append(
                "Verify any company-specific project pricing, RERA approvals, availability, amenities, or location claims with Real Game Changer by Dr. Amol Mourya."
            )
    elif business.business_id == "numerology":
        if has_active_knowledge:
            claims.append(
                "Cross-check any consultation fees, course schedules, or practitioner bio details against active Verified Company Facts in Brand Studio."
            )
        else:
            claims.append(
                "Verify any consultation fees, course schedules, or practitioner bio details with Megha Maurya - Numerology & Astro."
            )
    return list(dict.fromkeys(item.strip() for item in claims if item and item.strip()))


def validate_generated_language(
    *,
    language_adapter: LanguageAdapter,
    language: str,
    hook: str,
    main_body: str,
    caption_or_description: str,
    cta: str,
    format_payload: Dict[str, Any],
    company_name: Optional[str] = None,
) -> None:
    """Validate nested generated text fields match the requested language script."""
    lang_check = language_adapter.validate_nested_content(
        language=language,
        company_name=company_name,
        content_fields={
            "hook": hook,
            "main_body": main_body,
            "caption_or_description": caption_or_description,
            "cta": cta,
            "format_payload": format_payload,
        },
    )
    if lang_check.missing_devanagari_paths:
        raise ExternalServiceError(
            service="gemini",
            message=(
                f"Generated {language} content did not contain Devanagari script in nested fields: "
                f"{', '.join(lang_check.missing_devanagari_paths[:5])}."
            ),
            error_code="gemini_language_mismatch",
            status_code=502,
            retryable=True,
        )
    if language in ("English", "Hinglish") and lang_check.mixed_language_paths:
        leak_desc = (
            "non-English script"
            if language == "English"
            else "Devanagari script (expected Roman-alphabet Hinglish)"
        )
        raise ExternalServiceError(
            service="gemini",
            message=(
                f"Generated {language} content leaked {leak_desc} in nested fields: "
                f"{', '.join(lang_check.mixed_language_paths[:5])}."
            ),
            error_code="gemini_language_mismatch",
            status_code=502,
            retryable=True,
        )
