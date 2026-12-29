"""Create Content: Full-width Top-to-Bottom Studio Workflow and Output Generation Screen."""

import html
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import (
    approval_badge_html,
    brutal_card,
    pill_html,
    qc_badge_html,
    render_api_error,
    render_html,
)
from components.content_preview import render_content_preview
from components.research_strategy_panel import (
    render_research_findings_card,
    render_strategy_preview_card,
)
from state import get_channels_for_business, navigate_to

_FORMAT_DELIVERABLES: Dict[str, str] = {
    "Reels": "1. Opening Hook (First 3 Seconds) • 2. Scene-by-Scene Spoken Script • 3. On-Screen Text & Visuals • 4. Caption & Hashtags",
    "Carousel posts": "1. Eye-Catching Cover Slide • 2. Slide-by-Slide Teaching Points • 3. Visual Layout Ideas • 4. Caption & Next Step",
    "Stories": "1. Sequenced Story Frames • 2. Quick Interactive Poll / Sticker • 3. Visual Ideas • 4. Direct Reply Call to Action",
    "Static posts": "1. Bold Post Headline • 2. Main Educational Message • 3. Visual Design Idea • 4. Caption & Hashtags",
    "Long-form videos": "1. 3 Title Options & Hook • 2. Timestamped Video Chapters • 3. Full Spoken Script & Camera Notes • 4. Description, Tags & Thumbnail Idea",
    "YouTube Shorts": "1. Opening Hook (First 3 Seconds) • 2. Scene-by-Scene Spoken Script • 3. On-Screen Text & Visuals • 4. Video Title, Description & Hashtags",
    "Community posts": "1. Concise Feed Post • 2. Audience Question • 3. Voting Poll Options • 4. Call to Action",
}

_FORMAT_GUIDANCE: Dict[str, List[str]] = {
    "Reels": [
        "Scroll-stopping opening line for the first 3 seconds",
        "Scene-by-scene spoken script, on-screen text, and camera ideas",
        "Ready-to-post caption, next step, and hashtags",
    ],
    "Carousel posts": [
        "Bold cover slide headline to catch attention",
        "Clear, step-by-step teaching slides with visual suggestions",
        "Supporting caption, call to action, and hashtags",
    ],
    "Stories": [
        "Easy-to-follow multi-frame Story sequence",
        "Interactive poll or question sticker for viewer replies",
        "Clear next-step call to action",
    ],
    "Static posts": [
        "Crisp headline and readable post body",
        "Visual composition note, caption, and hashtags",
    ],
    "Long-form videos": [
        "3 video title options + recommended title & opening hook",
        "Timestamped chapters + full recording script with camera/B-roll cues",
        "Video description, search keywords, and thumbnail concept",
    ],
    "YouTube Shorts": [
        "Multiple hook options + best first-3-seconds opener",
        "Quick vertical scenes with spoken lines, on-screen text & visual ideas",
        "Shorts description, hashtags, and search keywords",
    ],
    "Community posts": [
        "Short engaging feed post with a conversation question",
        "Optional voting poll options and visual prompt",
    ],
}

_QUICK_TOPIC_IDEAS: Dict[str, List[str]] = {
    "real_estate": [
        "5 RERA checks before booking a flat in India",
        "Carpet area vs built-up area explained for homebuyers",
        "3 title-deed documents to verify before paying token",
    ],
    "numerology": [
        "Traditional meaning of Birth Number (Mulank) in numerology",
        "Life Path Numbers 1 to 9: traditional symbolic overview",
        "What to expect in a beginner numerology workshop",
    ],
}

_MODE_OPTIONS = [
    "Standalone (No Research)",
    "Research-Backed",
    "Research + Strategy-Backed",
]

_MODE_EXPLANATIONS: Dict[str, str] = {
    "Standalone (No Research)": (
        "**Quick Draft:** Writes directly from your prompt and brand safety rules — ideal for fast educational ideas."
    ),
    "Research-Backed": (
        "**Web-Grounded:** Searches trusted web articles first and cites real sources alongside your script."
    ),
    "Research + Strategy-Backed": (
        "**Full Studio Plan:** Combines live web research with a clear Viewer & Title Strategy before writing your final script."
    ),
}

_TEMPLATE_MODE_TO_UI: Dict[str, str] = {
    "Standalone": "Standalone (No Research)",
    "Standalone (No Research)": "Standalone (No Research)",
    "Research-Backed": "Research-Backed",
    "Research + Strategy-Backed": "Research + Strategy-Backed",
}


def _render_brand_identity_banner(selected_biz: Dict[str, Any]) -> None:
    bid = str(selected_biz.get("business_id", ""))
    is_re = bid == "real_estate"
    banner_cls = (
        "brand-identity-banner brand-identity-re"
        if is_re
        else "brand-identity-banner brand-identity-num"
    )
    accent_pill = pill_html(
        "pill-blue" if is_re else "pill-warning",
        "Real Estate" if is_re else "Numerology & Astro",
    )
    langs = ", ".join(selected_biz.get("supported_languages") or [])
    render_html(
        f"""
        <div class="{banner_cls}">
            <div>
                <div style="font-family:'Space Grotesk',sans-serif;font-size:0.82rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#111111;margin-bottom:0.2rem;">
                    Active Brand Workspace · Isolated Pipeline
                </div>
                <div style="font-family:'Space Grotesk',sans-serif;font-size:1.18rem;font-weight:700;color:#111111;">
                    {html.escape(str(selected_biz.get("company_name", bid)))}
                </div>
                <div style="font-size:0.95rem;font-weight:600;color:#27272A;margin-top:0.2rem;">
                    Market: {html.escape(str(selected_biz.get("target_market", "Pan India")))} · Languages: {html.escape(langs)}
                </div>
            </div>
            <div style="display:flex;gap:0.45rem;flex-wrap:wrap;align-items:center;">
                {accent_pill}
            </div>
        </div>
        """
    )


def _render_topic_validation_feedback(
    verdict: Dict[str, Any],
    *,
    selected_biz_id: str,
) -> tuple[bool, bool, str]:
    """Render topic validation verdict & return (ack_warning, override_auth, override_reason)."""
    classification = str(verdict.get("classification", "relevant"))
    reason = str(verdict.get("reason") or "")
    alternatives: List[str] = list(verdict.get("suggested_alternatives") or [])
    is_mismatch = bool(verdict.get("is_cross_business_mismatch"))
    other_biz = verdict.get("detected_other_business_id")

    if classification == "relevant":
        st.success(f"Great fit for this brand: {reason}")
        return True, False, ""

    if classification == "ambiguous":
        st.warning(f"**Broad / Ambiguous Topic Warning:** {reason}")
        if alternatives:
            st.caption("Suggested brand-focused alternatives you could use:")
            for alt in alternatives[:3]:
                st.markdown(f"- `{alt}`")
        ack_warning = st.checkbox(
            "I reviewed this note and still want to use my original topic.",
            key="gen_ack_warning",
        )
        return ack_warning, False, ""

    prefix = (
        f"Cross-Business Mismatch (fits `{other_biz}`): "
        if is_mismatch and other_biz
        else "Off-Topic Blocked: "
    )
    st.error(f"**{prefix}**{reason}")
    if alternatives:
        st.markdown("**Relevant topic ideas for this brand:**")
        for alt in alternatives[:3]:
            st.markdown(f"- `{alt}`")
    override_auth = False
    override_reason = ""
    with st.expander("Authorized Override (For Approved Special Topics)", expanded=False):
        override_auth = st.checkbox(
            "Allow this topic with an explicit override note",
            key="gen_override_auth",
        )
        if override_auth:
            override_reason = st.text_input(
                "Reason for allowing this topic (required)",
                placeholder="e.g., Approved crossover educational video",
                key="gen_override_reason",
            ).strip()
    return False, override_auth, override_reason


def render_generate_content(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    channels: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]],
) -> None:
    if not businesses:
        st.warning("No businesses loaded from backend. Check Settings to verify API connectivity.")
        return

    biz_ids = [b["business_id"] for b in businesses]
    biz_map = {b["business_id"]: b for b in businesses}
    default_biz_idx = (
        biz_ids.index(active_business["business_id"])
        if active_business and active_business["business_id"] in biz_ids
        else 0
    )

    if "gen_topic_input" not in st.session_state:
        prefill = st.session_state.get("gen_topic_prefill")
        st.session_state["gen_topic_input"] = str(prefill) if prefill else ""

    if st.session_state.pop("gen_save_template_reset", False):
        st.session_state["gen_save_template_name"] = ""

    applied_msg = st.session_state.pop("gen_template_applied_msg", None)
    if applied_msg:
        st.success(applied_msg)
    saved_tpl_msg = st.session_state.pop("gen_template_saved_msg", None)
    if saved_tpl_msg:
        st.success(saved_tpl_msg)

    brutal_card(
        title="✦ Create Content Studio",
        subtitle="Pick your brand, channel, format & topic to generate a ready-to-post script in English, Hindi, or Hinglish.",
        accent_color="yellow",
    )

    # ------------------------------------------------------------------
    # QUICK START — SAVED TEMPLATES (1-Click Auto-Fill)
    # ------------------------------------------------------------------
    preview_biz_id = st.session_state.get("gen_business_select")
    if preview_biz_id not in biz_ids:
        preview_biz_id = biz_ids[default_biz_idx]

    try:
        brand_templates = client.list_templates(business_id=preview_biz_id)
    except ApiError:
        brand_templates = []

    with st.expander("⚡ Quick Start from a Saved Template (Optional)", expanded=False):
        st.caption(
            f"Auto-fill channel, format, topic, and style for {biz_map[preview_biz_id]['company_name']} in 1 click."
        )
        if brand_templates:
            tpl_ids = [t["id"] for t in brand_templates]
            tpl_map = {t["id"]: t for t in brand_templates}
            tpl_col, apply_col = st.columns([3.5, 1.2], gap="medium")
            with tpl_col:
                selected_tpl_id = st.selectbox(
                    "Saved Templates",
                    options=tpl_ids,
                    format_func=lambda tid: (
                        f"{tpl_map[tid]['name']} — {tpl_map[tid].get('content_format', '')} ({tpl_map[tid].get('language', '')})"
                    ),
                    key="gen_template_select",
                    label_visibility="collapsed",
                )
            with apply_col:
                apply_tpl_clicked = st.button(
                    "Apply Template",
                    use_container_width=True,
                    key="gen_apply_template_btn",
                )

            if apply_tpl_clicked and selected_tpl_id in tpl_map:
                tpl = tpl_map[selected_tpl_id]
                tpl_ch_id = str(tpl.get("channel_id") or "")
                preview_channels = get_channels_for_business(channels, preview_biz_id)
                preview_ch_map = {c["channel_id"]: c for c in preview_channels}
                if tpl_ch_id in preview_ch_map:
                    st.session_state["gen_channel_select"] = tpl_ch_id
                    target_ch = preview_ch_map[tpl_ch_id]
                    tpl_fmt = str(tpl.get("content_format") or "")
                    if tpl_fmt in (target_ch.get("content_formats") or []):
                        st.session_state["gen_format_select"] = tpl_fmt
                    tpl_lang = str(tpl.get("language") or "")
                    if tpl_lang in (target_ch.get("supported_languages") or []):
                        st.session_state["gen_language_select"] = tpl_lang

                st.session_state["gen_topic_input"] = str(tpl.get("topic_prompt") or "")
                st.session_state["gen_objective_input"] = str(tpl.get("objective") or "")
                st.session_state["gen_audience_input"] = str(tpl.get("target_audience") or "")
                st.session_state["gen_tone_input"] = str(tpl.get("tone_style") or "")
                st.session_state["gen_creation_mode"] = _TEMPLATE_MODE_TO_UI.get(
                    str(tpl.get("creation_mode") or "Standalone"),
                    "Standalone (No Research)",
                )
                st.session_state.pop("last_topic_validation", None)
                st.session_state["gen_template_applied_msg"] = (
                    f"Applied template '{tpl.get('name', '')}' — review steps below or generate right away."
                )
                st.rerun()
        else:
            st.caption("No saved templates found for this brand yet — save any setup below in Step 5.")

    # ------------------------------------------------------------------
    # TOP FLOW — STEPS 1 TO 6 (Clean, Numbered & Progressive)
    # ------------------------------------------------------------------

    # Card 1: Steps 1-4 (Brand, Channel, Format, Language)
    with st.container(border=True):
        render_html(
            """
            <div class="step-header-row">
                <div class="step-num-badge">1–4</div>
                <div>
                    <div class="step-header-title">Setup Brand, Channel, Format &amp; Language</div>
                    <div class="step-header-sub">Pick which brand you are writing for, where it goes, and what language viewers speak.</div>
                </div>
            </div>
            """
        )

        row_biz, row_ch = st.columns(2, gap="large")
        with row_biz:
            selected_biz_id = st.selectbox(
                "1. Business Brand",
                options=biz_ids,
                index=default_biz_idx,
                format_func=lambda bid: f"{biz_map[bid]['company_name']} ({bid})",
                key="gen_business_select",
            )
            if selected_biz_id != st.session_state.get("active_business_id"):
                st.session_state["active_business_id"] = selected_biz_id

        selected_biz = biz_map[selected_biz_id]
        biz_channels = get_channels_for_business(channels, selected_biz_id)
        if not biz_channels:
            st.error(f"No active channels found for '{selected_biz_id}'.")
            return

        ch_ids = [ch["channel_id"] for ch in biz_channels]
        ch_map = {ch["channel_id"]: ch for ch in biz_channels}

        with row_ch:
            selected_ch_id = st.selectbox(
                "2. Platform & Channel",
                options=ch_ids,
                format_func=lambda cid: f"{cid} ({ch_map[cid]['platform'].title()})",
                key="gen_channel_select",
            )

        selected_channel = ch_map[selected_ch_id]
        derived_platform = str(selected_channel.get("platform", "")).lower()

        _render_brand_identity_banner(selected_biz)

        c_fmt, c_lang = st.columns(2, gap="large")
        with c_fmt:
            selected_format = st.selectbox(
                "3. Content Format",
                options=list(selected_channel.get("content_formats") or []),
                key="gen_format_select",
            )
        with c_lang:
            raw_langs = list(selected_channel.get("supported_languages") or ["English", "Hindi"])
            lang_options = list(dict.fromkeys([*raw_langs, "Hinglish"]))
            selected_language = st.selectbox(
                "4. Language",
                options=lang_options,
                key="gen_language_select",
            )
            st.caption("Hinglish = Hindi written in English letters (e.g., 'Aaj hum dekhenge...')")

    # Card 2: Step 5 (Topic / Idea + Progressive Optional Settings)
    with st.container(border=True):
        render_html(
            """
            <div class="step-header-row">
                <div class="step-num-badge">5</div>
                <div>
                    <div class="step-header-title">Topic / Idea</div>
                    <div class="step-header-sub">Pick a starter topic card below or write your own idea in plain words.</div>
                </div>
            </div>
            """
        )

        quick_ideas = _QUICK_TOPIC_IDEAS.get(
            selected_biz_id,
            [
                "Educational checklist for first-time clients",
                "3 common mistakes beginners make in India",
                "Step-by-step introductory guide",
            ],
        )
        q_cols = st.columns(3, gap="medium")
        for idx, idea_text in enumerate(quick_ideas[:3]):
            with q_cols[idx]:
                render_html(
                    f"""
                    <div class="quick-idea-card">
                        <span class="quick-idea-tag">Quick Idea #{idx + 1}</span>
                        <div class="quick-idea-title">{html.escape(idea_text)}</div>
                        <div class="quick-idea-hint">Ready-to-customize brand topic</div>
                    </div>
                    """
                )
                if st.button(
                    "Use This Topic →",
                    key=f"gen_quick_idea_{idx}",
                    help=idea_text,
                    use_container_width=True,
                ):
                    st.session_state["gen_topic_input"] = idea_text
                    st.session_state.pop("last_topic_validation", None)

        topic = st.text_area(
            "Your Topic / Video or Post Idea",
            height=110,
            placeholder="e.g., 5 RERA legal checks every homebuyer should complete before paying a booking token",
            key="gen_topic_input",
        )

        ack_warning = True
        override_auth = False
        override_reason = ""

        with st.expander("🎛 Optional Details (Goal, Target Viewer, Style & Brand Fit Check)", expanded=False):
            val_col1, val_col2 = st.columns([1.2, 2.8], gap="medium")
            with val_col1:
                check_topic_clicked = st.button(
                    "Check Topic Fit",
                    use_container_width=True,
                    key="gen_validate_topic_btn",
                )
            with val_col2:
                st.caption("Confirms your topic aligns with your selected business before writing.")

            if check_topic_clicked:
                if not topic.strip():
                    st.warning("Enter a topic first to check brand fit.")
                else:
                    try:
                        with st.status("Checking brand & topic alignment...", expanded=True) as val_status:
                            st.write("1/2 Reviewing topic against brand guidelines...")
                            bar = st.progress(0.5)
                            verdict = client.validate_topic(
                                {
                                    "business_id": selected_biz_id,
                                    "channel_id": selected_ch_id,
                                    "language": selected_language,
                                    "topic": topic.strip(),
                                }
                            )
                            bar.progress(1.0)
                            val_status.update(
                                label=f"Topic check complete: {str(verdict.get('classification', '')).upper()}",
                                state="complete",
                                expanded=False,
                            )
                        st.session_state["last_topic_validation"] = verdict
                    except ApiError as exc:
                        render_api_error(exc, context="Topic validation failed")

            objective = st.text_input(
                "Goal of This Video / Post",
                placeholder="e.g., Educate buyers and generate genuine enquiries",
                key="gen_objective_input",
            )
            a_col, t_col = st.columns(2, gap="large")
            with a_col:
                target_audience = st.text_input(
                    "Who Is Watching? (Target Viewer)",
                    placeholder="e.g., First-time homebuyers in India",
                    key="gen_audience_input",
                )
            with t_col:
                tone_style = st.text_input(
                    "Speaking Style & Tone",
                    placeholder="e.g., Friendly, trustworthy expert",
                    key="gen_tone_input",
                )

        cached_verdict = st.session_state.get("last_topic_validation")
        if (
            isinstance(cached_verdict, dict)
            and cached_verdict.get("business_id") == selected_biz_id
            and cached_verdict.get("topic") == topic.strip()
        ):
            ack_warning, override_auth, override_reason = _render_topic_validation_feedback(
                cached_verdict,
                selected_biz_id=selected_biz_id,
            )

        with st.expander("💾 Save This Setup as a Reusable Template", expanded=False):
            st.caption(
                "Save your current channel, format, language, topic, viewer, and tone so you can reuse it in 1 click."
            )
            save_c1, save_c2 = st.columns([3.2, 1.2], gap="medium")
            with save_c1:
                save_tpl_name = st.text_input(
                    "Template Name",
                    placeholder="e.g., Pune RERA Checklist Reel",
                    key="gen_save_template_name",
                )
            with save_c2:
                render_html("<div style='height:1.72rem;'></div>")
                save_tpl_clicked = st.button(
                    "Save Template",
                    use_container_width=True,
                    key="gen_save_template_btn",
                )
            if save_tpl_clicked:
                clean_tpl_name = save_tpl_name.strip()
                clean_tpl_topic = topic.strip()
                if len(clean_tpl_name) < 2:
                    st.warning("Enter a short Template Name (at least 2 characters).")
                elif len(clean_tpl_topic) < 3:
                    st.warning("Enter your topic above before saving it as a template.")
                else:
                    ui_mode = str(
                        st.session_state.get("gen_creation_mode") or "Standalone (No Research)"
                    )
                    api_mode = "Standalone" if ui_mode.startswith("Standalone") else ui_mode
                    tpl_payload: Dict[str, Any] = {
                        "business_id": selected_biz_id,
                        "channel_id": selected_ch_id,
                        "content_format": selected_format,
                        "language": selected_language,
                        "name": clean_tpl_name,
                        "topic_prompt": clean_tpl_topic,
                        "creation_mode": api_mode,
                    }
                    if objective.strip():
                        tpl_payload["objective"] = objective.strip()
                    if target_audience.strip():
                        tpl_payload["target_audience"] = target_audience.strip()
                    if tone_style.strip():
                        tpl_payload["tone_style"] = tone_style.strip()
                    try:
                        created_tpl = client.create_template(tpl_payload)
                    except ApiError as exc:
                        render_api_error(exc, context="Could not save template")
                    else:
                        st.session_state["gen_template_saved_msg"] = (
                            f"Saved template '{created_tpl.get('name', clean_tpl_name)}' — ready in Quick Start above!"
                        )
                        st.session_state["gen_save_template_reset"] = True
                        st.rerun()

    # Card 3: Step 6 (Creation Mode & Optional Web Research)
    with st.container(border=True):
        render_html(
            """
            <div class="step-header-row">
                <div class="step-num-badge">6</div>
                <div>
                    <div class="step-header-title">Creation Mode</div>
                    <div class="step-header-sub">Write quickly from your prompt or ground your script in live web research &amp; strategy.</div>
                </div>
            </div>
            """
        )

        creation_mode = st.radio(
            "6. Creation Mode",
            options=_MODE_OPTIONS,
            index=0,
            horizontal=True,
            key="gen_creation_mode",
            label_visibility="collapsed",
        )
        st.caption(_MODE_EXPLANATIONS[creation_mode])

        selected_campaign_id: Optional[str] = None
        selected_research_id: Optional[str] = None
        selected_strategy_id: Optional[str] = None
        research_topic_mismatch = False
        _NEW_RESEARCH_LABEL = "— Run new research for current topic —"

        current_topic_norm = topic.strip().lower()
        prev_topic_norm = st.session_state.get("gen_last_synced_topic")
        if prev_topic_norm is not None and prev_topic_norm != current_topic_norm:
            st.session_state["gen_research_query_input"] = topic.strip()
            # Clear stale research/strategy selections when Step 5 topic changes
            st.session_state["selected_campaign_id_pref"] = None
            st.session_state["selected_research_id_pref"] = None
            st.session_state["gen_campaign_select"] = _NEW_RESEARCH_LABEL
            st.session_state.pop("gen_research_select", None)
            st.session_state.pop("gen_strategy_select", None)
        st.session_state["gen_last_synced_topic"] = current_topic_norm

        if creation_mode != "Standalone (No Research)":
            campaigns: List[Dict[str, Any]] = []
            try:
                campaigns = client.list_campaigns(
                    business_id=selected_biz_id,
                    channel_id=selected_ch_id,
                )
            except ApiError as exc:
                render_api_error(exc, context="Could not load saved research topics")

            has_matching_research = bool(current_topic_norm) and any(
                str(c.get("topic") or "").strip().lower() == current_topic_norm
                for c in campaigns
            )
            if "gen_research_query_input" not in st.session_state:
                st.session_state["gen_research_query_input"] = topic.strip()

            with st.expander("🔍 Search Web & Summarize Findings", expanded=not has_matching_research):
                st.caption(
                    "Finds recent web articles for your topic above and summarizes key points cleanly."
                )
                search_query = st.text_input(
                    "Search Query",
                    key="gen_research_query_input",
                    placeholder="Enter topic to search the web for...",
                )
                if st.button(
                    "Run Research for Current Topic",
                    use_container_width=True,
                    key="gen_run_research_btn",
                ):
                    effective_topic = (search_query or topic).strip()
                    if not effective_topic:
                        st.warning("Enter your topic in Step 5 before running web research.")
                    else:
                        res_payload: Dict[str, Any] = {
                            "business_id": selected_biz_id,
                            "channel_id": selected_ch_id,
                            "topic": effective_topic,
                            "language": selected_language,
                        }
                        if objective.strip():
                            res_payload["objective"] = objective.strip()
                        if override_auth and override_reason:
                            res_payload["topic_override_authorized"] = True
                            res_payload["topic_override_reason"] = override_reason
                        try:
                            with st.status("Searching Web & Summarizing Findings...", expanded=True) as res_status:
                                bar = st.progress(0.25)
                                st.write("1/2 Gathering helpful articles for your topic...")
                                bar.progress(0.6)
                                st.write("2/2 Summarizing key findings and safety notes...")
                                created_res = client.run_research(res_payload)
                                bar.progress(1.0)
                                res_status.update(
                                    label="Web research ready",
                                    state="complete",
                                    expanded=False,
                                )
                            st.session_state["active_research_preview"] = created_res
                            camp_id_created = created_res.get("campaign_id")
                            res_id_created = created_res.get("research_id")
                            st.session_state["selected_campaign_id_pref"] = camp_id_created
                            st.session_state["selected_research_id_pref"] = res_id_created
                            if camp_id_created:
                                st.session_state["gen_campaign_select"] = camp_id_created
                            if res_id_created:
                                st.session_state["gen_research_select"] = res_id_created
                            st.success("Research saved and ready below!")
                            st.rerun()
                        except ApiError as exc:
                            render_api_error(exc, context="Research run failed")

            campaign_options = [_NEW_RESEARCH_LABEL] + [c["id"] for c in campaigns]
            campaign_map = {c["id"]: c for c in campaigns}
            if st.session_state.get("gen_campaign_select") not in campaign_options:
                pref_camp = st.session_state.get("selected_campaign_id_pref")
                st.session_state["gen_campaign_select"] = (
                    pref_camp if pref_camp in campaign_options else _NEW_RESEARCH_LABEL
                )

            rc_col1, rc_col2 = st.columns([4.2, 1.3], gap="small")
            with rc_col1:
                selected_camp_choice = st.selectbox(
                    "Saved Topic Research",
                    options=campaign_options,
                    format_func=lambda cid: (
                        cid
                        if cid not in campaign_map
                        else f"{campaign_map[cid]['topic'][:65]} [{campaign_map[cid]['language']}]"
                    ),
                    key="gen_campaign_select",
                )
            selected_campaign_id = (
                None if selected_camp_choice == _NEW_RESEARCH_LABEL else selected_camp_choice
            )
            with rc_col2:
                st.markdown("<div style='height: 1.75rem;'></div>", unsafe_allow_html=True)
                if st.button(
                    "🗑 Delete Research",
                    disabled=selected_campaign_id is None,
                    use_container_width=True,
                    key="gen_delete_campaign_btn",
                ):
                    try:
                        client.delete_campaign(selected_campaign_id, selected_biz_id)
                        st.session_state["selected_campaign_id_pref"] = None
                        st.session_state["selected_research_id_pref"] = None
                        st.session_state["gen_campaign_select"] = _NEW_RESEARCH_LABEL
                        st.success("Deleted saved research run.")
                        st.rerun()
                    except ApiError as exc:
                        render_api_error(exc, context="Failed to delete saved research")

            if selected_campaign_id and current_topic_norm:
                selected_camp_topic = str(
                    campaign_map.get(selected_campaign_id, {}).get("topic") or ""
                ).strip().lower()
                if selected_camp_topic and selected_camp_topic != current_topic_norm:
                    research_topic_mismatch = True

            research_list: List[Dict[str, Any]] = []
            strategy_list: List[Dict[str, Any]] = []
            if selected_campaign_id:
                try:
                    camp_detail = client.get_campaign_detail(selected_campaign_id)
                    research_list = list(camp_detail.get("research_results") or [])
                    strategy_list = list(camp_detail.get("strategies") or [])
                except ApiError as exc:
                    render_api_error(exc, context="Could not load saved research & strategy")

            if research_list:
                res_ids = [
                    r["research_id"] if "research_id" in r else r["id"]
                    for r in research_list
                ]
                res_map = {(r.get("research_id") or r.get("id")): r for r in research_list}
                if st.session_state.get("gen_research_select") not in res_ids:
                    pref_res = st.session_state.get("selected_research_id_pref")
                    st.session_state["gen_research_select"] = (
                        pref_res if pref_res in res_ids else res_ids[0]
                    )
                selected_research_id = st.selectbox(
                    "Research Summary Version",
                    options=res_ids,
                    format_func=lambda rid: (
                        f"{res_map[rid]['search_query'][:60]} ({len(res_map[rid].get('source_references') or [])} articles)"
                    ),
                    key="gen_research_select",
                )
                render_research_findings_card(
                    res_map[selected_research_id],
                    business_id=selected_biz_id,
                )
            else:
                st.caption("No research chosen yet — run new research above or pick a saved topic.")

            if creation_mode == "Research + Strategy-Backed" and selected_campaign_id and selected_research_id:
                st.markdown("###### Content Strategy Plan")
                if st.button(
                    "🧭 Build Strategy from Selected Research",
                    use_container_width=True,
                    key="gen_run_strategy_btn",
                ):
                    try:
                        with st.status("Creating Content Strategy...", expanded=True) as strat_status:
                            bar = st.progress(0.4)
                            st.write("1/2 Planning ideal viewer, topic angles & call to action...")
                            created_strat = client.generate_strategy(
                                {
                                    "business_id": selected_biz_id,
                                    "channel_id": selected_ch_id,
                                    "campaign_id": selected_campaign_id,
                                    "research_id": selected_research_id,
                                    "language": selected_language,
                                }
                            )
                            bar.progress(1.0)
                            strat_status.update(
                                label="Content strategy ready",
                                state="complete",
                                expanded=False,
                            )
                        strat_id_created = created_strat.get("strategy_id")
                        st.session_state["selected_strategy_id_pref"] = strat_id_created
                        if strat_id_created:
                            st.session_state["gen_strategy_select"] = strat_id_created
                        st.success("Strategy ready! Review it below.")
                        st.rerun()
                    except ApiError as exc:
                        render_api_error(exc, context="Strategy creation failed")

                if strategy_list:
                    strat_ids = [s.get("strategy_id") or s.get("id") for s in strategy_list]
                    strat_map = {(s.get("strategy_id") or s.get("id")): s for s in strategy_list}
                    if st.session_state.get("gen_strategy_select") not in strat_ids:
                        pref_strat = st.session_state.get("selected_strategy_id_pref")
                        st.session_state["gen_strategy_select"] = (
                            pref_strat if pref_strat in strat_ids else strat_ids[0]
                        )
                    selected_strategy_id = st.selectbox(
                        "Select Strategy Version",
                        options=strat_ids,
                        format_func=lambda sid: (
                            f"Goal: {str(strat_map[sid].get('campaign_objective', ''))[:65]}"
                        ),
                        key="gen_strategy_select",
                    )
                    render_strategy_preview_card(strat_map[selected_strategy_id])
                else:
                    st.caption("Click 'Build Strategy from Selected Research' to preview your viewer & angle plan.")

    # ------------------------------------------------------------------
    # MIDDLE ACTION ANCHOR — STEP 7 GENERATE TRIGGER (Directly Below Step 6)
    # ------------------------------------------------------------------
    mode_summary = (
        "Quick Draft Mode (No Web Research)"
        if creation_mode == "Standalone (No Research)"
        else (
            "Grounded with Web Research + Strategy"
            if selected_strategy_id
            else ("Grounded with Web Research" if selected_research_id else "Waiting for Research")
        )
    )
    anchor_pills = " ".join(
        [
            pill_html("pill-brand", selected_biz.get("company_name", selected_biz_id)),
            pill_html("pill-blue", f"{derived_platform.title()} · {selected_format}"),
            pill_html("pill-neutral", selected_language),
            pill_html("pill-neutral", mode_summary),
        ]
    )

    render_html(
        f"""
        <div class="action-anchor-card">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.65rem;margin-bottom:0.45rem;">
                <div>
                    <div style="font-family:'Space Grotesk',sans-serif;font-size:0.84rem;font-weight:700;text-transform:uppercase;letter-spacing:0.07em;color:#111111;">
                        Step 7 · Generate
                    </div>
                    <div style="font-family:'Space Grotesk',sans-serif;font-size:1.3rem;font-weight:700;color:#111111;">
                        7. Generate Your Final Content
                    </div>
                </div>
                <div style="display:flex;flex-wrap:wrap;gap:0.4rem;">
                    {anchor_pills}
                </div>
            </div>
            <div style="font-size:16px;font-weight:600;color:#111111;">
                Everything looks set for <strong>{html.escape(selected_format)}</strong> in <strong>{html.escape(selected_language)}</strong>. Click the button below and your full package will appear in the Output Screen right underneath.
            </div>
        </div>
        """
    )

    if research_topic_mismatch:
        st.warning(
            "Selected research is for a different topic. Run web search for your current topic or switch to Standalone."
        )

    generate_clicked = st.button(
        "✦ Generate Content Package",
        type="primary",
        use_container_width=True,
        key="gen_submit_btn",
    )

    if generate_clicked:
        cleaned_topic = topic.strip()
        if not cleaned_topic and not selected_campaign_id and not selected_research_id:
            st.warning("Please write a topic idea in Step 5 (or pick a saved research topic).")
        elif creation_mode != "Standalone (No Research)" and not selected_research_id:
            st.warning("Run or choose Research in Step 6 first, or switch back to 'Standalone (No Research)'.")
        elif creation_mode == "Research + Strategy-Backed" and not selected_strategy_id:
            st.warning("Build or select a Strategy in Step 6 first, or switch to 'Research-Backed'.")
        elif not ack_warning:
            st.warning("Please confirm the topic warning checkbox in Step 5 before generating.")
        elif (
            isinstance(cached_verdict, dict)
            and cached_verdict.get("classification") == "unrelated"
            and cached_verdict.get("topic") == cleaned_topic
            and (not override_auth or not override_reason)
        ):
            st.error(
                "Topic does not match the selected business. "
                "Choose a relevant topic or enter an approved override reason in Step 5."
            )
        else:
            payload: Dict[str, Any] = {
                "business_id": selected_biz_id,
                "channel_id": selected_ch_id,
                "language": selected_language,
                "content_format": selected_format,
            }
            if cleaned_topic:
                payload["topic"] = cleaned_topic
            if objective.strip():
                payload["objective"] = objective.strip()
            if target_audience.strip():
                payload["target_audience"] = target_audience.strip()
            if tone_style.strip():
                payload["tone_style"] = tone_style.strip()
            if selected_campaign_id:
                payload["campaign_id"] = selected_campaign_id
            if selected_research_id:
                payload["research_id"] = selected_research_id
            if selected_strategy_id:
                payload["strategy_id"] = selected_strategy_id
            if ack_warning:
                payload["acknowledge_topic_warning"] = True
            if override_auth and override_reason:
                payload["topic_override_authorized"] = True
                payload["topic_override_reason"] = override_reason

            try:
                with st.status("Writing Your Content Package...", expanded=True) as gen_status:
                    progress_bar = st.progress(0.2)
                    st.write("1/3 Checking brand guidelines & topic rules...")
                    progress_bar.progress(0.55)
                    st.write(
                        f"2/3 Writing your {selected_format} script, captions & visual ideas..."
                    )
                    created = client.generate_content(payload)
                    progress_bar.progress(0.9)
                    st.write("3/3 Saving package safely to your Content Library...")
                    progress_bar.progress(1.0)
                    gen_status.update(
                        label="Content package complete",
                        state="complete",
                        expanded=False,
                    )
            except ApiError as exc:
                render_api_error(exc, context="Could not create content")
                if exc.details and exc.details.get("suggested_alternatives"):
                    st.markdown("**Try one of these on-brand topic ideas instead:**")
                    for alt in exc.details["suggested_alternatives"][:3]:
                        st.markdown(f"- `{alt}`")
            else:
                if not isinstance(created, dict) or not created.get("id"):
                    st.error("Backend returned an unexpected response without a package ID.")
                else:
                    st.session_state["last_generated_content"] = created
                    st.session_state["selected_content_id"] = created["id"]
                    st.success(f"Generated & persisted content package `{created['id']}`")

    # ------------------------------------------------------------------
    # BOTTOM SECTION — GENERATED OUTPUT SCREEN (Full Width Below Button)
    # ------------------------------------------------------------------
    render_html('<div class="linear-output-divider"></div>')
    st.markdown("### Generated Output Screen")

    preview_pkg = st.session_state.get("last_generated_content")
    if preview_pkg and preview_pkg.get("business_id") == selected_biz_id:
        render_html(
            f"""
            <div class="output-stage-live">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.6rem;">
                    <div>
                        <div style="font-family:'Space Grotesk',sans-serif;font-size:0.84rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#111111;">
                            ✦ Live Generated Output Screen
                        </div>
                        <div style="font-family:'Space Grotesk',sans-serif;font-size:1.2rem;font-weight:700;color:#111111;margin-top:0.15rem;">
                            {html.escape(str(preview_pkg.get("topic", "Generated Content Package")))}
                        </div>
                    </div>
                    <div style="display:flex;gap:0.4rem;flex-wrap:wrap;align-items:center;">
                        {pill_html("pill-brand", str(preview_pkg.get("content_format", "")))}
                        {pill_html("pill-neutral", str(preview_pkg.get("language", "")))}
                        {qc_badge_html(str(preview_pkg.get("qc_status", "NOT_RUN")))}
                        {approval_badge_html(str(preview_pkg.get("approval_status", "draft")))}
                    </div>
                </div>
            </div>
            """
        )

        st.success("✓ Your Content Package Is Ready — Edit, Copy, Push to AIR, or Save as Draft Below")

        with st.container(border=True):
            render_content_preview(preview_pkg, show_header=True)

        action_col1, action_col2 = st.columns(2, gap="medium")
        if action_col1.button(
            "🚀 Push to AIR",
            type="primary",
            use_container_width=True,
            key="gen_push_to_air",
        ):
            try:
                updated_air = client.push_to_air(preview_pkg["id"])
                st.session_state["last_generated_content"] = updated_air
                st.success("✓ Pushed to AIR! This post is now ready to post or schedule on Content Calendar.")
                navigate_to("Content Details / Editor", content_id=preview_pkg["id"])
            except ApiError as exc:
                render_api_error(exc, context="Failed to push content to AIR")
        if action_col2.button(
            "💾 Add to Draft",
            type="primary",
            use_container_width=True,
            key="gen_add_to_draft",
        ):
            st.session_state["library_flash_msg"] = (
                f"Saved **{preview_pkg.get('topic', 'Untitled')}** as a Draft in Content Library."
            )
            navigate_to("Content Library", content_id=preview_pkg["id"])

        e1, e2 = st.columns(2, gap="medium")
        if e1.button("🎨 Image Prompt & Visuals", use_container_width=True, key="gen_goto_visual"):
            navigate_to("Content Details / Editor", content_id=preview_pkg["id"])
        if e2.button("✎ Edit Hooks / Slides / Caption", use_container_width=True, key="gen_goto_edit"):
            navigate_to("Content Details / Editor", content_id=preview_pkg["id"])
    else:
        deliverables_line = _FORMAT_DELIVERABLES.get(
            selected_format,
            "1. Opening Hook • 2. Main Script / Body • 3. Caption & Next Step • 4. Visual Ideas",
        )
        blueprint_items = "".join(
            f"<li>{html.escape(item)}</li>"
            for item in _FORMAT_GUIDANCE.get(selected_format, ["Complete format-ready creative package"])
        )
        guardrail_items = "".join(
            f"<li>{html.escape(str(g))}</li>"
            for g in (selected_biz.get("accuracy_guardrails") or [])[:3]
        )
        ready_pills = " ".join(
            [
                pill_html("pill-brand", selected_biz.get("company_name", selected_biz_id)),
                pill_html("pill-blue", f"{derived_platform.title()} · {selected_format}"),
                pill_html("pill-neutral", selected_language),
                pill_html("pill-neutral", mode_summary),
            ]
        )
        render_html(
            f"""
            <div class="output-empty-card">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.6rem;margin-bottom:0.65rem;">
                    <div style="font-family:'Space Grotesk',sans-serif;font-size:1.2rem;font-weight:700;color:#111111;">
                        Output Screen — Ready for Your Content
                    </div>
                    <div style="display:flex;flex-wrap:wrap;gap:0.4rem;">
                        {ready_pills}
                    </div>
                </div>
                <div style="font-size:16px;color:#111111;font-weight:700;margin-bottom:0.55rem;">
                    What You Will Get: {html.escape(deliverables_line)}
                </div>
                <div style="font-size:16px;color:#27272A;margin-bottom:0.85rem;">
                    Your complete, copy-ready <strong>{html.escape(selected_format)}</strong> script, captions, hashtags, and visual ideas will appear right here as soon as generation finishes above.
                </div>
                <div style="display:grid;grid-template-columns:repeat(auto-fit, minmax(260px, 1fr));gap:1rem;">
                    <div>
                        <div style="font-family:'Space Grotesk',sans-serif;font-size:0.85rem;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:#111111;margin-bottom:0.35rem;">
                            Included Sections
                        </div>
                        <ul style="margin:0;padding-left:1.15rem;font-size:0.96rem;color:#111111;">{blueprint_items}</ul>
                    </div>
                    <div>
                        <div style="font-family:'Space Grotesk',sans-serif;font-size:0.85rem;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:#111111;margin-bottom:0.35rem;">
                            Brand Safety Rules Applied
                        </div>
                        <ul style="margin:0;padding-left:1.15rem;font-size:0.96rem;color:#111111;">{guardrail_items}</ul>
                    </div>
                </div>
            </div>
            """
        )
