"""Main Streamlit entrypoint for AI Marketing Studio."""

import hmac
import html
import os
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError
from components.badges import brutal_card, pill_html, render_api_error, render_html, render_page_header
from pages_views.analytics import render_analytics
from pages_views.approval_center import render_approval_center
from pages_views.content_calendar import render_content_calendar
from pages_views.content_editor import render_content_editor
from pages_views.content_library import render_content_library
from pages_views.dashboard import render_dashboard
from pages_views.generate_content import render_generate_content
from pages_views.quality_control import render_quality_control
from pages_views.settings import render_settings
from state import (
    PRIMARY_NAV_ITEMS,
    get_api_client,
    get_channels_for_business,
    init_session_state,
    load_reference_catalog,
    navigate_back,
    navigate_to,
)
from styles import inject_custom_css

st.set_page_config(
    page_title="AI Marketing Studio",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _domain_tag(business: Dict[str, Any]) -> str:
    bid = str(business.get("business_id", ""))
    if bid == "real_estate":
        return "Real Estate · Pan India"
    if bid == "numerology":
        return "Numerology & Astro · Pan India"
    return str(business.get("target_market") or "Pan India")


def _get_configured_passcode() -> str:
    env_passcode = str(os.getenv("APP_ACCESS_PASSCODE") or "").strip()
    if env_passcode:
        return env_passcode
    try:
        secret_passcode = st.secrets.get("APP_ACCESS_PASSCODE", "")
        return str(secret_passcode or "").strip()
    except Exception:
        return ""


def _enforce_passcode_gate() -> bool:
    """Render Neo-Brutalist passcode unlock screen once per session if APP_ACCESS_PASSCODE is set."""
    expected = _get_configured_passcode()
    if not expected:
        return True
    if st.session_state.get("studio_passcode_unlocked") is True:
        return True

    _, center_col, _ = st.columns([1.1, 2.2, 1.1])
    with center_col:
        brutal_card(
            title="🔒 AI Marketing Studio · Team Access",
            subtitle="Enter your team passcode to unlock Brand Studio, Content Generator, and Scheduling.",
            accent_color="yellow",
        )
        with st.container(border=True):
            entered = st.text_input(
                "Team Access Passcode",
                type="password",
                placeholder="Enter passcode...",
                key="studio_passcode_input",
            )
            if st.button(
                "🔓 Unlock Studio",
                type="primary",
                use_container_width=True,
                key="studio_passcode_unlock_btn",
            ):
                if hmac.compare_digest(entered, expected):
                    st.session_state["studio_passcode_unlocked"] = True
                    st.rerun()
                else:
                    st.error("Incorrect passcode. Please verify and try again.")
    return False


def main() -> None:
    init_session_state()
    inject_custom_css()
    if not _enforce_passcode_gate():
        return
    client = get_api_client()

    catalog = load_reference_catalog(client)
    businesses: List[Dict[str, Any]] = catalog["businesses"]
    channels: List[Dict[str, Any]] = catalog["channels"]
    catalog_error: Optional[ApiError] = catalog["error"]
    backend_online = catalog_error is None

    active_business: Optional[Dict[str, Any]] = None

    with st.sidebar:
        render_html(
            """
            <div class="sb-brand">
                <div class="sb-brand-icon">✦</div>
                <div>
                    <div class="sb-brand-title">AI MARKETING STUDIO</div>
                    <div class="sb-brand-sub">Creator Studio Command Center</div>
                </div>
            </div>
            <div class="sb-cta-card">
                <div class="sb-cta-eyebrow">Studio Ready</div>
                <div class="sb-cta-title">✨ Create Something Amazing →</div>
            </div>
            """
        )

        st.markdown('<div class="sb-section-label">Navigation</div>', unsafe_allow_html=True)
        current_page = str(st.session_state.get("current_page", "Overview"))
        nav_highlight = (
            "Content Library"
            if current_page == "Content Details / Editor"
            else current_page
        )
        for item in PRIMARY_NAV_ITEMS:
            is_active = item["id"] == nav_highlight
            if st.button(
                f"{item['icon']}  {item['label']}",
                key=f"nav_{item['id']}",
                type="primary" if is_active else "secondary",
                use_container_width=True,
            ):
                if current_page != item["id"]:
                    navigate_to(item["id"])

        st.markdown('<div class="sb-section-label">Business Workspace</div>', unsafe_allow_html=True)
        if businesses:
            biz_ids = [b["business_id"] for b in businesses]
            biz_map = {b["business_id"]: b for b in businesses}
            current_biz_id = st.session_state.get("active_business_id")
            if current_biz_id not in biz_ids:
                current_biz_id = biz_ids[0]
                st.session_state["active_business_id"] = current_biz_id
            active_business = biz_map[current_biz_id]

            for biz in businesses:
                bid = biz["business_id"]
                is_selected = bid == current_biz_id
                biz_ch_count = len(get_channels_for_business(channels, bid))
                card_cls = "sb-biz-card sb-biz-card-active" if is_selected else "sb-biz-card"
                badge_txt = "ACTIVE WORKSPACE" if is_selected else f"{biz_ch_count} Channels"
                render_html(
                    f"""
                    <div class="{card_cls}">
                        <div class="sb-biz-name">{html.escape(biz['company_name'])}</div>
                        <div class="sb-biz-meta">{html.escape(_domain_tag(biz))} · {html.escape(badge_txt)}</div>
                    </div>
                    """
                )
                if not is_selected:
                    if st.button(
                        f"Switch to {bid.replace('_', ' ').title()}",
                        key=f"sb_switch_{bid}",
                        type="secondary",
                        use_container_width=True,
                    ):
                        st.session_state["active_business_id"] = bid
                        st.session_state["library_page"] = 1
                        st.rerun()
        else:
            st.warning("Backend offline — workspaces unavailable.")

        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
        status_pill = (
            pill_html("pill-pass", f"● API Connected · {client.base_url.replace('http://', '')}")
            if backend_online
            else pill_html("pill-fail", "● API Disconnected")
        )
        st.markdown(status_pill, unsafe_allow_html=True)

    current_page = str(st.session_state.get("current_page", "Overview"))
    nav_history = list(st.session_state.get("nav_history") or [])
    if nav_history:
        back_col, hdr_col = st.columns([1.45, 8.55], gap="medium")
        with back_col:
            st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)
            if st.button("← Back", key="global_back_btn", use_container_width=True):
                navigate_back()
                st.rerun()
        with hdr_col:
            render_page_header(
                page_title=current_page,
                active_business=active_business,
                backend_online=backend_online,
                key_prefix=current_page.lower().replace(" ", "_").replace("/", "_"),
            )
    else:
        render_page_header(
            page_title=current_page,
            active_business=active_business,
            backend_online=backend_online,
            key_prefix=current_page.lower().replace(" ", "_").replace("/", "_"),
        )

    if catalog_error is not None and current_page != "Settings":
        render_api_error(catalog_error, context="Unable to connect to FastAPI backend")
        if st.button("Open Settings to Test Connection", type="primary"):
            navigate_to("Settings")
        return

    if current_page == "Overview":
        render_dashboard(
            client=client,
            businesses=businesses,
            channels=channels,
            active_business=active_business,
        )
    elif current_page == "Create Content":
        render_generate_content(
            client=client,
            businesses=businesses,
            channels=channels,
            active_business=active_business,
        )
    elif current_page == "Content Library":
        render_content_library(
            client=client,
            businesses=businesses,
            channels=channels,
            active_business=active_business,
        )
    elif current_page == "Content Details / Editor":
        render_content_editor(
            client=client,
            active_business=active_business,
        )
    elif current_page == "Quality Control":
        render_quality_control(
            client=client,
            active_business=active_business,
        )
    elif current_page == "Approval Center":
        render_approval_center(
            client=client,
            active_business=active_business,
            channels=channels,
        )
    elif current_page == "Content Calendar":
        render_content_calendar(
            client=client,
            active_business=active_business,
            businesses=businesses,
            channels=channels,
        )
    elif current_page == "Analytics & Insights":
        render_analytics(
            client=client,
            active_business=active_business,
            businesses=businesses,
            channels=channels,
        )
    elif current_page == "Settings":
        render_settings(
            client=client,
            businesses=businesses,
            channels=channels,
        )


if __name__ == "__main__":
    main()
