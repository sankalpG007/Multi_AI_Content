"""Content Library: Visual gallery & list view connected to GET /content."""

import html
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import (
    approval_badge_html,
    pill_html,
    qc_badge_html,
    render_api_error,
)
from state import get_channels_for_business, navigate_to


def _render_package_card(pkg: Dict[str, Any], biz_names: Dict[str, str], *, compact: bool = False) -> None:
    biz_id = str(pkg.get("business_id", ""))
    biz_label = biz_names.get(biz_id, biz_id)
    plat_label = str(pkg.get("platform", "")).title()
    fmt_label = str(pkg.get("content_format", ""))
    created_date = str(pkg.get("created_at", ""))[:10]

    with st.container(border=True):
        pills = " ".join(
            [
                pill_html("pill-brand", biz_label),
                pill_html("pill-blue", f"{plat_label} · {fmt_label}"),
                qc_badge_html(str(pkg.get("qc_status", "NOT_RUN"))),
                approval_badge_html(str(pkg.get("approval_status", "draft"))),
            ]
        )
        st.markdown(pills, unsafe_allow_html=True)
        st.markdown(f"#### {pkg.get('topic', 'Untitled')}")
        st.caption(
            f"ID: `{pkg.get('id')}` · {pkg.get('language', '')} · v{pkg.get('version', 1)} · {created_date}"
        )
        hook_txt = str(pkg.get("hook") or "")
        if not compact:
            st.write(hook_txt[:150] + ("..." if len(hook_txt) > 150 else ""))

        b1, b2, b3 = st.columns(3)
        if b1.button("Open / Edit", key=f"lib_open_{pkg['id']}", type="primary", use_container_width=True):
            navigate_to("Content Details / Editor", content_id=pkg["id"])
        if b2.button("Run QC", key=f"lib_qc_{pkg['id']}", use_container_width=True):
            navigate_to("Quality Control", content_id=pkg["id"])
        if b3.button("Approval", key=f"lib_app_{pkg['id']}", use_container_width=True):
            navigate_to("Approval Center", content_id=pkg["id"])


def render_content_library(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    channels: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]],
) -> None:
    biz_options = ["All Businesses"] + [b["business_id"] for b in businesses]
    default_biz = (
        active_business["business_id"]
        if active_business and active_business["business_id"] in biz_options
        else "All Businesses"
    )
    biz_names = {b["business_id"]: b["company_name"] for b in businesses}

    with st.container(border=True):
        st.markdown("#### Search & Filters")
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            selected_biz = st.selectbox(
                "Business",
                options=biz_options,
                index=biz_options.index(default_biz),
                format_func=lambda v: biz_names.get(v, v),
                key="lib_biz_filter",
            )
        biz_id_filter = None if selected_biz == "All Businesses" else selected_biz

        filtered_channels = (
            get_channels_for_business(channels, biz_id_filter)
            if biz_id_filter
            else channels
        )
        with f2:
            selected_ch = st.selectbox(
                "Channel",
                options=["All Channels"] + [c["channel_id"] for c in filtered_channels],
                key="lib_ch_filter",
            )
        ch_id_filter = None if selected_ch == "All Channels" else selected_ch

        with f3:
            selected_platform = st.selectbox(
                "Platform",
                options=["All Platforms", "instagram", "youtube"],
                key="lib_plat_filter",
            )
        platform_filter = None if selected_platform == "All Platforms" else selected_platform

        all_formats = sorted(
            {fmt for ch in filtered_channels for fmt in (ch.get("content_formats") or [])}
        )
        with f4:
            selected_format = st.selectbox(
                "Format",
                options=["All Formats"] + all_formats,
                key="lib_fmt_filter",
            )
        format_filter = None if selected_format == "All Formats" else selected_format

        f5, f6, f7, f8 = st.columns(4)
        with f5:
            selected_lang = st.selectbox("Language", options=["All Languages", "English", "Hindi"], key="lib_lang_filter")
        lang_filter = None if selected_lang == "All Languages" else selected_lang

        with f6:
            selected_qc = st.selectbox(
                "QC Status",
                options=["All QC", "NOT_RUN", "PASS", "WARNING", "FAIL"],
                key="lib_qc_filter",
            )
        qc_filter = None if selected_qc == "All QC" else selected_qc

        with f7:
            selected_approval = st.selectbox(
                "Approval Status",
                options=[
                    "All Statuses",
                    "draft",
                    "pending_review",
                    "approved",
                    "needs_revision",
                    "rejected",
                ],
                key="lib_app_filter",
            )
        approval_filter = None if selected_approval == "All Statuses" else selected_approval

        with f8:
            search_text = st.text_input(
                "Search (current page)",
                placeholder="Topic, hook, or ID...",
                key="lib_search",
            ).strip().lower()

    tb1, tb2, tb3 = st.columns([2, 1.3, 1])
    with tb2:
        view_mode = st.radio(
            "View Mode",
            options=["Grid", "List"],
            index=0 if st.session_state.get("library_view_mode", "Grid") == "Grid" else 1,
            horizontal=True,
            key="lib_view_mode_radio",
        )
        st.session_state["library_view_mode"] = view_mode
    with tb3:
        page_size = st.selectbox("Per Page", options=[9, 18, 36], index=0, key="lib_page_size")

    current_page = int(st.session_state.get("library_page", 1))
    try:
        with st.spinner("Loading content gallery..."):
            resp = client.list_content(
                business_id=biz_id_filter,
                channel_id=ch_id_filter,
                platform=platform_filter,
                content_format=format_filter,
                language=lang_filter,
                qc_status=qc_filter,
                approval_status=approval_filter,
                page=current_page,
                page_size=page_size,
            )
    except ApiError as exc:
        render_api_error(exc, context="Failed to load content library")
        return

    packages = list(resp.get("packages") or [])
    total = int(resp.get("total") or 0)
    total_pages = max(1, int(resp.get("total_pages") or 0))
    if current_page > total_pages and total > 0:
        st.session_state["library_page"] = 1
        st.rerun()

    if search_text:
        packages = [
            p
            for p in packages
            if search_text in str(p.get("topic", "")).lower()
            or search_text in str(p.get("hook", "")).lower()
            or search_text in str(p.get("id", "")).lower()
        ]

    with tb1:
        st.markdown(
            f'<div style="padding-top:1.4rem;color:#52596E;font-size:0.88rem;">'
            f'Showing <strong>{len(packages)}</strong> item(s) · Page <strong>{current_page}</strong> of <strong>{total_pages}</strong> · Total: <strong>{total}</strong>'
            f'</div>',
            unsafe_allow_html=True,
        )

    if not packages:
        st.info("No content packages match the selected filters. Try adjusting filters or create new content.")
    elif view_mode == "Grid":
        for idx in range(0, len(packages), 2):
            cols = st.columns(2)
            for offset in range(2):
                if idx + offset < len(packages):
                    with cols[offset]:
                        _render_package_card(packages[idx + offset], biz_names, compact=False)
    else:
        for pkg in packages:
            _render_package_card(pkg, biz_names, compact=True)

    p_prev, _, p_next = st.columns([1, 3, 1])
    with p_prev:
        if st.button("← Previous", disabled=current_page <= 1, use_container_width=True, key="lib_prev"):
            st.session_state["library_page"] = current_page - 1
            st.rerun()
    with p_next:
        if st.button("Next →", disabled=current_page >= total_pages, use_container_width=True, key="lib_next"):
            st.session_state["library_page"] = current_page + 1
            st.rerun()
