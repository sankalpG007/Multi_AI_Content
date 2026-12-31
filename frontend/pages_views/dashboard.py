"""Overview (Dashboard): Neo-Brutalist Creator Studio Command Center."""

from collections import Counter
import html
from typing import Any, Dict, List, Optional, Tuple

import altair as alt
import pandas as pd
import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import (
    approval_badge_html,
    brutal_card,
    brutal_hero_banner,
    brutal_kpi_card,
    pill_html,
    qc_badge_html,
    render_api_error,
    render_html,
)
from state import navigate_to

_FORMAT_DISPLAY_SPECS: List[Tuple[str, str, str, str]] = [
    ("Reels", "Reels", "Instagram", "#F04438"),
    ("Carousel posts", "Carousel", "Instagram", "#2B8CFF"),
    ("Stories", "Story", "Instagram", "#FFE033"),
    ("Static posts", "Static Post", "Instagram", "#1ED760"),
    ("Long-form videos", "Long-Form Video", "YouTube", "#161616"),
    ("YouTube Shorts", "YouTube Shorts", "YouTube", "#F04438"),
    ("Community posts", "Community Post", "YouTube", "#2B8CFF"),
]


def _fetch_all_packages(
    client: MarketingStudioApiClient,
    *,
    business_id: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Fetch paginated packages up to 500 items for accurate live statistics."""
    collected: List[Dict[str, Any]] = []
    page = 1
    while page <= 5:
        resp = client.list_content(business_id=business_id, page=page, page_size=100)
        batch = list(resp.get("packages") or [])
        collected.extend(batch)
        total_pages = int(resp.get("total_pages") or 0)
        if page >= total_pages or not batch:
            break
        page += 1
    return collected


def _brand_meta(biz: Dict[str, Any]) -> Dict[str, str]:
    bid = str(biz.get("business_id", ""))
    if bid == "real_estate":
        return {"code": "RE", "avatar": "brand-avatar-re", "domain": "Real Estate"}
    if bid == "numerology":
        return {"code": "NM", "avatar": "brand-avatar-num", "domain": "Numerology"}
    return {"code": bid[:2].upper(), "avatar": "brand-avatar-re", "domain": "Brand"}


def _apply_brutal_chart_theme(chart: alt.TopLevelMixin, *, is_dark: bool = False) -> alt.TopLevelMixin:
    """Style Altair charts for either Royal Blue light cards or Espresso/Gold dark cards."""
    text_color = "#E5D5C0" if is_dark else "#111111"
    grid_color = "rgba(245, 158, 11, 0.14)" if is_dark else "rgba(17, 17, 17, 0.14)"
    domain_color = "rgba(245, 158, 11, 0.35)" if is_dark else "#111111"
    bg_color = "#1C120B" if is_dark else "transparent"
    return (
        chart.configure(background=bg_color)
        .configure_view(strokeWidth=0, fill="transparent")
        .configure_axis(
            labelColor=text_color,
            titleColor=text_color,
            gridColor=grid_color,
            domainColor=domain_color,
            domainWidth=1.5,
            tickColor=domain_color,
            tickWidth=1.5,
            labelFont="Plus Jakarta Sans, sans-serif",
            titleFont="Plus Jakarta Sans, sans-serif",
            labelFontSize=13,
            titleFontSize=13,
            labelFontWeight=600,
            titleFontWeight=700,
            labelLimit=160,
        )
        .configure_legend(
            labelColor=text_color,
            titleColor=text_color,
            labelFont="Plus Jakarta Sans, sans-serif",
            titleFont="Plus Jakarta Sans, sans-serif",
            labelFontSize=13,
            orient="bottom",
            columns=2,
            padding=6,
            symbolType="square",
        )
    )


def render_dashboard(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    channels: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]],
) -> None:
    active_name = (
        str(active_business.get("company_name"))
        if active_business
        else "All Brand Workspaces"
    )
    active_market = (
        str(active_business.get("target_market") or "Pan India")
        if active_business
        else "Pan India"
    )

    active_biz_id = str(active_business.get("business_id", "")) if active_business else ""
    studio_eyebrow = (
        "Real Estate Creator Studio"
        if active_biz_id == "real_estate"
        else ("Numerology Creator Studio" if active_biz_id == "numerology" else "Creator Studio")
    )

    # 1. Top Brand Hero Banner + Animated 3-Step Flow
    brutal_hero_banner(
        title="Your Creator Studio Command Center",
        subtitle=f"Active Workspace: {active_name} ({active_market}) · Fast generation, editable slides, and IST scheduling.",
        eyebrow=studio_eyebrow,
        cta_kicker="END-TO-END STUDIO FLOW",
        cta_title="CREATE · EDIT · PUSH TO AIR →",
        cta_subtitle="Generate platform-ready Reels, Carousels, Stories & Posts with zero technical clutter.",
    )

    # Strict workspace isolation: always scope Overview metrics & Latest Content to active workspace
    filter_biz_id = active_biz_id or None

    try:
        with st.spinner("Loading live studio telemetry..."):
            all_packages = _fetch_all_packages(client, business_id=None)
    except ApiError as exc:
        render_api_error(exc, context="Failed to load dashboard metrics")
        return

    scoped_packages = (
        [p for p in all_packages if p.get("business_id") == filter_biz_id]
        if filter_biz_id
        else all_packages
    )

    approval_counts = Counter(str(p.get("approval_status", "draft")) for p in scoped_packages)
    qc_counts = Counter(str(p.get("qc_status", "NOT_RUN")) for p in scoped_packages)
    draft_count = approval_counts.get("draft", 0)
    pending_count = approval_counts.get("pending_review", 0)
    approved_count = approval_counts.get("approved", 0)
    needs_rev_count = approval_counts.get("needs_revision", 0) + approval_counts.get("rejected", 0)
    qc_fail_count = qc_counts.get("FAIL", 0)

    # 3. Four Color-Blocked Neo-Brutalist KPI Cards
    k1, k2, k3, k4 = st.columns(4, gap="medium")
    with k1:
        brutal_kpi_card(
            label="Total Content",
            value=len(scoped_packages),
            delta_text="All generated scripts & posts",
            bg_color="yellow",
            icon="▤",
        )
    with k2:
        brutal_kpi_card(
            label="Drafts & Pending Review",
            value=draft_count + pending_count,
            delta_text=f"{draft_count} drafts · {pending_count} awaiting sign-off",
            bg_color="blue",
            icon="◷",
        )
    with k3:
        brutal_kpi_card(
            label="Approved Ready to Air",
            value=approved_count,
            delta_text=f"QC Pass: {qc_counts.get('PASS', 0)} packages",
            bg_color="green",
            icon="✓",
        )
    with k4:
        brutal_kpi_card(
            label="Needs Attention",
            value=needs_rev_count + qc_fail_count,
            delta_text=f"{qc_fail_count} QC fails · {needs_rev_count} revisions",
            bg_color="red",
            icon="⚑",
        )

    # 4. Clean 2-Column Main Layout
    col_left, col_right = st.columns([1.55, 1.0], gap="large")

    with col_left:
        brutal_card(
            title="Latest Content",
            subtitle="Recent scripts & social posts — click Open to edit visuals, copy, or review",
            accent_color="blue",
        )
        if not scoped_packages:
            st.info("No content packages created yet. Click **✨ Create New Content** on the right to start!")
        else:
            recent = scoped_packages[:4]
            for pkg in recent:
                pid = str(pkg["id"])
                hook_txt = str(pkg.get("hook") or "")
                hook_short = hook_txt[:135] + ("..." if len(hook_txt) > 135 else "")
                with st.container(border=True):
                    pills = " ".join(
                        [
                            pill_html("pill-brand", str(pkg.get("business_id", ""))),
                            pill_html(
                                "pill-blue",
                                f"{str(pkg.get('platform', '')).title()} · {pkg.get('content_format', '')}",
                            ),
                            qc_badge_html(str(pkg.get("qc_status", "NOT_RUN"))),
                            approval_badge_html(str(pkg.get("approval_status", "draft"))),
                        ]
                    )
                    render_html(
                        f"""
                        <div class="lc-body">
                            <div class="lc-pills">{pills}</div>
                            <div class="lc-title">{html.escape(str(pkg.get('topic', 'Untitled')))}</div>
                            <div class="lc-meta">{html.escape(str(pkg.get('language', '')))} · v{int(pkg.get('version', 1))} · {html.escape(str(pkg.get('created_at', ''))[:10])}</div>
                            <div class="lc-snippet">{html.escape(hook_short)}</div>
                        </div>
                        """
                    )
                    b1, b2 = st.columns(2, gap="small")
                    if b1.button("Open & Edit", key=f"rec_edit_{pid}", type="primary", use_container_width=True):
                        navigate_to("Content Details / Editor", content_id=pid)
                    if b2.button("📅 Schedule", key=f"rec_cal_{pid}", use_container_width=True):
                        navigate_to("Content Calendar", content_id=pid)

        # Channel Performance Snapshot
        brutal_card(
            title="Channel Performance Snapshot",
            subtitle="Instagram & YouTube package output across active formats",
            accent_color="charcoal",
        )
        p_col1, p_col2 = st.columns(2, gap="medium")
        for col, plat, title, icon in (
            (p_col1, "instagram", "Instagram Studio", "📱"),
            (p_col2, "youtube", "YouTube Studio", "🎬"),
        ):
            plat_pkgs = [p for p in scoped_packages if p.get("platform") == plat]
            fmt_counts = Counter(str(p.get("content_format", "")) for p in plat_pkgs)
            fmt_pills = " ".join(
                pill_html("pill-neutral", f"{fmt}: {cnt}")
                for fmt, cnt in sorted(fmt_counts.items())
            ) or pill_html("pill-neutral", "No packages yet")
            with col:
                render_html(
                    f"""
                    <div class="surface-card">
                        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.55rem;">
                            <span style="font-family:'Space Grotesk',sans-serif;font-weight:700;font-size:1.05rem;color:#111111;">{icon} {html.escape(title)}</span>
                            <span class="pill pill-brand">{len(plat_pkgs)} Posts</span>
                        </div>
                        <div style="display:flex;flex-wrap:wrap;gap:0.35rem;">{fmt_pills}</div>
                    </div>
                    """
                )

        if scoped_packages:
            with st.container(border=True):
                render_html(
                    """
                    <div class="chart-head">
                        <div class="chart-title">Content Format Breakdown</div>
                        <div class="chart-subtitle">Package count across Instagram &amp; YouTube formats</div>
                    </div>
                    """
                )
                fmt_counts = Counter(str(p.get("content_format", "")) for p in scoped_packages)
                fmt_rows = [
                    {
                        "Format": display_label,
                        "Platform": plat_label,
                        "Packages": fmt_counts.get(raw_fmt, 0),
                    }
                    for raw_fmt, display_label, plat_label, _ in _FORMAT_DISPLAY_SPECS
                ]
                fmt_df = pd.DataFrame(fmt_rows)
                fmt_order = [item[1] for item in _FORMAT_DISPLAY_SPECS]
                fmt_colors = [item[3] for item in _FORMAT_DISPLAY_SPECS]
                is_num_dark = active_biz_id == "numerology"
                hbar = (
                    alt.Chart(fmt_df)
                    .mark_bar(
                        cornerRadiusTopRight=4,
                        cornerRadiusBottomRight=4,
                        height=22,
                        stroke="rgba(245, 158, 11, 0.35)" if is_num_dark else "#111111",
                        strokeWidth=1.0 if is_num_dark else 1.5,
                    )
                    .encode(
                        y=alt.Y("Format:N", sort=fmt_order, title=None),
                        x=alt.X("Packages:Q", title="Packages", axis=alt.Axis(tickMinStep=1)),
                        color=(
                            alt.value("#F59E0B")
                            if is_num_dark
                            else alt.Color(
                                "Format:N",
                                scale=alt.Scale(domain=fmt_order, range=fmt_colors),
                                legend=None,
                            )
                        ),
                        tooltip=[
                            alt.Tooltip("Format:N", title="Format"),
                            alt.Tooltip("Platform:N", title="Platform"),
                            alt.Tooltip("Packages:Q", title="Packages"),
                        ],
                    )
                    .properties(height=250)
                )
                st.altair_chart(_apply_brutal_chart_theme(hbar, is_dark=is_num_dark), use_container_width=True)

    with col_right:
        # Creator Quick Tools Panel
        brutal_card(
            title="⚡ Creator Quick Tools",
            subtitle="Jump straight to what you need right now",
            accent_color="yellow",
        )
        with st.container(border=True):
            if st.button("✨ Create New Content", type="primary", use_container_width=True, key="hero_create_btn"):
                navigate_to("Create Content")
            if st.button("▤ Open Content Library", use_container_width=True, key="hero_lib_btn"):
                navigate_to("Content Library")
            if st.button("📅 Content Calendar", use_container_width=True, key="dash_quick_calendar"):
                navigate_to("Content Calendar")
            if st.button("📊 Analytics & Insights", use_container_width=True, key="dash_quick_analytics"):
                navigate_to("Analytics & Insights")

        # Brand Safety & Accuracy Guardrails Card (compact 2x2 icon-chip grid)
        guardrails = list((active_business or {}).get("accuracy_guardrails") or [])
        if not guardrails:
            guardrails = ["Verify all claims and pricing against approved company facts."]
        chip_icons = ("🛡", "✓", "📋", "🔒")
        guardrail_chips = "".join(
            f"<div class='guardrail-chip'><span class='guardrail-chip-icon'>{chip_icons[i % 4]}</span>"
            f"<span>{html.escape(str(g))}</span></div>"
            for i, g in enumerate(guardrails[:4])
        )
        knowledge_status = str((active_business or {}).get("verified_knowledge_status") or "Active Brand Rules")
        brutal_card(
            title="🛡️ Brand Safety & Accuracy Guardrails",
            subtitle=f"Verified Rules · {active_name}",
            body_html=(
                f"<div class='guardrail-grid'>{guardrail_chips}</div>"
                f"<div class='guardrail-footer'><span class='bw-pill bw-pill-amber'>⏳ {html.escape(knowledge_status)}</span></div>"
            ),
            accent_color="green",
        )

        # Business Workspace Switcher Cards
        if businesses:
            brutal_card(
                title="🏢 Business Workspaces",
                subtitle="Strict isolation between Real Estate & Numerology",
                accent_color="blue",
            )
            active_id = active_business["business_id"] if active_business else None
            for biz in businesses:
                bid = biz["business_id"]
                meta = _brand_meta(biz)
                biz_pkgs = [p for p in all_packages if p.get("business_id") == bid]
                biz_approved = sum(1 for p in biz_pkgs if p.get("approval_status") == "approved")
                biz_pending = sum(1 for p in biz_pkgs if p.get("approval_status") == "pending_review")
                biz_channels = [c for c in channels if c.get("business_id") == bid]
                platforms_label = " + ".join(
                    sorted({str(c.get("platform", "")).title() for c in biz_channels})
                ) or "Instagram + YouTube"
                is_curr = bid == active_id
                card_cls = "brand-card brand-card-active" if is_curr else "brand-card"
                status_pill_cls = "bw-pill bw-pill-active" if is_curr else "bw-pill bw-pill-inactive"
                status_pill_txt = "✓ Active" if is_curr else "Inactive"
                render_html(
                    f"""
                    <div class="{card_cls}">
                        <div class="brand-card-top">
                            <div class="brand-card-head-left">
                                <div class="brand-avatar {meta['avatar']}">{html.escape(meta['code'])}</div>
                                <div>
                                    <div class="brand-title">{html.escape(biz.get('company_name', bid))}</div>
                                    <div class="brand-subtitle">{html.escape(meta['domain'])} · {html.escape(platforms_label)}</div>
                                </div>
                            </div>
                            <span class="{status_pill_cls}">{status_pill_txt}</span>
                        </div>
                        <div class="brand-stats-row">
                            <div class="brand-stat-box"><div class="brand-stat-num">{len(biz_pkgs)}</div><div class="brand-stat-lbl">Posts</div></div>
                            <div class="brand-stat-box"><div class="brand-stat-num">{biz_pending}</div><div class="brand-stat-lbl">In Review</div></div>
                            <div class="brand-stat-box"><div class="brand-stat-num">{biz_approved}</div><div class="brand-stat-lbl">Approved</div></div>
                        </div>
                    </div>
                    """
                )
                if not is_curr:
                    if st.button("Switch Workspace →", key=f"dash_switch_{bid}", use_container_width=True):
                        from state import WORKSPACE_LABELS, clear_workspace_stale_state
                        clear_workspace_stale_state()
                        st.session_state["selected_workspace_id"] = bid
                        st.session_state["active_business_id"] = bid
                        st.session_state["selected_workspace_label"] = WORKSPACE_LABELS.get(bid, bid)
                        st.rerun()
