"""Spacious, non-technical storyboard, slide-deck, and script previews with one-click copy."""

import html
from typing import Any, Dict, List

import streamlit as st

from components.badges import approval_badge_html, pill_html, qc_badge_html, render_html


def _copy_block(label: str, text: str) -> None:
    """Render a clean one-click copyable text block using Streamlit's native copy icon."""
    if not text:
        return
    st.caption(label)
    st.code(text, language=None)


def _render_instagram_reels(payload: Dict[str, Any]) -> None:
    st.markdown("#### 🎬 Reels Storyboard")
    hook = str(payload.get("hook") or "")
    render_html(
        f'<div class="scene-card"><div class="scene-label">Opening Hook (First 3 Seconds)</div>'
        f'<div style="font-size:1.12rem;font-weight:700;color:#111111;">{html.escape(hook)}</div></div>'
    )

    scenes: List[Dict[str, Any]] = payload.get("scenes") or []
    for idx in range(0, len(scenes), 2):
        cols = st.columns(2)
        for offset in range(2):
            if idx + offset >= len(scenes):
                continue
            scene = scenes[idx + offset]
            dur = scene.get("duration_seconds")
            dur_txt = f" · {dur}s" if dur else ""
            with cols[offset]:
                render_html(
                    f"""
                    <div class="scene-card">
                        <div class="scene-label">Scene {html.escape(str(scene.get('scene_number', '?')))} {html.escape(dur_txt)}</div>
                        <div style="margin-bottom:0.45rem;color:#111111;"><strong>What to Say (Spoken Script):</strong> {html.escape(str(scene.get('voiceover', '')))}</div>
                        <div style="margin-bottom:0.45rem;color:#111111;"><strong>Text Shown on Screen:</strong> <span class="pill pill-brand">{html.escape(str(scene.get('on_screen_text', '')))}</span></div>
                        <div style="font-size:0.94rem;color:#27272A;"><strong>Visual / Camera Idea:</strong> {html.escape(str(scene.get('visual_direction', '')))}</div>
                    </div>
                    """
                )

    with st.expander("📋 Copy Spoken Script, Hook & Caption"):
        _copy_block("Opening Hook", hook)
        full_vo = "\n".join(
            f"Scene {s.get('scene_number')}: {s.get('voiceover', '')}" for s in scenes
        )
        _copy_block("What to Say (Full Spoken Script)", full_vo)
        _copy_block("Caption", str(payload.get("caption") or ""))
        _copy_block("Hashtags", " ".join(payload.get("hashtags") or []))


def _render_instagram_carousel(payload: Dict[str, Any]) -> None:
    st.markdown("#### 🗂 Carousel Slide Deck")
    cover = str(payload.get("cover_headline") or "")
    render_html(
        f'<div class="scene-card"><div class="scene-label">Cover Slide Headline</div>'
        f'<div style="font-size:1.12rem;font-weight:700;color:#111111;">{html.escape(cover)}</div></div>'
    )

    slides: List[Dict[str, Any]] = payload.get("slides") or []
    for idx in range(0, len(slides), 2):
        cols = st.columns(2)
        for offset in range(2):
            if idx + offset >= len(slides):
                continue
            slide = slides[idx + offset]
            s_num = slide.get("slide_number", idx + offset + 1)
            s_head = str(slide.get("headline", ""))
            s_body = str(slide.get("body_text", ""))
            s_vis = str(slide.get("visual_direction", ""))
            slide_copy_txt = f"Slide {s_num}: {s_head}\n{s_body}".strip()
            with cols[offset]:
                render_html(
                    f"""
                    <div class="scene-card">
                        <div class="scene-label">Slide {html.escape(str(s_num))}</div>
                        <div style="font-size:1.04rem;font-weight:700;margin-bottom:0.35rem;color:#111111;">{html.escape(s_head)}</div>
                        <div style="margin-bottom:0.45rem;color:#111111;">{html.escape(s_body)}</div>
                        <div style="font-size:0.92rem;color:#27272A;"><strong>Visual / Camera Idea:</strong> {html.escape(s_vis)}</div>
                    </div>
                    """
                )
                _copy_block(f"Copy Slide {s_num}", slide_copy_txt)

    with st.expander("📋 Copy All Slides & Caption", expanded=False):
        _copy_block("Cover Slide Headline", cover)
        slides_txt = "\n\n".join(
            f"Slide {s.get('slide_number')} — {s.get('headline', '')}\n{s.get('body_text', '')}"
            for s in slides
        )
        _copy_block("All Slides Text", slides_txt)
        _copy_block("Caption", str(payload.get("caption") or ""))


def _render_instagram_stories(payload: Dict[str, Any]) -> None:
    st.markdown("#### 📱 Story Sequence")
    frames = payload.get("frames") or []
    cols = st.columns(min(3, max(1, len(frames))))
    for idx, frame in enumerate(frames):
        with cols[idx % len(cols)]:
            sticker = frame.get("sticker_or_poll_idea") or "None"
            render_html(
                f"""
                <div class="scene-card">
                    <div class="scene-label">Frame {html.escape(str(frame.get('frame_number', '?')))}</div>
                    <div style="font-weight:700;color:#111111;margin-bottom:0.45rem;"><strong>Text Shown on Screen:</strong> {html.escape(str(frame.get('text_overlay', '')))}</div>
                    <div style="font-size:0.92rem;color:#27272A;margin-bottom:0.35rem;"><strong>Visual / Camera Idea:</strong> {html.escape(str(frame.get('visual_direction', '')))}</div>
                    <div style="font-size:0.88rem;"><span class="pill pill-blue">{html.escape(str(sticker))}</span></div>
                </div>
                """
            )
    st.success(f"**Interactive Engagement Idea:** {payload.get('interactive_engagement_idea', '')}")
    with st.expander("📋 Copy Story Frames"):
        frames_txt = "\n\n".join(
            f"Frame {f.get('frame_number')}: {f.get('text_overlay', '')}"
            + (f"\nSticker/Poll: {f.get('sticker_or_poll_idea')}" if f.get("sticker_or_poll_idea") else "")
            for f in frames
        )
        _copy_block("Text Shown on Screen (All Frames)", frames_txt)
        _copy_block("Interactive Engagement Idea", str(payload.get("interactive_engagement_idea") or ""))


def _render_instagram_static(payload: Dict[str, Any]) -> None:
    st.markdown("#### 🖼 Static Post Creative")
    with st.container(border=True):
        st.markdown(f"##### {payload.get('headline', '')}")
        st.write(payload.get("post_copy", ""))
        st.caption(f"Visual / Design Idea: {payload.get('visual_composition', '')}")
    with st.expander("📋 Copy Post Headline & Text"):
        _copy_block("Headline + Main Text", f"{payload.get('headline', '')}\n\n{payload.get('post_copy', '')}")
        _copy_block("Caption", str(payload.get("caption") or ""))


def _render_youtube_long_form(payload: Dict[str, Any]) -> None:
    st.markdown("#### 🎥 YouTube Long-Form Video Plan")
    t_titles, t_chapters, t_script, t_seo, t_thumb = st.tabs(
        ["Titles & Hook", "Chapters", "Recording Script", "Description & Hashtags", "Thumbnail"]
    )

    with t_titles:
        if payload.get("recommended_title"):
            st.success(f"**Recommended Title:** {payload['recommended_title']}")
        titles = payload.get("title_options") or []
        if titles:
            st.markdown("**Title Options**")
            for idx, title in enumerate(titles, start=1):
                st.markdown(f"{idx}. {title}")
        _copy_block("Copy Recommended Title", str(payload.get("recommended_title") or (titles[0] if titles else "")))
        st.info(f"**Opening Hook (First 30 Seconds):** {payload.get('hook', '')}")
        _copy_block("Copy Opening Hook", str(payload.get("hook") or ""))

    with t_chapters:
        chapters = payload.get("chapters") or []
        for ch in chapters:
            pts = "".join(f"<li>{html.escape(str(pt))}</li>" for pt in (ch.get("key_points") or []))
            render_html(
                f"""
                <div class="scene-card">
                    <div class="scene-label">{html.escape(str(ch.get('timestamp_hint', '')))} · Chapter {html.escape(str(ch.get('chapter_number', '?')))}</div>
                    <div style="font-weight:700;font-size:1.05rem;color:#111111;margin-bottom:0.35rem;">{html.escape(str(ch.get('title', '')))}</div>
                    <ul style="margin:0;padding-left:1.2rem;color:#111111;">{pts}</ul>
                </div>
                """
            )

    with t_script:
        sections = payload.get("structured_script") or []
        for sec in sections:
            ost = sec.get("on_screen_text")
            ost_html = (
                f'<div style="margin-top:0.35rem;"><span class="pill pill-brand">Text Shown on Screen: {html.escape(str(ost))}</span></div>'
                if ost
                else ""
            )
            render_html(
                f"""
                <div class="scene-card">
                    <div class="scene-label">{html.escape(str(sec.get('section', 'Section')))}</div>
                    <div style="margin-bottom:0.45rem;color:#111111;"><strong>What to Say (Spoken Script):</strong> {html.escape(str(sec.get('spoken_script', '')))}</div>
                    <div style="font-size:0.94rem;color:#27272A;"><strong>Visual / Camera Idea:</strong> {html.escape(str(sec.get('b_roll_or_visual_note', '')))}</div>
                    {ost_html}
                </div>
                """
            )
        full_script = "\n\n".join(
            f"## {s.get('section', '')}\n{s.get('spoken_script', '')}" for s in sections
        )
        with st.expander("📋 Copy Complete Recording Script"):
            _copy_block("What to Say (Full Spoken Script)", full_script)

    with t_seo:
        _copy_block("Video Description", str(payload.get("description") or ""))
        _copy_block("Search Keywords", ", ".join(payload.get("keywords") or []))
        if payload.get("hashtags"):
            _copy_block("Hashtags", " ".join(payload.get("hashtags") or []))

    with t_thumb:
        with st.container(border=True):
            if payload.get("thumbnail_text"):
                st.markdown(f"**Thumbnail Headline Text:** `{payload['thumbnail_text']}`")
            st.write(payload.get("thumbnail_concept", ""))


def _render_youtube_shorts(payload: Dict[str, Any]) -> None:
    st.markdown("#### ⚡ YouTube Shorts Storyboard")
    hook_opts = payload.get("hook_options") or []
    if hook_opts:
        st.markdown("**Opening Hook Ideas**")
        for opt in hook_opts:
            st.markdown(f"- {opt}")
    st.info(f"**Best Opening Hook (First 3 Seconds):** {payload.get('short_hook', '')}")

    scenes = payload.get("scenes") or []
    for idx in range(0, len(scenes), 2):
        cols = st.columns(2)
        for offset in range(2):
            if idx + offset >= len(scenes):
                continue
            scene = scenes[idx + offset]
            dur = scene.get("duration_seconds")
            dur_txt = f" · {dur}s" if dur else ""
            with cols[offset]:
                render_html(
                    f"""
                    <div class="scene-card">
                        <div class="scene-label">Scene {html.escape(str(scene.get('scene_number', '?')))} {html.escape(dur_txt)}</div>
                        <div style="margin-bottom:0.45rem;color:#111111;"><strong>What to Say (Spoken Script):</strong> {html.escape(str(scene.get('spoken_line', '')))}</div>
                        <div style="margin-bottom:0.45rem;color:#111111;"><strong>Text Shown on Screen:</strong> <span class="pill pill-brand">{html.escape(str(scene.get('on_screen_text', '')))}</span></div>
                        <div style="font-size:0.94rem;color:#27272A;"><strong>Visual / Camera Idea:</strong> {html.escape(str(scene.get('visual_direction', '')))}</div>
                    </div>
                    """
                )
    with st.expander("📋 Copy Shorts Script, Description & Hashtags"):
        _copy_block("Opening Hook", str(payload.get("short_hook") or ""))
        _copy_block("Description", str(payload.get("caption_or_description") or ""))
        _copy_block("Hashtags", " ".join(payload.get("hashtags") or []))


def _render_youtube_community(payload: Dict[str, Any]) -> None:
    st.markdown("#### 💬 YouTube Community Post")
    with st.container(border=True):
        st.write(payload.get("post_text", ""))
        if payload.get("engagement_question"):
            st.info(f"**Question for Viewers:** {payload['engagement_question']}")
        if payload.get("poll_concept"):
            st.caption(f"Poll Idea: {payload['poll_concept']}")
        for opt in payload.get("poll_options") or []:
            st.markdown(f"- [ ] {opt}")
        if payload.get("visual_prompt"):
            st.caption(f"Visual / Image Idea: {payload['visual_prompt']}")
    with st.expander("📋 Copy Community Post"):
        _copy_block("Post Text", str(payload.get("post_text") or ""))
        if payload.get("engagement_question"):
            _copy_block("Question for Viewers", str(payload.get("engagement_question") or ""))
        if payload.get("poll_options"):
            _copy_block("Poll Options", "\n".join(str(o) for o in (payload.get("poll_options") or [])))


_FORMAT_RENDERERS = {
    "Reels": _render_instagram_reels,
    "Carousel posts": _render_instagram_carousel,
    "Stories": _render_instagram_stories,
    "Static posts": _render_instagram_static,
    "Long-form videos": _render_youtube_long_form,
    "YouTube Shorts": _render_youtube_shorts,
    "Community posts": _render_youtube_community,
}


def render_content_preview(package: Dict[str, Any], *, show_header: bool = True) -> None:
    """Render a clear, business-friendly, copy-ready preview for any of the 7 backend content formats."""
    if show_header:
        badges = [
            pill_html("pill-brand", str(package.get("content_format", ""))),
            pill_html("pill-blue", str(package.get("platform", "")).title()),
            pill_html("pill-neutral", str(package.get("language", ""))),
            pill_html("pill-neutral", f"v{package.get('version', 1)}"),
            qc_badge_html(str(package.get("qc_status", "NOT_RUN"))),
            approval_badge_html(str(package.get("approval_status", "draft"))),
        ]
        st.markdown(" ".join(badges), unsafe_allow_html=True)
        st.markdown(f"### {package.get('topic', 'Untitled Topic')}")
        if package.get("objective"):
            st.caption(f"Goal: {package['objective']}")

    fmt = str(package.get("content_format") or "")
    payload = package.get("format_payload") or {}
    renderer = _FORMAT_RENDERERS.get(fmt)
    if renderer is not None:
        renderer(payload)
    else:
        st.json(payload)

    with st.expander("📋 Copy Core Sections (Hook, Spoken Script / Body & Next Step)", expanded=False):
        _copy_block("Opening Hook", str(package.get("hook") or ""))
        _copy_block("What to Say / Main Body", str(package.get("main_body") or ""))
        _copy_block("What Viewers Should Do Next (Call to Action)", str(package.get("cta") or ""))

    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("**Caption & Hashtags**")
            st.write(package.get("caption_or_description", ""))
            st.markdown(f"**Call to Action:** {package.get('cta', '')}")
            tags = package.get("hashtags_or_keywords") or []
            if tags:
                st.markdown("**Hashtags & Keywords**")
                st.write(" ".join(f"`{t}`" for t in tags))
            with st.expander("Copy Caption, Call to Action & Hashtags"):
                _copy_block("Caption / Description", str(package.get("caption_or_description") or ""))
                _copy_block("Call to Action", str(package.get("cta") or ""))
                if tags:
                    _copy_block("Hashtags / Keywords", " ".join(str(t) for t in tags))

    with c2:
        with st.container(border=True):
            st.markdown("**Visual / Camera Ideas & Thumbnail**")
            visuals = package.get("visual_prompts") or []
            if visuals:
                for vp in visuals:
                    st.markdown(f"- {vp}")
            else:
                st.caption("No visual ideas specified.")
            if package.get("thumbnail_concept"):
                st.markdown(f"**Thumbnail Idea:** {package['thumbnail_concept']}")
            if visuals or package.get("thumbnail_concept"):
                with st.expander("Copy Visual Ideas & Thumbnail"):
                    if visuals:
                        _copy_block("Visual / Camera Ideas", "\n".join(str(v) for v in visuals))
                    if package.get("thumbnail_concept"):
                        _copy_block("Thumbnail Idea", str(package["thumbnail_concept"]))

    sources = package.get("source_references") or []
    claims = package.get("claims_requiring_verification") or []
    with st.expander(
        f"Web Sources ({len(sources)}) & Fact-Check Reminders ({len(claims)})",
        expanded=False,
    ):
        s_col, v_col = st.columns(2)
        with s_col:
            st.markdown("**Reference Articles Used**")
            if sources:
                for src in sources:
                    title = src.get("title") or src.get("url")
                    url = src.get("url") or ""
                    st.markdown(f"- [{title}]({url})")
                    if src.get("snippet"):
                        st.caption(src["snippet"][:200] + ("..." if len(src["snippet"]) > 200 else ""))
            else:
                st.info("Created directly from your prompt without external web articles.")
        with v_col:
            st.markdown("**Items to Verify Before Publishing**")
            if claims:
                for claim in claims:
                    st.warning(claim)
            else:
                st.caption("No extra verification items recorded.")

    with st.expander("Technical Metadata & Lineage IDs", expanded=False):
        st.caption(
            f"Package ID: `{package.get('id', '')}` · Brand: `{package.get('business_id', '')}` · "
            f"Channel: `{package.get('channel_id', '')}`"
        )
        lineage_parts = []
        if package.get("campaign_id"):
            lineage_parts.append(f"Campaign: `{package['campaign_id']}`")
        if package.get("research_id"):
            lineage_parts.append(f"Research: `{package['research_id']}`")
        if package.get("strategy_id"):
            lineage_parts.append(f"Strategy: `{package['strategy_id']}`")
        if lineage_parts:
            st.caption(" · ".join(lineage_parts))
