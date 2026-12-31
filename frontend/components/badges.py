"""Neo-Brutalist UI pills, hero banners, color-blocked KPI cards, and error banners."""

from datetime import datetime, timedelta, timezone
import html
from typing import Any, Dict, Optional
try:
    from zoneinfo import ZoneInfo
except ImportError:  # pragma: no cover
    ZoneInfo = None  # type: ignore[assignment]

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

_KPI_COLOR_MAP = {
    "yellow": "brutal-kpi-yellow",
    "#FFE033": "brutal-kpi-yellow",
    "amber": "brutal-kpi-yellow",
    "#F59E0B": "brutal-kpi-yellow",
    "blue": "brutal-kpi-blue",
    "#2B8CFF": "brutal-kpi-blue",
    "#06B6D4": "brutal-kpi-blue",
    "#7C6BFF": "brutal-kpi-blue",
    "green": "brutal-kpi-green",
    "#1ED760": "brutal-kpi-green",
    "#10B981": "brutal-kpi-green",
    "red": "brutal-kpi-red",
    "#F04438": "brutal-kpi-red",
    "#F43F5E": "brutal-kpi-red",
    "slate": "brutal-kpi-blue",
}

_CARD_ACCENT_MAP = {
    "yellow": "brutal-bar-yellow",
    "blue": "brutal-bar-blue",
    "green": "brutal-bar-green",
    "red": "brutal-bar-red",
    "charcoal": "brutal-bar-charcoal",
}


def pill_html(css_class: str, label: str) -> str:
    """Render a high-contrast Neo-Brutalist status pill span."""
    return f'<span class="pill {css_class}">{html.escape(label)}</span>'


def render_html(markup: str, *, target=None) -> None:
    """Strip indentation before passing HTML to st.markdown so CommonMark never creates <pre> blocks."""
    cleaned = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    sink = target if target is not None else st
    sink.markdown(cleaned, unsafe_allow_html=True)


badge_html = pill_html


def qc_badge_html(qc_status: str) -> str:
    """Return QC status badge HTML."""
    cls, text = _QC_PILL_MAP.get(qc_status, ("pill-neutral", f"QC: {qc_status}"))
    return pill_html(cls, text)


def approval_badge_html(approval_status: str) -> str:
    """Return approval status badge HTML."""
    cls, text = _APPROVAL_PILL_MAP.get(
        approval_status, ("pill-neutral", approval_status.upper())
    )
    return pill_html(cls, text)


def language_badge_html(language: str) -> str:
    """Return high-contrast Neo-Brutalist language badge HTML for English, Hindi, or Hinglish."""
    cleaned = str(language or "").strip()
    low = cleaned.lower()
    if low == "hinglish":
        return pill_html("pill-brand", "Hinglish")
    if low == "hindi":
        return pill_html("pill-blue", "Hindi")
    if low == "english":
        return pill_html("pill-neutral", "English")
    return pill_html("pill-neutral", cleaned or "Unknown")


def brutal_hero_banner(
    title: str,
    subtitle: str,
    *,
    eyebrow: str = "✦ CREATOR STUDIO",
    cta_kicker: str = "PUBLISHING WORKFLOW",
    cta_title: str = "CREATE · REVIEW · SCHEDULE · AIR →",
    cta_subtitle: str = "Write brand-safe scripts, run QC checks, schedule in IST, and track live wins.",
) -> None:
    """Render the brand hero banner paired with an animated 3-step End-to-End Studio Flow card."""
    render_html(
        f"""
        <div class="brutal-hero-grid">
            <div class="brutal-hero-main">
                <span class="brutal-hero-eyebrow">{html.escape(eyebrow)}</span>
                <div class="brutal-hero-title">{html.escape(title)}</div>
                <div class="brutal-hero-subtitle">{html.escape(subtitle)}</div>
            </div>
            <div class="brutal-hero-cta">
                <div class="brutal-hero-cta-kicker">{html.escape(cta_kicker)}</div>
                <div class="flow-steps-row">
                    <span class="flow-step-chip"><strong>1.</strong> CREATE</span>
                    <span class="flow-arrow">→</span>
                    <span class="flow-step-chip"><strong>2.</strong> EDIT</span>
                    <span class="flow-arrow flow-arrow-delay">→</span>
                    <span class="flow-step-chip flow-step-final"><strong>3.</strong> PUSH TO AIR</span>
                </div>
                <div class="brutal-hero-cta-sub">{html.escape(cta_subtitle)}</div>
            </div>
        </div>
        """
    )


def brutal_kpi_card(
    label: str,
    value: Any,
    delta_text: str = "",
    bg_color: str = "yellow",
    icon: str = "◈",
) -> None:
    """Render a color-blocked Neo-Brutalist KPI card with 38px bold numbers."""
    color_cls = _KPI_COLOR_MAP.get(str(bg_color).strip(), "brutal-kpi-yellow")
    delta_html = (
        f'<div class="brutal-kpi-delta">{html.escape(delta_text)}</div>'
        if delta_text
        else ""
    )
    render_html(
        f"""
        <div class="brutal-kpi {color_cls}">
            <div class="brutal-kpi-head">
                <span class="brutal-kpi-label">{html.escape(label)}</span>
                <span class="brutal-kpi-icon">{html.escape(icon)}</span>
            </div>
            <div class="brutal-kpi-value">{html.escape(str(value))}</div>
            {delta_html}
        </div>
        """
    )


def brutal_card(
    title: str,
    subtitle: str = "",
    body_html: str = "",
    accent_color: str = "yellow",
) -> None:
    """Render a bordered Neo-Brutalist card with an accented header bar."""
    bar_cls = _CARD_ACCENT_MAP.get(str(accent_color).strip().lower(), "brutal-bar-yellow")
    sub_html = f'<div class="brutal-card-sub">{html.escape(subtitle)}</div>' if subtitle else ""
    body_section = f'<div class="brutal-card-body">{body_html}</div>' if body_html else ""
    render_html(
        f"""
        <div class="brutal-card">
            <div class="brutal-card-bar {bar_cls}">
                <div>
                    <div class="brutal-card-title">{html.escape(title)}</div>
                    {sub_html}
                </div>
            </div>
            {body_section}
        </div>
        """
    )


def render_kpi_card(
    label: str,
    value: Any,
    subtext: str = "",
    *,
    icon: str = "◈",
    accent: str = "",
) -> None:
    """Backward-compatible wrapper mapping legacy KPI calls to brutal_kpi_card."""
    brutal_kpi_card(
        label=label,
        value=value,
        delta_text=subtext,
        bg_color=accent or "yellow",
        icon=icon,
    )


def _now_ist() -> datetime:
    """Return current datetime in India Standard Time (UTC+05:30)."""
    if ZoneInfo is not None:
        try:
            return datetime.now(ZoneInfo("Asia/Kolkata"))
        except Exception:
            pass
    return datetime.now(timezone(timedelta(hours=5, minutes=30)))


def _time_greeting(now: Optional[datetime] = None) -> str:
    hour = (now or _now_ist()).hour
    if 5 <= hour < 12:
        return "Good morning"
    if 12 <= hour < 17:
        return "Good afternoon"
    if 17 <= hour < 21:
        return "Good evening"
    return "Good night"


def render_page_header(
    *,
    page_title: str,
    active_business: Optional[Dict[str, Any]],
    backend_online: bool,
    key_prefix: str = "hdr",
) -> None:
    """Render studio top bar with IST greeting, workspace badge, API status, and refresh."""
    now_ist = _now_ist()
    now_str = now_ist.strftime("%A, %b %d, %Y")
    greeting = f"{_time_greeting(now_ist)} · {now_str} IST"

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
        st.markdown("<div style='height: 0.7rem;'></div>", unsafe_allow_html=True)
        if st.button("↻ Refresh", key=f"{key_prefix}_refresh", use_container_width=True):
            st.rerun()


def render_api_error(error: ApiError, *, context: str = "Operation failed") -> None:
    """Display a clear, readable error banner without exposing raw tracebacks."""
    code_hint = f" ({error.error_code})" if error.error_code else ""
    status_hint = f" [HTTP {error.status_code}]" if error.status_code else ""
    st.error(f"**{context}{status_hint}{code_hint}:** {error.message}")
