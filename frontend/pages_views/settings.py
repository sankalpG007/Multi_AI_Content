"""Brand Studio & Settings: Brand voice guidelines, verified company facts, and backend diagnostics."""

import html
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import brutal_card, language_badge_html, pill_html, render_api_error, render_html
from components.media_gallery import render_media_asset_gallery
from state import DEFAULT_BACKEND_URL, get_channels_for_business

_KNOWLEDGE_CATEGORIES = [
    "Approved Pricing",
    "RERA & Legal Approvals",
    "Consultation & Courses",
    "Official Links & Bio",
    "Project Highlights",
    "General Approved Fact",
]

_BRAND_ASSET_TYPES: Dict[str, str] = {
    "Brand Logo": "brand_logo",
    "Speaker / Founder Photo": "speaker_photo",
    "Background Template": "background_template",
}


def _default_biz_index(
    biz_ids: List[str],
    active_business: Optional[Dict[str, Any]],
) -> int:
    pref = (
        active_business.get("business_id")
        if isinstance(active_business, dict)
        else st.session_state.get("active_business_id")
    )
    return biz_ids.index(pref) if pref in biz_ids else 0


def _render_brand_voice_tab(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    channels: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]],
) -> None:
    flash_msg = st.session_state.pop("settings_voice_flash", None)
    if flash_msg:
        st.success(flash_msg)

    if not businesses:
        st.warning("No businesses loaded from the backend yet.")
        return

    biz_ids = [b["business_id"] for b in businesses]
    biz_map = {b["business_id"]: b for b in businesses}
    selected_biz_id = st.selectbox(
        "Choose Business Brand to Customize",
        options=biz_ids,
        index=_default_biz_index(biz_ids, active_business),
        format_func=lambda bid: biz_map[bid]["company_name"],
        key="studio_voice_business_select",
    )
    selected_biz = biz_map[selected_biz_id]

    is_re = selected_biz_id == "real_estate"
    brand_pill = pill_html("pill-blue" if is_re else "pill-warning", "Real Estate" if is_re else "Numerology & Astro")
    lang_list = list(selected_biz.get("supported_languages") or ["English", "Hindi", "Hinglish"])
    if "Hinglish" not in lang_list:
        lang_list.append("Hinglish")
    lang_pills = " ".join(language_badge_html(l) for l in lang_list)
    render_html(
        f"""
        <div class="surface-card" style="margin-bottom:0.85rem;">
            <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.5rem;">
                <div>
                    <strong style="font-family:'Space Grotesk',sans-serif;font-size:1.15rem;color:#111111;">{html.escape(str(selected_biz.get("company_name", "")))}</strong>
                    <div style="font-size:0.95rem;font-weight:600;color:#27272A;margin-top:0.2rem;">
                        Market: {html.escape(str(selected_biz.get("target_market", "Pan India")))}
                    </div>
                    <div style="display:flex;gap:0.35rem;flex-wrap:wrap;margin-top:0.4rem;">{lang_pills}</div>
                </div>
                <div>{brand_pill}</div>
            </div>
            <div style="font-size:0.95rem;font-weight:600;color:#111111;margin-top:0.5rem;">
                <strong>Knowledge Status:</strong> {html.escape(str(selected_biz.get("verified_knowledge_status", "")))}
            </div>
        </div>
        """
    )

    biz_channels = get_channels_for_business(channels, selected_biz_id)
    if not biz_channels:
        st.info(f"No social channels found for {selected_biz.get('company_name', selected_biz_id)}.")
        return

    for ch in biz_channels:
        ch_id = str(ch.get("channel_id", ""))
        platform = str(ch.get("platform", "")).title()
        formats_html = " ".join(
            pill_html("pill-neutral", str(f)) for f in (ch.get("content_formats") or [])
        )
        with st.container(border=True):
            render_html(
                f"""
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:0.4rem;margin-bottom:0.55rem;">
                    <div>
                        <strong style="font-family:'Space Grotesk',sans-serif;font-size:1.1rem;color:#111111;">{html.escape(platform)} Channel</strong>
                        <span style="font-size:0.92rem;font-weight:600;color:#27272A;margin-left:0.4rem;">({html.escape(ch_id)})</span>
                    </div>
                    <div>{pill_html("pill-blue", platform)} {formats_html}</div>
                </div>
                """
            )
            c_left, c_right = st.columns(2, gap="large")
            with c_left:
                tone_val = st.text_area(
                    "Speaking Style & Tone",
                    value=str(ch.get("brand_tone") or ""),
                    height=95,
                    help="Describe how scripts and captions should sound on this channel.",
                    key=f"ch_tone_{ch_id}",
                )
                audience_val = st.text_input(
                    "Ideal Viewer",
                    value=str(ch.get("target_audience") or ""),
                    help="Who are you speaking to on this platform?",
                    key=f"ch_aud_{ch_id}",
                )
                freq_val = st.text_input(
                    "Posting Cadence",
                    value=str(ch.get("posting_frequency") or ""),
                    help="e.g., 4 Reels + 2 Carousels per week",
                    key=f"ch_freq_{ch_id}",
                )
            with c_right:
                visual_val = st.text_area(
                    "Visual & Thumbnail Style",
                    value=str(ch.get("visual_guidelines") or ""),
                    height=95,
                    help="Colors, framing, B-roll look, or thumbnail text preferences.",
                    key=f"ch_vis_{ch_id}",
                )
                hashtag_val = st.text_input(
                    "Hashtag & Keyword Rules",
                    value=str(ch.get("hashtag_and_keyword_guidelines") or ""),
                    help="Core brand tags or SEO keywords to keep consistent.",
                    key=f"ch_hash_{ch_id}",
                )

            if st.button(
                "💾 Save Channel Style",
                type="primary",
                key=f"save_ch_{ch_id}",
            ):
                raw_fields = {
                    "brand_tone": tone_val.strip(),
                    "target_audience": audience_val.strip(),
                    "posting_frequency": freq_val.strip(),
                    "visual_guidelines": visual_val.strip(),
                    "hashtag_and_keyword_guidelines": hashtag_val.strip(),
                }
                too_short = [k for k, v in raw_fields.items() if v and len(v) < 2]
                payload = {k: v for k, v in raw_fields.items() if len(v) >= 2}
                if too_short:
                    st.warning("Please enter at least 2 characters for any style field you edit.")
                elif not payload:
                    st.warning("Fill in at least one style field before saving.")
                else:
                    try:
                        client.update_channel_guidelines(ch_id, payload)
                    except ApiError as exc:
                        render_api_error(exc, context=f"Could not save settings for {ch_id}")
                    else:
                        st.session_state["settings_voice_flash"] = (
                            f"Saved {platform} channel style — your updates are persisted for future scripts."
                        )
                        st.rerun()


def _render_verified_facts_tab(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]],
) -> None:
    flash_msg = st.session_state.pop("settings_facts_flash", None)
    if flash_msg:
        st.success(flash_msg)

    if not businesses:
        st.warning("No businesses loaded from the backend yet.")
        return

    biz_ids = [b["business_id"] for b in businesses]
    biz_map = {b["business_id"]: b for b in businesses}
    selected_biz_id = st.selectbox(
        "Choose Business Knowledge Base",
        options=biz_ids,
        index=_default_biz_index(biz_ids, active_business),
        format_func=lambda bid: biz_map[bid]["company_name"],
        key="studio_facts_business_select",
    )

    st.info(
        "Add approved facts, official links, courses, or verified project details here. "
        "The AI will use ONLY these facts and will never guess."
    )

    if st.session_state.pop("studio_fact_reset", False):
        st.session_state["studio_fact_title"] = ""
        st.session_state["studio_fact_content"] = ""
        st.session_state["studio_fact_source"] = ""

    with st.container(border=True):
        st.markdown("##### Add an Approved Fact")
        f_col1, f_col2 = st.columns([1.2, 1.8], gap="medium")
        with f_col1:
            fact_category = st.selectbox(
                "Category",
                options=_KNOWLEDGE_CATEGORIES,
                key="studio_fact_category",
            )
        with f_col2:
            fact_title = st.text_input(
                "Fact Title",
                placeholder="e.g., Kharadi 2 BHK Starting Price or 1:1 Consultation Fee",
                key="studio_fact_title",
            )
        fact_content = st.text_area(
            "Approved Details",
            height=90,
            placeholder="e.g., Approved launch pricing starts at ₹75 Lakhs (excluding stamp duty).",
            key="studio_fact_content",
        )
        fact_source = st.text_input(
            "Source / Document Name (Optional)",
            placeholder="e.g., Official Q4 Brochure, MahaRERA Filing, or Studio Rate Card",
            key="studio_fact_source",
        )

        if st.button(
            "➕ Add Verified Fact",
            type="primary",
            key="studio_add_fact_btn",
        ):
            clean_title = fact_title.strip()
            clean_content = fact_content.strip()
            clean_source = fact_source.strip()
            if len(clean_title) < 2 or len(clean_content) < 3:
                st.warning("Please enter both a Fact Title and Approved Details.")
            else:
                payload: Dict[str, Any] = {
                    "category": fact_category,
                    "title": clean_title,
                    "content": clean_content,
                }
                if clean_source:
                    payload["source_label"] = clean_source
                try:
                    created = client.create_business_knowledge(selected_biz_id, payload)
                except ApiError as exc:
                    render_api_error(exc, context="Could not add verified fact")
                else:
                    st.session_state["settings_facts_flash"] = (
                        f"Added verified fact: {created.get('title', clean_title)}"
                    )
                    st.session_state["studio_fact_reset"] = True
                    st.rerun()

    st.markdown(f"##### Saved Facts for {biz_map[selected_biz_id]['company_name']}")
    try:
        saved_items = client.list_business_knowledge(selected_biz_id)
    except ApiError as exc:
        render_api_error(exc, context="Could not load verified facts")
        saved_items = []

    if not saved_items:
        st.caption(
            "No verified company facts saved yet for this business. Add one above so AI scripts and Quality Control can reference approved numbers directly."
        )
        return

    for item in saved_items:
        item_id = str(item.get("id", ""))
        title = str(item.get("title", ""))
        category = str(item.get("category", "Approved Fact"))
        content = str(item.get("content", ""))
        source_label = item.get("source_label")
        source_pill = pill_html("pill-neutral", f"Source: {source_label}") if source_label else ""

        with st.container(border=True):
            info_col, btn_col = st.columns([5.2, 1.0], gap="medium")
            with info_col:
                render_html(
                    f"""
                    <div>
                        <div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;margin-bottom:0.35rem;">
                            {pill_html("pill-pass", category)}
                            <strong style="font-family:'Space Grotesk',sans-serif;font-size:1.05rem;color:#111111;">{html.escape(title)}</strong>
                            {source_pill}
                        </div>
                        <div style="font-size:1rem;color:#111111;line-height:1.5;">
                            {html.escape(content)}
                        </div>
                    </div>
                    """
                )
            with btn_col:
                if st.button(
                    "Remove",
                    key=f"remove_fact_{item_id}",
                    use_container_width=True,
                ):
                    try:
                        client.delete_business_knowledge(selected_biz_id, item_id)
                    except ApiError as exc:
                        render_api_error(exc, context="Could not remove verified fact")
                    else:
                        st.session_state["settings_facts_flash"] = f"Removed fact: {title}"
                        st.rerun()


def _render_brand_media_tab(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]],
) -> None:
    flash_msg = st.session_state.pop("settings_media_flash", None)
    if flash_msg:
        st.success(flash_msg)

    if not businesses:
        st.warning("No businesses loaded from the backend yet.")
        return

    biz_ids = [b["business_id"] for b in businesses]
    biz_map = {b["business_id"]: b for b in businesses}
    selected_biz_id = st.selectbox(
        "Choose Business Media Library",
        options=biz_ids,
        index=_default_biz_index(biz_ids, active_business),
        format_func=lambda bid: biz_map[bid]["company_name"],
        key="studio_media_business_select",
    )

    st.info(
        "Upload official logos, founder/speaker photos, or reusable background templates strictly for this brand. "
        "Assets uploaded here stay completely isolated from the other business."
    )

    if st.session_state.pop("studio_media_reset", False):
        st.session_state["studio_media_title"] = ""

    with st.container(border=True):
        st.markdown("##### Upload Brand Image Asset")
        m1, m2 = st.columns([1.3, 1.7], gap="medium")
        with m1:
            chosen_kind_label = st.selectbox(
                "Asset Type",
                options=list(_BRAND_ASSET_TYPES.keys()),
                key="studio_media_kind",
            )
        with m2:
            asset_title = st.text_input(
                "Title (Optional)",
                placeholder="e.g., Official Gold Logo or Dr. Amol Portrait",
                key="studio_media_title",
            )

        uploaded_file = st.file_uploader(
            "Choose an image file (PNG, JPG, JPEG, or WebP · Max 10 MB)",
            type=["png", "jpg", "jpeg", "webp"],
            key="studio_media_uploader",
        )

        if st.button(
            "⬆ Upload Brand Asset",
            type="primary",
            key="studio_media_upload_btn",
        ):
            if uploaded_file is None:
                st.warning("Please choose a PNG, JPEG, or WebP image file first.")
            else:
                file_bytes = uploaded_file.getvalue()
                mime_type = str(getattr(uploaded_file, "type", None) or "image/png")
                try:
                    uploaded_asset = client.upload_business_asset(
                        selected_biz_id,
                        file_name=str(uploaded_file.name or "brand_asset.png"),
                        file_bytes=file_bytes,
                        mime_type=mime_type,
                        asset_kind=_BRAND_ASSET_TYPES[chosen_kind_label],
                        title=asset_title.strip() or None,
                    )
                except ApiError as exc:
                    render_api_error(exc, context="Could not upload brand asset")
                else:
                    st.session_state["settings_media_flash"] = (
                        f"Uploaded {chosen_kind_label}: {uploaded_asset.get('title', uploaded_file.name)}"
                    )
                    st.session_state["studio_media_reset"] = True
                    st.rerun()

    st.markdown(f"##### Saved Brand Media for {biz_map[selected_biz_id]['company_name']}")
    try:
        saved_assets = client.list_business_assets(selected_biz_id)
    except ApiError as exc:
        render_api_error(exc, context="Could not load brand media assets")
        saved_assets = []

    if not saved_assets:
        st.caption("No logos or brand media uploaded yet for this business.")
        return

    render_media_asset_gallery(
        client=client,
        assets=saved_assets,
        business_id=selected_biz_id,
        key_prefix="studio_media",
        allow_delete=True,
        flash_key="settings_media_flash",
        columns_per_row=2,
        download_label_prefix="⬇ Download Image",
    )


def _render_system_connection_tab(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    channels: List[Dict[str, Any]],
) -> None:
    with st.container(border=True):
        st.markdown("#### Backend Connection & Health")
        c_url, c_save, c_test = st.columns([3.5, 1, 1.3])
        with c_url:
            new_url = st.text_input(
                "FastAPI Backend Base URL",
                value=str(st.session_state.get("backend_base_url") or DEFAULT_BACKEND_URL),
                key="settings_base_url_input",
            ).strip()
        with c_save:
            render_html("<div style='height:1.72rem;'></div>")
            if st.button("Save URL", use_container_width=True, key="settings_save_url"):
                if new_url:
                    st.session_state["backend_base_url"] = new_url.rstrip("/")
                    st.success("Base URL updated.")
                    st.rerun()
        with c_test:
            render_html("<div style='height:1.72rem;'></div>")
            test_clicked = st.button(
                "Test Connection",
                type="primary",
                use_container_width=True,
                key="settings_test_conn",
            )

        if test_clicked:
            try:
                with st.spinner("Testing /health endpoint..."):
                    health = client.get_health()
            except ApiError as exc:
                render_api_error(exc, context="Connection test failed")
            else:
                st.success(
                    f"Connected to **{health.get('app_name')}** (`v{health.get('version')}`) · "
                    f"SQLite: `{health.get('database')}`"
                )
                h1, h2, h3 = st.columns(3)
                h1.metric("Configured Gemini Model", str(health.get("gemini_model", "N/A")))
                h2.metric("Gemini Ready", "Yes" if health.get("gemini_configured") else "No")
                h3.metric("Tavily Ready", "Yes" if health.get("tavily_configured") else "No")
                st.caption("API credentials remain protected on the backend and are never exposed in the UI.")

    st.markdown("#### Configured Businesses & Channels")
    if not businesses:
        st.warning("No business profiles loaded.")
    else:
        b_cols = st.columns(len(businesses))
        for idx, biz in enumerate(businesses):
            with b_cols[idx]:
                render_html(
                    f"""
                    <div class="surface-card">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.45rem;">
                            <strong style="font-family:'Space Grotesk',sans-serif;font-size:1.1rem;color:#111111;">{html.escape(biz.get('company_name', ''))}</strong>
                            {pill_html("pill-brand", str(biz.get('business_id', '')))}
                        </div>
                        <div style="font-size:0.95rem;font-weight:600;color:#27272A;margin-bottom:0.45rem;">
                            Market: {html.escape(str(biz.get('target_market', '')))} ·
                            Languages: {html.escape(', '.join(biz.get('supported_languages') or []))}
                        </div>
                        <div style="font-size:0.95rem;color:#111111;"><strong>Goals:</strong> {html.escape(', '.join(biz.get('business_goals') or []))}</div>
                        <div style="font-size:0.9rem;font-weight:600;color:#27272A;margin-top:0.35rem;">{html.escape(str(biz.get('verified_knowledge_status', '')))}</div>
                    </div>
                    """
                )

    if not channels:
        st.warning("No channel profiles loaded.")
    else:
        for idx in range(0, len(channels), 2):
            cols = st.columns(2)
            for offset in range(2):
                if idx + offset >= len(channels):
                    continue
                ch = channels[idx + offset]
                with cols[offset]:
                    status_pill = (
                        pill_html("pill-pass", "ACTIVE")
                        if ch.get("is_active")
                        else pill_html("pill-fail", "INACTIVE")
                    )
                    fmts = " ".join(
                        pill_html("pill-neutral", str(f))
                        for f in (ch.get("content_formats") or [])
                    )
                    ch_langs = list(ch.get("supported_languages") or ["English", "Hindi", "Hinglish"])
                    if "Hinglish" not in ch_langs:
                        ch_langs.append("Hinglish")
                    ch_lang_pills = " ".join(language_badge_html(l) for l in ch_langs)
                    render_html(
                        f"""
                        <div class="surface-card">
                            <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.4rem;">
                                <strong style="font-family:'Space Grotesk',sans-serif;font-size:1.05rem;color:#111111;">{html.escape(str(ch.get('channel_id', '')))}</strong>
                                <div>{pill_html("pill-blue", str(ch.get('platform', '')).title())} {status_pill}</div>
                            </div>
                            <div style="font-size:0.94rem;font-weight:600;color:#27272A;margin-bottom:0.45rem;">
                                Business: <code>{html.escape(str(ch.get('business_id', '')))}</code>
                            </div>
                            <div style="display:flex;gap:0.35rem;flex-wrap:wrap;margin-bottom:0.45rem;">{ch_lang_pills}</div>
                            <div style="margin-bottom:0.5rem;">{fmts}</div>
                            <div style="font-size:0.94rem;color:#111111;">
                                Tone: {html.escape(str(ch.get('brand_tone', '')))} ·
                                Audience: {html.escape(str(ch.get('target_audience', '')))}
                            </div>
                        </div>
                        """
                    )


def render_settings(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    channels: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]] = None,
) -> None:
    brutal_card(
        title="⚙ Brand Studio & Settings",
        subtitle="Customize each brand's speaking style, add approved company facts, manage logos & media, and check API health.",
        accent_color="charcoal",
    )
    tab_voice, tab_facts, tab_media, tab_system = st.tabs(
        [
            "🎨 Brand Voice & Channels",
            "✅ Verified Company Facts",
            "🖼️ Brand Media & Logos",
            "⚙️ System & Connection",
        ]
    )

    with tab_voice:
        _render_brand_voice_tab(
            client=client,
            businesses=businesses,
            channels=channels,
            active_business=active_business,
        )

    with tab_facts:
        _render_verified_facts_tab(
            client=client,
            businesses=businesses,
            active_business=active_business,
        )

    with tab_media:
        _render_brand_media_tab(
            client=client,
            businesses=businesses,
            active_business=active_business,
        )

    with tab_system:
        _render_system_connection_tab(
            client=client,
            businesses=businesses,
            channels=channels,
        )
