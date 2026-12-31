"""Main Streamlit entrypoint for AI Marketing Studio."""

import hmac
import html
import os
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError
from components.badges import brutal_card, pill_html, render_api_error, render_html, render_page_header
from pages_views.analytics import render_analytics
from pages_views.content_calendar import render_content_calendar
from pages_views.content_editor import render_content_editor
from pages_views.content_library import render_content_library
from pages_views.dashboard import render_dashboard
from pages_views.generate_content import render_generate_content
from pages_views.settings import render_settings
from state import (
    PRIMARY_NAV_ITEMS,
    WORKSPACE_LABELS,
    WORKSPACE_OPTIONS,
    clear_workspace_stale_state,
    get_api_client,
    get_channels_for_business,
    get_workspace_portrait_data_uri,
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
    initial_sidebar_state="auto",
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


def _make_auth_token(passcode: str) -> str:
    """Compute a non-reversible HMAC token so full-page workspace links keep auth active."""
    return hmac.new(passcode.encode("utf-8"), b"rgc-studio-auth-v1", "sha256").hexdigest()[:24]


def _enforce_passcode_gate() -> bool:
    """Render passcode unlock screen once per session if APP_ACCESS_PASSCODE is set."""
    expected = _get_configured_passcode()
    if not expected:
        return True
    if (
        st.session_state.get("passcode_authenticated") is True
        or st.session_state.get("studio_passcode_unlocked") is True
    ):
        st.session_state["passcode_authenticated"] = True
        st.session_state["studio_passcode_unlocked"] = True
        return True

    token = _make_auth_token(expected)
    qp_auth = str(st.query_params.get("auth") or "")
    if qp_auth and hmac.compare_digest(qp_auth, token):
        st.session_state["passcode_authenticated"] = True
        st.session_state["studio_passcode_unlocked"] = True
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
                    st.session_state["passcode_authenticated"] = True
                    st.session_state["studio_passcode_unlocked"] = True
                    st.query_params["auth"] = token
                    st.rerun()
                else:
                    st.error("Incorrect passcode. Please verify and try again.")
    return False


def _enforce_workspace_gate() -> bool:
    """Require users to explicitly choose a workspace before entering the studio."""
    qp_ws = st.query_params.get("workspace")
    if qp_ws in WORKSPACE_LABELS:
        clear_workspace_stale_state()
        st.session_state["selected_workspace_id"] = qp_ws
        st.session_state["active_business_id"] = qp_ws
        st.session_state["selected_workspace_label"] = WORKSPACE_LABELS[qp_ws]
        st.session_state["current_page"] = "Overview"
        st.session_state["nav_history"] = []
        st.query_params.pop("workspace", None)
        st.rerun()

    selected_ws = st.session_state.get("selected_workspace_id")
    if selected_ws in WORKSPACE_LABELS:
        st.session_state["active_business_id"] = selected_ws
        st.session_state["selected_workspace_label"] = WORKSPACE_LABELS[selected_ws]
        return True

    brutal_card(
        title="Choose Your Workspace",
        subtitle="Select a brand workspace to continue into the AI Marketing Studio.",
        accent_color="yellow",
    )
    st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

    expected_passcode = _get_configured_passcode()
    auth_suffix = f"&auth={_make_auth_token(expected_passcode)}" if expected_passcode else ""

    cols = st.columns(2, gap="large")
    for col, ws in zip(cols, WORKSPACE_OPTIONS):
        is_re = ws["id"] == "real_estate"
        card_theme_cls = "ws-card-re" if is_re else "ws-card-num"
        img_scale_cls = "workspace-portrait-img workspace-portrait-img-re" if is_re else "workspace-portrait-img"
        portrait_uri = get_workspace_portrait_data_uri(ws["id"])
        portrait_html = (
            f"<div class='workspace-portrait-box ws-portrait-wrap'>"
            f"<img src='{portrait_uri}' alt='{html.escape(ws['label'])}' class='{img_scale_cls}' />"
            f"</div>"
            if portrait_uri
            else ""
        )
        card_href = f"?workspace={html.escape(ws['id'])}{auth_suffix}"
        with col:
            render_html(
                f"""
                <a href="{card_href}" target="_self" class="workspace-card-link">
                    <div class="{card_theme_cls}">
                        <div class="ws-bar">
                            <div class="ws-title">{html.escape(ws['icon'])} {html.escape(ws['label'])}</div>
                            <div class="ws-sub">{html.escape(ws['subtitle'])}</div>
                        </div>
                        <div class="brutal-card-body">
                            {portrait_html}
                            <div style="margin-bottom:0.5rem;"><span class="ws-pill">{html.escape(ws['badge'])}</span></div>
                            <div class="ws-desc">{html.escape(ws['description'])}</div>
                            <div class="ws-enter-cta">Enter {html.escape(ws['label'])} →</div>
                        </div>
                    </div>
                </a>
                """
            )

    st.stop()
    return False


def main() -> None:
    init_session_state()
    inject_custom_css(st.session_state.get("selected_workspace_id"))
    if not _enforce_passcode_gate():
        return
    if not _enforce_workspace_gate():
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

        st.markdown('<div class="sb-section-label">Active Workspace</div>', unsafe_allow_html=True)
        locked_ws_id = str(st.session_state.get("selected_workspace_id") or "")
        locked_ws_label = WORKSPACE_LABELS.get(locked_ws_id, locked_ws_id)
        if businesses:
            biz_map = {b["business_id"]: b for b in businesses}
            active_business = biz_map.get(locked_ws_id) or businesses[0]
            st.session_state["active_business_id"] = active_business["business_id"]
            sb_avatar_uri = get_workspace_portrait_data_uri(active_business["business_id"])
            sb_avatar_html = (
                f"<img src='{sb_avatar_uri}' alt='{html.escape(locked_ws_label)}' "
                "style='width:44px;height:44px;object-fit:cover;object-position:top;"
                "border-radius:10px;border:2px solid #111111;background:#FAF8F2;flex-shrink:0;' />"
                if sb_avatar_uri
                else ""
            )
            render_html(
                f"""
                <div class="sb-biz-card sb-biz-card-active" style="display:flex;align-items:center;gap:0.65rem;">
                    {sb_avatar_html}
                    <div>
                        <div class="sb-biz-name">Active Workspace: {html.escape(locked_ws_label)}</div>
                        <div class="sb-biz-meta">{html.escape(_domain_tag(active_business))} · LOCKED</div>
                    </div>
                </div>
                """
            )
        else:
            st.warning("Backend offline — workspaces unavailable.")

        if st.button(
            "⇄ Switch Workspace",
            key="sb_switch_workspace_btn",
            type="secondary",
            use_container_width=True,
        ):
            clear_workspace_stale_state()
            st.session_state["selected_workspace_id"] = None
            st.session_state["selected_workspace_label"] = None
            st.session_state["active_business_id"] = None
            st.rerun()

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
