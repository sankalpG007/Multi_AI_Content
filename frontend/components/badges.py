"""Dark-slate SaaS UI pills, KPI cards, header bar, and readable API error banners."""

from datetime import datetime
import html
from typing import Any, Dict, Optional

import streamlit as st

from api_client import ApiError

_QC_PILL_MAP = {
    "PASS": ("pill-pass", "● QC PASS"),
    "WARNING": ("pill-warning", "▲ QC WARNING"),
    "FAIL": ("pill-fail", "✕ QC FAIL"),
    "NOT_RUN": ("pill-neutral", "○ QC NOT RUN"),
}

_APPROVAL_PILL_MAP = {
    "approved": ("pill-pass", "✓ APPROVED"),
    "pending_review": ("pill-blue", "◷ PENDING REVIEW"),
    "needs_revision": ("pill-warning", "↺ NEEDS REVISION"),
    "rejected": ("pill-fail", "✕ REJECTED"),
    "draft": ("pill-neutral", "✎ DRAFT"),
}


def pill_html(css_class: str, label: str) -> str:
    """Render a compact dark-mode translucent status pill span."""
    return f'<span class="pill {css_class}">{html.escape(label)}</span>'


def render_html(markup: str, *, target=None) -> None:
    """Strip indentation before passing HTML to st.markdown so CommonMark never creates <pre> blocks."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    sink = target if target is not None else st
    sink.markdown(cleaned, unsafe_allow_html=True)


badge_html = pill_html


def qc_badge_html(qc_status: str) -> str:
    """Return dark-mode QC status badge HTML."""
    cls, text = _QC_PILL_MAP.get(qc_status, ("pill-neutral", f"QC: {qc_status}"))
    return pill_html(cls, text)


def approval_badge_html(approval_status: str) -> str:
    """Return dark-mode approval status badge HTML."""
    cls, text = _APPROVAL_PILL_MAP.get(
        approval_status, ("pill-neutral", approval_status.upper())
    )
    return pill_html(cls, text)


def render_kpi_card(
    label: str,
    value: Any,
    subtext: str = "",
    *,
    icon: str = "◈",
    accent: str = "",
) -> None:
    """Render an elevated dark-slate KPI card with semantic accent styling."""
    sub_html = f'<div class="kpi-sub">{html.escape(subtext)}</div>' if subtext else ""
    accent_cls = f" kpi-{accent}" if accent else ""
    render_html(
        f"""
        <div class="kpi-card{accent_cls}">
            <div class="kpi-head">
                <span class="kpi-label">{html.escape(label)}</span>
                <span class="kpi-icon">{html.escape(icon)}</span>
            </div>
            <div class="kpi-value">{html.escape(str(value))}</div>
            {sub_html}
        </div>
        """
    )


def _time_greeting() -> str:
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def render_page_header(
    *,
    page_title: str,
    active_business: Optional[Dict[str, Any]],
    backend_online: bool,
    key_prefix: str = "hdr",
) -> None:
    """Render dark command-center header with greeting, date, workspace pill, status pill, and refresh."""
    now_str = datetime.now().strftime("%A, %b %d, %Y")
    greeting = f"{_time_greeting()} · {now_str}"

    ws_pill = (
        pill_html("pill-brand", f"Workspace: {active_business.get('company_name')}")
        if active_business
        else pill_html("pill-warning", "No Workspace Active")
    )
    status_pill = (
        pill_html("pill-pass", "● Backend Online")
        if backend_online
        else pill_html("pill-fail", "● Backend Offline")
    )

    col_main, col_btn = st.columns([6, 1])
    with col_main:
        render_html(
            f"""
            <div class="studio-header">
                <div class="studio-header-left">
                    <div class="studio-greeting">{html.escape(greeting)}</div>
                    <div class="studio-page-title">{html.escape(page_title)}</div>
                </div>
                <div class="studio-header-right">
                    {ws_pill}
                    {status_pill}
                </div>
            </div>
            """
        )
    with col_btn:
        st.markdown("<div style='height: 0.45rem;'></div>", unsafe_allow_html=True)
        if st.button("↻ Refresh", key=f"{key_prefix}_refresh", use_container_width=True):
            st.rerun()


def render_api_error(error: ApiError, *, context: str = "Operation failed") -> None:
    """Display a clean, readable error banner without exposing raw tracebacks."""
    code_hint = f" ({error.error_code})" if error.error_code else ""
    status_hint = f" [HTTP {error.status_code}]" if error.status_code else ""
    st.error(f"**{context}{status_hint}{code_hint}:** {error.message}")
