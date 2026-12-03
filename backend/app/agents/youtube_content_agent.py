"""YouTube content generation agent for Long-form videos, YouTube Shorts, and Community posts."""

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
    YouTubeChapter,
    YouTubeCommunityPayload,
    YouTubeLongFormPayload,
    YouTubeScriptSection,
    YouTubeShortScene,
    YouTubeShortsPayload,
    validate_format_payload,
)
from app.schemas.research import ResearchResponse, SourceReference
from app.schemas.strategy import StrategyResponse
from app.services.gemini_service import GeminiService

YouTubeContentDraft = ContentDraft


class _GeminiYouTubeLongFormOutput(BaseModel):
    title_options: List[str] = Field(..., min_length=3)
    recommended_title: str = Field(..., min_length=3)
    hook: str = Field(..., min_length=5)
    chapters: List[YouTubeChapter] = Field(..., min_length=3)
    structured_script: List[YouTubeScriptSection] = Field(..., min_length=4)
    description: str = Field(..., min_length=10)
    keywords: List[str] = Field(..., min_length=3)
    hashtags: List[str] = Field(default_factory=list)
    cta: str = Field(..., min_length=3)
    thumbnail_concept: str = Field(..., min_length=5)
    thumbnail_text: str = Field(..., min_length=2)
    visual_prompts: List[str] = Field(..., min_length=1)
    claims_requiring_verification: List[str] = Field(default_factory=list)


class _GeminiYouTubeShortsOutput(BaseModel):
    hook_options: List[str] = Field(..., min_length=2)
    short_hook: str = Field(..., min_length=2)
    scenes: List[YouTubeShortScene] = Field(..., min_length=2)
    caption_or_description: str = Field(..., min_length=5)
    cta: str = Field(..., min_length=3)
    hashtags: List[str] = Field(..., min_length=2)
    keywords: List[str] = Field(..., min_length=2)
    visual_prompts: List[str] = Field(..., min_length=1)
    thumbnail_concept: Optional[str] = None
    claims_requiring_verification: List[str] = Field(default_factory=list)


class _GeminiYouTubeCommunityOutput(BaseModel):
    post_text: str = Field(..., min_length=5)
    engagement_question: str = Field(..., min_length=3)
    poll_concept: Optional[str] = None
    poll_options: Optional[List[str]] = None
    cta: str = Field(..., min_length=3)
    visual_prompt: Optional[str] = None
    claims_requiring_verification: List[str] = Field(default_factory=list)


@dataclass(frozen=True)
class _YouTubeFormatSpec:
    schema_cls: Type[BaseModel]
    guidance: str
    converter: Callable[
        [BaseModel],
        Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]],
    ]


def _convert_long_form(
    model: BaseModel,
) -> Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]]:
    data: _GeminiYouTubeLongFormOutput = model  # type: ignore[assignment]
    payload = YouTubeLongFormPayload(
        title_options=[t.strip() for t in data.title_options if t.strip()],
        recommended_title=data.recommended_title.strip(),
        hook=data.hook.strip(),
        chapters=data.chapters,
        structured_script=data.structured_script,
        description=data.description.strip(),
        keywords=[k.strip() for k in data.keywords if k.strip()],
        hashtags=[h.strip() for h in data.hashtags if h.strip()],
        cta=data.cta.strip(),
        thumbnail_concept=data.thumbnail_concept.strip(),
        thumbnail_text=data.thumbnail_text.strip(),
    )
    main_body = "\n\n".join(
        f"[{sec.section.strip()}]\n"
        f"Voiceover: {sec.spoken_script.strip()}\n"
        f"Visual/B-roll: {sec.b_roll_or_visual_note.strip()}"
        + (f"\nOn-screen text: {sec.on_screen_text.strip()}" if sec.on_screen_text else "")
        for sec in payload.structured_script
    )
    combined_tags = list(dict.fromkeys(payload.keywords + payload.hashtags))
    thumbnail_summary = f"{payload.thumbnail_concept} (Thumbnail text: {payload.thumbnail_text})"
    return (
        payload.hook,
        main_body,
        payload.model_dump(),
        payload.description,
        payload.cta,
        combined_tags,
        [p.strip() for p in data.visual_prompts if p.strip()],
        thumbnail_summary,
        [c.strip() for c in data.claims_requiring_verification if c.strip()],
    )


def _convert_shorts(
    model: BaseModel,
) -> Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]]:
    data: _GeminiYouTubeShortsOutput = model  # type: ignore[assignment]
    payload = YouTubeShortsPayload(
        hook_options=[h.strip() for h in data.hook_options if h.strip()],
        short_hook=data.short_hook.strip(),
        scenes=data.scenes,
        caption_or_description=data.caption_or_description.strip(),
        cta=data.cta.strip(),
        hashtags=[h.strip() for h in data.hashtags if h.strip()],
        keywords=[k.strip() for k in data.keywords if k.strip()],
        thumbnail_concept=data.thumbnail_concept.strip() if data.thumbnail_concept else None,
    )
    main_body = "\n".join(
        f"Scene {s.scene_number}: [VO] {s.spoken_line.strip()} | [On-Screen] {s.on_screen_text.strip()} | [Visual] {s.visual_direction.strip()}"
        for s in payload.scenes
    )
    combined_tags = list(dict.fromkeys(payload.hashtags + payload.keywords))
    return (
        payload.short_hook,
        main_body,
        payload.model_dump(),
        payload.caption_or_description,
        payload.cta,
        combined_tags,
        [p.strip() for p in data.visual_prompts if p.strip()],
        payload.thumbnail_concept,
        [c.strip() for c in data.claims_requiring_verification if c.strip()],
    )


def _convert_community(
    model: BaseModel,
) -> Tuple[str, str, Dict[str, Any], str, str, List[str], List[str], Optional[str], List[str]]:
    data: _GeminiYouTubeCommunityOutput = model  # type: ignore[assignment]
    poll_options = (
        [opt.strip() for opt in data.poll_options if opt.strip()]
        if data.poll_options
        else None
    )
    payload = YouTubeCommunityPayload(
        post_text=data.post_text.strip(),
        engagement_question=data.engagement_question.strip(),
        poll_concept=data.poll_concept.strip() if data.poll_concept else None,
        poll_options=poll_options,
        visual_prompt=data.visual_prompt.strip() if data.visual_prompt else None,
        cta=data.cta.strip(),
    )
    body_parts = [payload.post_text, f"Engagement Question: {payload.engagement_question}"]
    if payload.poll_options:
        body_parts.append("Poll Options: " + " | ".join(payload.poll_options))
    main_body = "\n".join(body_parts)
    visual_prompts = [payload.visual_prompt] if payload.visual_prompt else []
    return (
        payload.engagement_question,
        main_body,
        payload.model_dump(),
        payload.post_text,
        payload.cta,
        [],
        visual_prompts,
        None,
        [c.strip() for c in data.claims_requiring_verification if c.strip()],
    )


_YOUTUBE_FORMAT_SPECS: Dict[str, _YouTubeFormatSpec] = {
    "Long-form videos": _YouTubeFormatSpec(
        schema_cls=_GeminiYouTubeLongFormOutput,
        guidance=(
            "Generate a complete, recording-ready YouTube Long-form video package with: "
            "3 distinct non-repetitive title_options, strongest recommended_title, retention-focused 30s opening hook (stating clear viewer payoff), "
            "timestamped chapters with concrete key_points, thorough structured_script (Hook Intro -> Context -> Core Deep-Dives -> "
            "Practical Examples/Checklist -> Recap & CTA with natural spoken script, B-roll notes, and on-screen text cues), "
            "SEO description, keywords, hashtags, CTA, detailed thumbnail_concept, crisp 2-4 word thumbnail_text, and visual_prompts."
        ),
        converter=_convert_long_form,
    ),
    "YouTube Shorts": _YouTubeFormatSpec(
        schema_cls=_GeminiYouTubeShortsOutput,
        guidance=(
            "Generate a high-retention vertical YouTube Short (<60s) with 2-3 varied hook_options, sharpest short_hook, "
            "3-5 crisp scenes (realistic duration_seconds, spoken_line voiceover, punchy on_screen_text, clear visual_direction), "
            "closing CTA, concise description, hashtags, keywords, and visual_prompts."
        ),
        converter=_convert_shorts,
    ),
    "Community posts": _YouTubeFormatSpec(
        schema_cls=_GeminiYouTubeCommunityOutput,
        guidance=(
            "Generate an engaging YouTube Community post with concise post_text, thought-provoking engagement_question, "
            "optional poll_concept and 3-4 distinct poll_options, clear CTA, and optional visual_prompt. "
            "Do not include video script scenes or timestamped chapters."
        ),
        converter=_convert_community,
    ),
}


class YouTubeContentAgent:
    """Generates compliant, format-specific YouTube content packages."""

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
        """Generate a YouTube package for Long-form videos, YouTube Shorts, or Community posts."""
        spec = _YOUTUBE_FORMAT_SPECS.get(content_format)
        if spec is None:
            raise ValueError(f"Unsupported YouTube format: '{content_format}'")

        system_instruction = build_system_instruction(
            role_title="YouTube video strategist and scriptwriter",
            business=business,
            channel=channel,
            language=language,
            guidance=spec.guidance,
            language_adapter=self._language_adapter,
        )
        prompt = build_generation_prompt(
            business=business,
            channel=channel,
            platform="youtube",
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

        validate_format_payload("youtube", content_format, format_payload)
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
