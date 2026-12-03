"""Instagram content generation agent for all four supported formats."""

from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple, Type

from pydantic import BaseModel, Field

from app.agents.content_helpers import (
    ContentDraft,
    build_generation_prompt,
    build_system_instruction,
    build_verification_claims,
    merge_research_sources,
    validate_generated_language,
)
from app.agents.language_adapter import LanguageAdapter
from app.schemas.brand_studio import BrandKnowledgeResponse
from app.schemas.business import BusinessProfileSchema
from app.schemas.channel import ChannelProfileSchema
from app.schemas.content import (
    InstagramCarouselPayload,
    InstagramCarouselSlide,
    InstagramReelPayload,
    InstagramReelScene,
    InstagramStaticPayload,
    InstagramStoryFrame,
    InstagramStoryPayload,
    validate_format_payload,
)
from app.schemas.research import ResearchResponse, SourceReference
from app.schemas.strategy import StrategyResponse
from app.services.gemini_service import GeminiService

InstagramContentDraft = ContentDraft


class _GeminiReelOutput(BaseModel):
    hook: str = Field(..., min_length=2)
    scenes: List[InstagramReelScene] = Field(..., min_length=2)
    caption: str = Field(..., min_length=5)
    cta: str = Field(..., min_length=3)
    hashtags: List[str] = Field(..., min_length=2)
    visual_prompts: List[str] = Field(..., min_length=1)
    thumbnail_concept: str = Field(..., min_length=3)
    claims_requiring_verification: List[str] = Field(default_factory=list)


class _GeminiCarouselOutput(BaseModel):
    cover_headline: str = Field(..., min_length=3)
    slides: List[InstagramCarouselSlide] = Field(..., min_length=3)
    caption: str = Field(..., min_length=5)
    cta: str = Field(..., min_length=3)
    hashtags: List[str] = Field(..., min_length=2)
    visual_prompts: List[str] = Field(..., min_length=1)
    thumbnail_concept: Optional[str] = None
    claims_requiring_verification: List[str] = Field(default_factory=list)


class _GeminiStoryOutput(BaseModel):
    frames: List[InstagramStoryFrame] = Field(..., min_length=2)
    interactive_engagement_idea: str = Field(..., min_length=4)
    cta: str = Field(..., min_length=3)
    visual_prompts: List[str] = Field(..., min_length=1)
    claims_requiring_verification: List[str] = Field(default_factory=list)


class _GeminiStaticOutput(BaseModel):
    headline: str = Field(..., min_length=3)
    post_copy: str = Field(..., min_length=5)
    visual_composition: str = Field(..., min_length=5)
    caption: str = Field(..., min_length=5)
    cta: str = Field(..., min_length=3)
    hashtags: List[str] = Field(..., min_length=2)
    visual_prompts: List[str] = Field(..., min_length=1)
    claims_requiring_verification: List[str] = Field(default_factory=list)


@dataclass(frozen=True)
class _FormatSpec:
    schema_cls: Type[BaseModel]
    guidance: str
    converter: Callable[
        [BaseModel],
        Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]],
    ]


def _convert_reel(model: BaseModel) -> Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]]:
    data: _GeminiReelOutput = model  # type: ignore[assignment]
    payload = InstagramReelPayload(
        hook=data.hook.strip(),
        scenes=data.scenes,
        caption=data.caption.strip(),
        cta=data.cta.strip(),
        hashtags=[tag.strip() for tag in data.hashtags if tag.strip()],
    )
    main_body = "\n".join(
        f"Scene {s.scene_number}: [VO] {s.voiceover.strip()} | [On-Screen] {s.on_screen_text.strip()} | [Visual] {s.visual_direction.strip()}"
        for s in payload.scenes
    )
    return (
        payload.hook,
        main_body,
        payload.model_dump(),
        payload.caption,
        payload.cta,
        payload.hashtags,
        [p.strip() for p in data.visual_prompts if p.strip()],
        data.thumbnail_concept.strip(),
        [c.strip() for c in data.claims_requiring_verification if c.strip()],
    )


def _convert_carousel(model: BaseModel) -> Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]]:
    data: _GeminiCarouselOutput = model  # type: ignore[assignment]
    payload = InstagramCarouselPayload(
        cover_headline=data.cover_headline.strip(),
        slides=data.slides,
        caption=data.caption.strip(),
        cta=data.cta.strip(),
        hashtags=[tag.strip() for tag in data.hashtags if tag.strip()],
    )
    main_body = "\n".join(
        f"Slide {s.slide_number} ({s.headline.strip()}): {s.body_text.strip()}"
        for s in payload.slides
    )
    return (
        payload.cover_headline,
        main_body,
        payload.model_dump(),
        payload.caption,
        payload.cta,
        payload.hashtags,
        [p.strip() for p in data.visual_prompts if p.strip()],
        data.thumbnail_concept.strip() if data.thumbnail_concept else None,
        [c.strip() for c in data.claims_requiring_verification if c.strip()],
    )


def _convert_story(model: BaseModel) -> Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]]:
    data: _GeminiStoryOutput = model  # type: ignore[assignment]
    payload = InstagramStoryPayload(
        frames=data.frames,
        interactive_engagement_idea=data.interactive_engagement_idea.strip(),
        cta=data.cta.strip(),
    )
    hook = payload.frames[0].text_overlay.strip()
    main_body = "\n".join(
        f"Frame {f.frame_number}: {f.text_overlay.strip()} | [Visual] {f.visual_direction.strip()}"
        + (f" | [Sticker/Poll] {f.sticker_or_poll_idea.strip()}" if f.sticker_or_poll_idea else "")
        for f in payload.frames
    )
    caption_summary = f"Interactive Story Sequence — {payload.interactive_engagement_idea}"
    return (
        hook,
        main_body,
        payload.model_dump(),
        caption_summary,
        payload.cta,
        [],
        [p.strip() for p in data.visual_prompts if p.strip()],
        None,
        [c.strip() for c in data.claims_requiring_verification if c.strip()],
    )


def _convert_static(model: BaseModel) -> Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]]:
    data: _GeminiStaticOutput = model  # type: ignore[assignment]
    payload = InstagramStaticPayload(
        headline=data.headline.strip(),
        post_copy=data.post_copy.strip(),
        visual_composition=data.visual_composition.strip(),
        caption=data.caption.strip(),
        cta=data.cta.strip(),
        hashtags=[tag.strip() for tag in data.hashtags if tag.strip()],
    )
    main_body = f"{payload.post_copy}\n\n[Visual Composition] {payload.visual_composition}"
    return (
        payload.headline,
        main_body,
        payload.model_dump(),
        payload.caption,
        payload.cta,
        payload.hashtags,
        [p.strip() for p in data.visual_prompts if p.strip()],
        None,
        [c.strip() for c in data.claims_requiring_verification if c.strip()],
    )


_FORMAT_SPECS: Dict[str, _FormatSpec] = {
    "Reels": _FormatSpec(
        schema_cls=_GeminiReelOutput,
        guidance=(
            "Generate a scroll-stopping Instagram Reel with: an immediate 0-3s hook, 3-5 clearly sequenced scenes "
            "(each with realistic duration_seconds, conversational voiceover, punchy <=8-word on_screen_text, and specific visual_direction), "
            "value-rich caption, direct save/share/DM CTA, targeted hashtags, visual_prompts, and Reel cover thumbnail_concept."
        ),
        converter=_convert_reel,
    ),
    "Carousel posts": _FormatSpec(
        schema_cls=_GeminiCarouselOutput,
        guidance=(
            "Generate an educational Instagram Carousel with: a curiosity-driven cover_headline, 4-6 distinct slides following a logical narrative "
            "(context -> actionable step-by-step insights -> summary/checklist -> closing takeaway), concise headline & scannable body_text per slide, "
            "visual_direction per slide, caption, save/share CTA, hashtags, and visual_prompts."
        ),
        converter=_convert_carousel,
    ),
    "Stories": _FormatSpec(
        schema_cls=_GeminiStoryOutput,
        guidance=(
            "Generate an engaging Instagram Story sequence with 3-4 progressive frames (Hook question frame -> 1-2 micro-educational frames -> "
            "actionable wrap-up frame), each with concise text_overlay, visual_direction, and purposeful sticker_or_poll_idea, plus "
            "interactive_engagement_idea, direct reply/DM CTA, and visual_prompts."
        ),
        converter=_convert_story,
    ),
    "Static posts": _FormatSpec(
        schema_cls=_GeminiStaticOutput,
        guidance=(
            "Generate a crisp Instagram Static Post with: high-clarity headline, structured scannable post_copy, detailed graphic visual_composition, "
            "supporting caption, specific CTA, hashtags, and visual_prompts."
        ),
        converter=_convert_static,
    ),
}


class InstagramContentAgent:
    """Generates compliant, format-specific Instagram content packages."""

    def __init__(
        self,
        gemini_service: GeminiService,
        language_adapter: Optional[LanguageAdapter] = None,
    ) -> None:
        self._gemini = gemini_service
        self._language_adapter = language_adapter or LanguageAdapter()

    def generate(
        self,
        *,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        content_format: str,
        language: str,
        topic: str,
        objective: Optional[str] = None,
        target_audience: Optional[str] = None,
        tone_style: Optional[str] = None,
        research: Optional[ResearchResponse] = None,
        extra_sources: Optional[List[SourceReference]] = None,
        strategy: Optional[StrategyResponse] = None,
        verified_knowledge: Optional[List[BrandKnowledgeResponse]] = None,
    ) -> ContentDraft:
        """Generate an Instagram package for one of the four supported formats."""
        spec = _FORMAT_SPECS.get(content_format)
        if spec is None:
            raise ValueError(f"Unsupported Instagram format: '{content_format}'")

        system_instruction = build_system_instruction(
            role_title="Instagram content strategist and copywriter",
            business=business,
            channel=channel,
            language=language,
            guidance=spec.guidance,
            language_adapter=self._language_adapter,
        )
        prompt = build_generation_prompt(
            business=business,
            channel=channel,
            platform="instagram",
            content_format=content_format,
            language=language,
            topic=topic,
            objective=objective,
            target_audience=target_audience,
            tone_style=tone_style,
            research=research,
            strategy=strategy,
            verified_knowledge=verified_knowledge,
        )

        generated = self._gemini.generate_structured(
            prompt,
            response_model=spec.schema_cls,
            system_instruction=system_instruction,
            temperature=0.35,
        )

        (
            hook,
            main_body,
            format_payload,
            caption_or_description,
            cta,
            hashtags_or_keywords,
            visual_prompts,
            thumbnail_concept,
            claims,
        ) = spec.converter(generated)

        validate_format_payload("instagram", content_format, format_payload)
        validate_generated_language(
            language_adapter=self._language_adapter,
            language=language,
            hook=hook,
            main_body=main_body,
            caption_or_description=caption_or_description,
            cta=cta,
            format_payload=format_payload,
            company_name=business.company_name,
        )

        preserved_sources = merge_research_sources(research=research, extra_sources=extra_sources)
        merged_claims = build_verification_claims(
            business=business,
            generated_claims=claims,
            research=research,
            has_sources=bool(preserved_sources),
            verified_knowledge=verified_knowledge,
        )

        return ContentDraft(
            hook=hook,
            main_body=main_body,
            format_payload=format_payload,
            caption_or_description=caption_or_description,
            cta=cta,
            hashtags_or_keywords=hashtags_or_keywords,
            visual_prompts=visual_prompts,
            thumbnail_concept=thumbnail_concept,
            source_references=preserved_sources,
            claims_requiring_verification=merged_claims,
        )
