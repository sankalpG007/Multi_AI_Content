"""Selective single-section regeneration agent with strict schema and domain safety."""

import copy
import json
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from app.agents.content_helpers import build_domain_guardrail_instructions
from app.agents.language_adapter import LanguageAdapter
from app.schemas.business import BusinessProfileSchema
from app.schemas.channel import ChannelProfileSchema
from app.schemas.content import (
    ContentPackageResponse,
    ContentUpdateRequest,
    InstagramCarouselSlide,
    InstagramReelScene,
    InstagramStoryFrame,
    YouTubeScriptSection,
    YouTubeShortScene,
    validate_format_payload,
)
from app.services.exceptions import ExternalServiceError, ValidationRoutingError
from app.services.gemini_service import GeminiService


class _RegenTextOutput(BaseModel):
    text: str = Field(..., min_length=2)


class _RegenTitlesOutput(BaseModel):
    new_title_option: str = Field(..., min_length=3)
    recommended_title: Optional[str] = None


class _RegenThumbnailOutput(BaseModel):
    thumbnail_concept: str = Field(..., min_length=4)
    thumbnail_text: Optional[str] = None


class SectionRegenerator:
    """Safely regenerates or translates a single section of an existing ContentPackage."""

    def __init__(
        self,
        gemini_service: GeminiService,
        language_adapter: Optional[LanguageAdapter] = None,
    ) -> None:
        self._gemini = gemini_service
        self._language_adapter = language_adapter or LanguageAdapter()

    def regenerate_section(
        self,
        *,
        package: ContentPackageResponse,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        section: str,
        instruction: Optional[str] = None,
        item_number: Optional[int] = None,
        target_language: Optional[str] = None,
    ) -> ContentUpdateRequest:
        """Generate updated fields for one target section while preserving everything else."""
        effective_lang = target_language or package.language
        updated_payload = copy.deepcopy(package.format_payload)
        fmt = package.content_format

        system_instruction = self._build_system_instruction(
            business=business,
            channel=channel,
            language=effective_lang,
        )
        base_context = {
            "business_id": business.business_id,
            "company_name": business.company_name,
            "platform": package.platform,
            "content_format": fmt,
            "topic": package.topic,
            "objective": package.objective or "Not specified",
            "target_language": effective_lang,
            "user_instruction": instruction or "Make this section sharper, clearer, and more engaging.",
        }

        result: Optional[ContentUpdateRequest] = None
        if section == "hook":
            result = self._regen_hook(
                package=package,
                updated_payload=updated_payload,
                system_instruction=system_instruction,
                base_context=base_context,
            )
        elif section == "cta":
            result = self._regen_cta(
                package=package,
                updated_payload=updated_payload,
                system_instruction=system_instruction,
                base_context=base_context,
            )
        elif section == "caption_or_description":
            result = self._regen_caption(
                package=package,
                updated_payload=updated_payload,
                system_instruction=system_instruction,
                base_context=base_context,
            )
        elif section == "thumbnail_concept":
            result = self._regen_thumbnail(
                package=package,
                updated_payload=updated_payload,
                system_instruction=system_instruction,
                base_context=base_context,
            )
        elif section == "youtube_title_options":
            result = self._regen_youtube_titles(
                package=package,
                updated_payload=updated_payload,
                system_instruction=system_instruction,
                base_context=base_context,
            )
        elif section == "scene_or_item":
            result = self._regen_item(
                package=package,
                updated_payload=updated_payload,
                system_instruction=system_instruction,
                base_context=base_context,
                item_number=item_number or 1,
            )
        else:
            raise ValidationRoutingError(
                f"Unsupported regeneration section '{section}'.",
                error_code="invalid_regeneration_target",
                status_code=400,
            )

        self._validate_regenerated_section_language(
            effective_lang=effective_lang,
            section=section,
            result=result,
            company_name=business.company_name,
        )
        return result

    def _validate_regenerated_section_language(
        self,
        *,
        effective_lang: str,
        section: str,
        result: ContentUpdateRequest,
        company_name: str,
    ) -> None:
        if effective_lang not in ("Hindi", "Hinglish"):
            return
        fields_to_check: Dict[str, Any] = {}
        if result.hook is not None:
            fields_to_check["hook"] = result.hook
        if result.cta is not None:
            fields_to_check["cta"] = result.cta
        if result.caption_or_description is not None:
            fields_to_check["caption_or_description"] = result.caption_or_description
        if result.thumbnail_concept is not None and section == "thumbnail_concept":
            fields_to_check["thumbnail_text"] = result.thumbnail_concept
        if not fields_to_check and result.format_payload is not None:
            fields_to_check["format_payload"] = result.format_payload
        if not fields_to_check:
            return
        res = self._language_adapter.validate_nested_content(
            language=effective_lang,
            company_name=company_name,
            content_fields=fields_to_check,
        )
        if effective_lang == "Hindi" and res.missing_devanagari_paths:
            raise ExternalServiceError(
                service="gemini",
                message=(
                    f"Regenerated '{section}' for Hindi did not contain Devanagari script: "
                    f"{', '.join(res.missing_devanagari_paths[:4])}."
                ),
                error_code="gemini_language_mismatch",
                status_code=502,
                retryable=True,
            )
        if effective_lang == "Hinglish" and res.mixed_language_paths:
            raise ExternalServiceError(
                service="gemini",
                message=(
                    f"Regenerated '{section}' for Hinglish contained Devanagari script instead of Roman-alphabet Hinglish: "
                    f"{', '.join(res.mixed_language_paths[:4])}."
                ),
                error_code="gemini_language_mismatch",
                status_code=502,
                retryable=True,
            )

    def _build_system_instruction(
        self,
        *,
        business: BusinessProfileSchema,
        channel: ChannelProfileSchema,
        language: str,
    ) -> str:
        lang_rules = self._language_adapter.build_instructions(
            language=language,
            business=business,
        )
        domain_rules = build_domain_guardrail_instructions(business)
        return (
            f"You are revising ONE specific section of a {channel.platform} content package "
            f"for '{business.company_name}' ({channel.channel_id}).\n"
            "Do not invent prices, RERA approvals, credentials, testimonials, or unverified company claims.\n"
            f"{lang_rules}\n{domain_rules}"
        )

    def _regen_hook(
        self,
        *,
        package: ContentPackageResponse,
        updated_payload: Dict[str, Any],
        system_instruction: str,
        base_context: Dict[str, Any],
    ) -> ContentUpdateRequest:
        ctx = {**base_context, "section": "hook", "current_hook": package.hook}
        prompt = (
            "Rewrite ONLY the opening hook/cover headline for stronger attention while staying truthful and domain-safe:\n\n"
            f"{json.dumps(ctx, ensure_ascii=False, indent=2)}"
        )
        res = self._gemini.generate_structured(
            prompt,
            response_model=_RegenTextOutput,
            system_instruction=system_instruction,
            temperature=0.4,
        )
        new_hook = res.text.strip()
        fmt = package.content_format
        if fmt in ("Reels", "Long-form videos"):
            updated_payload["hook"] = new_hook
        elif fmt == "Carousel posts":
            updated_payload["cover_headline"] = new_hook
        elif fmt == "Static posts":
            updated_payload["headline"] = new_hook
        elif fmt == "YouTube Shorts":
            updated_payload["short_hook"] = new_hook
        elif fmt == "Stories" and updated_payload.get("frames"):
            updated_payload["frames"][0]["text_overlay"] = new_hook
        elif fmt == "Community posts":
            updated_payload["engagement_question"] = new_hook

        validate_format_payload(package.platform, fmt, updated_payload)
        return ContentUpdateRequest(hook=new_hook, format_payload=updated_payload)

    def _regen_cta(
        self,
        *,
        package: ContentPackageResponse,
        updated_payload: Dict[str, Any],
        system_instruction: str,
        base_context: Dict[str, Any],
    ) -> ContentUpdateRequest:
        ctx = {**base_context, "section": "cta", "current_cta": package.cta}
        prompt = (
            "Improve ONLY the closing Call To Action (CTA) so it aligns with the topic and avoids guaranteed claims:\n\n"
            f"{json.dumps(ctx, ensure_ascii=False, indent=2)}"
        )
        res = self._gemini.generate_structured(
            prompt,
            response_model=_RegenTextOutput,
            system_instruction=system_instruction,
            temperature=0.35,
        )
        new_cta = res.text.strip()
        updated_payload["cta"] = new_cta
        validate_format_payload(package.platform, package.content_format, updated_payload)
        return ContentUpdateRequest(cta=new_cta, format_payload=updated_payload)

    def _regen_caption(
        self,
        *,
        package: ContentPackageResponse,
        updated_payload: Dict[str, Any],
        system_instruction: str,
        base_context: Dict[str, Any],
    ) -> ContentUpdateRequest:
        ctx = {
            **base_context,
            "section": "caption_or_description",
            "current_caption": package.caption_or_description,
            "hook": package.hook,
        }
        prompt = (
            "Rewrite ONLY the caption/description (or community post body) for clarity, natural phrasing, and compliance:\n\n"
            f"{json.dumps(ctx, ensure_ascii=False, indent=2)}"
        )
        res = self._gemini.generate_structured(
            prompt,
            response_model=_RegenTextOutput,
            system_instruction=system_instruction,
            temperature=0.35,
        )
        new_caption = res.text.strip()
        fmt = package.content_format
        update_kwargs: Dict[str, Any] = {"caption_or_description": new_caption}
        if fmt in ("Reels", "Carousel posts", "Static posts"):
            updated_payload["caption"] = new_caption
            update_kwargs["format_payload"] = updated_payload
        elif fmt == "Long-form videos":
            updated_payload["description"] = new_caption
            update_kwargs["format_payload"] = updated_payload
        elif fmt == "YouTube Shorts":
            updated_payload["caption_or_description"] = new_caption
            update_kwargs["format_payload"] = updated_payload
        elif fmt == "Community posts":
            updated_payload["post_text"] = new_caption
            update_kwargs["format_payload"] = updated_payload
        else:
            updated_payload["interactive_engagement_idea"] = new_caption
            update_kwargs["format_payload"] = updated_payload

        validate_format_payload(package.platform, fmt, updated_payload)
        return ContentUpdateRequest(**update_kwargs)

    def _regen_thumbnail(
        self,
        *,
        package: ContentPackageResponse,
        updated_payload: Dict[str, Any],
        system_instruction: str,
        base_context: Dict[str, Any],
    ) -> ContentUpdateRequest:
        ctx = {
            **base_context,
            "section": "thumbnail_concept",
            "current_thumbnail_concept": package.thumbnail_concept or "",
        }
        prompt = (
            "Regenerate ONLY the visual thumbnail concept and short overlay text:\n\n"
            f"{json.dumps(ctx, ensure_ascii=False, indent=2)}"
        )
        res = self._gemini.generate_structured(
            prompt,
            response_model=_RegenThumbnailOutput,
            system_instruction=system_instruction,
            temperature=0.4,
        )
        concept = res.thumbnail_concept.strip()
        thumb_summary = concept
        if package.content_format in ("Long-form videos", "YouTube Shorts"):
            updated_payload["thumbnail_concept"] = concept
            if package.content_format == "Long-form videos" and res.thumbnail_text:
                updated_payload["thumbnail_text"] = res.thumbnail_text.strip()
                thumb_summary = f"{concept} (Thumbnail text: {updated_payload['thumbnail_text']})"
            validate_format_payload(package.platform, package.content_format, updated_payload)
            return ContentUpdateRequest(
                thumbnail_concept=thumb_summary,
                format_payload=updated_payload,
            )
        return ContentUpdateRequest(thumbnail_concept=concept)

    def _regen_youtube_titles(
        self,
        *,
        package: ContentPackageResponse,
        updated_payload: Dict[str, Any],
        system_instruction: str,
        base_context: Dict[str, Any],
    ) -> ContentUpdateRequest:
        if package.content_format != "Long-form videos":
            raise ValidationRoutingError(
                f"Section 'youtube_title_options' is only supported for 'Long-form videos', not '{package.content_format}'.",
                error_code="invalid_regeneration_target",
                status_code=400,
            )
        existing_titles: List[str] = list(updated_payload.get("title_options") or [])
        ctx = {
            **base_context,
            "section": "youtube_title_options",
            "existing_titles": existing_titles,
        }
        prompt = (
            "Generate a fresh, non-repetitive YouTube video title option aligned with the topic (do not repeat existing_titles):\n\n"
            f"{json.dumps(ctx, ensure_ascii=False, indent=2)}"
        )
        res = self._gemini.generate_structured(
            prompt,
            response_model=_RegenTitlesOutput,
            system_instruction=system_instruction,
            temperature=0.45,
        )
        new_title = res.new_title_option.strip()
        if new_title not in existing_titles:
            existing_titles.append(new_title)
        updated_payload["title_options"] = existing_titles
        if res.recommended_title and res.recommended_title.strip():
            updated_payload["recommended_title"] = res.recommended_title.strip()
        validate_format_payload(package.platform, package.content_format, updated_payload)
        return ContentUpdateRequest(format_payload=updated_payload)

    def _regen_item(
        self,
        *,
        package: ContentPackageResponse,
        updated_payload: Dict[str, Any],
        system_instruction: str,
        base_context: Dict[str, Any],
        item_number: int,
    ) -> ContentUpdateRequest:
        fmt = package.content_format
        spec_map: Dict[str, Tuple[str, Any, str]] = {
            "Reels": ("scenes", InstagramReelScene, "scene_number"),
            "Carousel posts": ("slides", InstagramCarouselSlide, "slide_number"),
            "Stories": ("frames", InstagramStoryFrame, "frame_number"),
            "YouTube Shorts": ("scenes", YouTubeShortScene, "scene_number"),
            "Long-form videos": ("structured_script", YouTubeScriptSection, ""),
        }
        if fmt not in spec_map:
            raise ValidationRoutingError(
                f"Format '{fmt}' does not contain numbered scenes, slides, or script sections.",
                error_code="invalid_regeneration_target",
                status_code=400,
            )

        list_key, item_model, number_field = spec_map[fmt]
        items = list(updated_payload.get(list_key) or [])
        idx = item_number - 1
        if idx < 0 or idx >= len(items):
            raise ValidationRoutingError(
                f"Requested item_number={item_number} is out of range (1..{len(items)}).",
                error_code="invalid_regeneration_target",
                status_code=400,
            )

        current_item = items[idx]
        ctx = {
            **base_context,
            "section": f"{list_key}[{idx}]",
            "item_number": item_number,
            "current_item": current_item,
            "surrounding_items": items,
        }
        prompt = (
            f"Improve ONLY item #{item_number} in `{list_key}` cleanly matching the exact schema while keeping continuity with surrounding items:\n\n"
            f"{json.dumps(ctx, ensure_ascii=False, indent=2)}"
        )
        regenerated_item = self._gemini.generate_structured(
            prompt,
            response_model=item_model,
            system_instruction=system_instruction,
            temperature=0.35,
        )
        item_dict = regenerated_item.model_dump()
        if number_field:
            item_dict[number_field] = item_number
        items[idx] = item_dict
        updated_payload[list_key] = items

        validate_format_payload(package.platform, fmt, updated_payload)
        new_main_body = self._rebuild_main_body(fmt, updated_payload, package.main_body)
        return ContentUpdateRequest(main_body=new_main_body, format_payload=updated_payload)

    @staticmethod
    def _rebuild_main_body(fmt: str, payload: Dict[str, Any], fallback: str) -> str:
        if fmt == "Reels":
            return "\n".join(
                f"Scene {s['scene_number']}: [VO] {s['voiceover']} | [On-Screen] {s['on_screen_text']} | [Visual] {s['visual_direction']}"
                for s in payload.get("scenes", [])
            )
        if fmt == "Carousel posts":
            return "\n".join(
                f"Slide {s['slide_number']} ({s['headline']}): {s['body_text']}"
                for s in payload.get("slides", [])
            )
        if fmt == "Stories":
            return "\n".join(
                f"Frame {f['frame_number']}: {f['text_overlay']} | [Visual] {f['visual_direction']}"
                + (f" | [Sticker/Poll] {f['sticker_or_poll_idea']}" if f.get("sticker_or_poll_idea") else "")
                for f in payload.get("frames", [])
            )
        if fmt == "YouTube Shorts":
            return "\n".join(
                f"Scene {s['scene_number']}: [VO] {s['spoken_line']} | [On-Screen] {s['on_screen_text']} | [Visual] {s['visual_direction']}"
                for s in payload.get("scenes", [])
            )
        if fmt == "Long-form videos":
            return "\n\n".join(
                f"[{sec['section']}]\nVoiceover: {sec['spoken_script']}\nVisual/B-roll: {sec['b_roll_or_visual_note']}"
                + (f"\nOn-screen text: {sec['on_screen_text']}" if sec.get("on_screen_text") else "")
                for sec in payload.get("structured_script", [])
            )
        return fallback
