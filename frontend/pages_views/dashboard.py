"""Overview (Dashboard): SaaS Marketing Command Center with dark-slate Altair telemetry."""

from collections import Counter
import html
from typing import Any, Dict, List, Optional, Tuple

import altair as alt
import pandas as pd
import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import (
    approval_badge_html,
    pill_html,
    qc_badge_html,
    render_api_error,
    render_html,
    render_kpi_card,
)
from state import navigate_to

_PIPELINE_STATUS_SPECS: List[Tuple[str, str]] = [
    ("Draft", "#7C6BFF"),
    ("Pending Review", "#06B6D4"),
    ("Approved", "#10B981"),
    ("Needs Revision", "#F59E0B"),
]

_QC_STATUS_SPECS: List[Tuple[str, str]] = [
    ("QC Pass", "#10B981"),
    ("QC Warning", "#F59E0B"),
    ("QC Fail", "#F43F5E"),
    ("Not Run", "#64748B"),
]

_FORMAT_DISPLAY_SPECS: List[Tuple[str, str, str, str]] = [
    ("Reels", "Reels", "Instagram", "#7C6BFF"),
    ("Carousel posts", "Carousel", "Instagram", "#06B6D4"),
    ("Stories", "Story", "Instagram", "#10B981"),
    ("Static posts", "Static Post", "Instagram", "#F59E0B"),
    ("Long-form videos", "Long-Form Video", "YouTube", "#8B5CF6"),
    ("YouTube Shorts", "YouTube Shorts", "YouTube", "#F43F5E"),
    ("Community posts", "Community Post", "YouTube", "#38BDF8"),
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


def _apply_dark_chart_theme(chart: alt.TopLevelMixin) -> alt.TopLevelMixin:
    """Style Altair charts transparently for elevated #131926 dark-slate cards."""
    return (
        chart.configure(background="transparent")
        .configure_view(strokeWidth=0, fill="transparent")
        .configure_axis(
            labelColor="#94A3B8",
            titleColor="#CBD5E1",
            gridColor="rgba(148, 163, 184, 0.12)",
            domainColor="rgba(148, 163, 184, 0.22)",
            tickColor="rgba(148, 163, 184, 0.22)",
            labelFont="Inter, sans-serif",
            titleFont="Plus Jakarta Sans, Inter, sans-serif",
            labelFontSize=12,
            titleFontSize=12,
        )
        .configure_legend(
            labelColor="#CBD5E1",
            titleColor="#94A3B8",
            labelFont="Inter, sans-serif",
            titleFont="Plus Jakarta Sans, Inter, sans-serif",
            orient="bottom",
            columns=2,
            padding=6,
            symbolType="circle",
        )
    )


def _chart_card_header(title: str, subtitle: str) -> None:
    render_html(
        f"""
        <div class="chart-head">
            <div class="chart-title">{html.escape(title)}</div>
            <div class="chart-subtitle">{html.escape(subtitle)}</div>
        </div>
        """
    )


def _render_donut_chart(
    *,
    rows: List[Dict[str, Any]],
    category_col: str,
    domain: List[str],
    color_range: List[str],
    total_count: int,
) -> alt.TopLevelMixin:
    df = pd.DataFrame(rows)
    base = alt.Chart(df)
    arcs = base.mark_arc(
        innerRadius=55,
        outerRadius=94,
        padAngle=0.03,
        cornerRadius=5,
    ).encode(
        theta=alt.Theta("Packages:Q", stack=True),
        color=alt.Color(
            f"{category_col}:N",
            scale=alt.Scale(domain=domain, range=color_range),
            legend=alt.Legend(title=None),
        ),
        tooltip=[
            alt.Tooltip(f"{category_col}:N", title="Status"),
            alt.Tooltip("Packages:Q", title="Packages"),
            alt.Tooltip("Share:N", title="Share"),
        ],
    )
    center_label = (
        alt.Chart(pd.DataFrame([{"total": f"{total_count}"}]))
        .mark_text(
            fontSize=24,
            fontWeight="bold",
            font="Plus Jakarta Sans, Inter, sans-serif",
            color="#F8FAFC",
            dy=-6,
        )
        .encode(text="total:N")
    )
    center_sub = (
        alt.Chart(pd.DataFrame([{"label": "Total"}]))
        .mark_text(
            fontSize=11,
            font="Inter, sans-serif",
            color="#94A3B8",
            dy=14,
        )
        .encode(text="label:N")
    )
    layered = alt.layer(arcs, center_label, center_sub).properties(height=255)
    return _apply_dark_chart_theme(layered)


def _render_telemetry_section(
    *,
    scoped_packages: List[Dict[str, Any]],
    businesses: List[Dict[str, Any]],
    approval_counts: Counter,
    qc_counts: Counter,
) -> None:
    st.markdown("### Analytics & Content Telemetry")
    total_scoped = len(scoped_packages)

    row1_left, row1_right = st.columns(2, gap="large")
    with row1_left:
        with st.container(border=True):
            _chart_card_header(
                "Content Pipeline Status",
                "Distribution across authoring, review, approved, and revision states",
            )
            if total_scoped == 0:
                st.info("No packages in the selected scope yet. Create content to populate pipeline status.")
            else:
                pipeline_map = {
                    "Draft": approval_counts.get("draft", 0),
                    "Pending Review": approval_counts.get("pending_review", 0),
                    "Approved": approval_counts.get("approved", 0),
                    "Needs Revision": approval_counts.get("needs_revision", 0)
                    + approval_counts.get("rejected", 0),
                }
                pipeline_rows = [
                    {
                        "Status": label,
                        "Packages": pipeline_map[label],
                        "Share": f"{(pipeline_map[label] / total_scoped * 100):.1f}%",
                    }
                    for label, _ in _PIPELINE_STATUS_SPECS
                ]
                chart1 = _render_donut_chart(
                    rows=pipeline_rows,
                    category_col="Status",
                    domain=[s[0] for s in _PIPELINE_STATUS_SPECS],
                    color_range=[s[1] for s in _PIPELINE_STATUS_SPECS],
                    total_count=total_scoped,
                )
                st.altair_chart(chart1, use_container_width=True)

    with row1_right:
        with st.container(border=True):
            _chart_card_header(
                "Quality Control Health Split",
                "Deterministic & Gemini qualitative readiness across active packages",
            )
            if total_scoped == 0:
                st.info("No packages in the selected scope yet. Run Quality Control to view QC health.")
            else:
                qc_map = {
                    "QC Pass": qc_counts.get("PASS", 0),
                    "QC Warning": qc_counts.get("WARNING", 0),
                    "QC Fail": qc_counts.get("FAIL", 0),
                    "Not Run": qc_counts.get("NOT_RUN", 0),
                }
                qc_rows = [
                    {
                        "QC Status": label,
                        "Packages": qc_map[label],
                        "Share": f"{(qc_map[label] / total_scoped * 100):.1f}%",
                    }
                    for label, _ in _QC_STATUS_SPECS
                ]
                chart2 = _render_donut_chart(
                    rows=qc_rows,
                    category_col="QC Status",
                    domain=[s[0] for s in _QC_STATUS_SPECS],
                    color_range=[s[1] for s in _QC_STATUS_SPECS],
                    total_count=total_scoped,
                )
                st.altair_chart(chart2, use_container_width=True)

    row2_left, row2_right = st.columns(2, gap="large")
    with row2_left:
        with st.container(border=True):
            _chart_card_header(
                "Brand & Channel Output Comparison",
                "Real Estate vs. Numerology volume split across Instagram and YouTube",
            )
            if total_scoped == 0:
                st.info("No brand or channel output recorded for the selected scope yet.")
            else:
                brand_label_map = {
                    "real_estate": "Real Estate",
                    "numerology": "Numerology",
                }
                for biz in businesses:
                    bid = str(biz.get("business_id", ""))
                    brand_label_map.setdefault(bid, str(biz.get("company_name", bid)))

                scoped_biz_ids = sorted({str(p.get("business_id", "")) for p in scoped_packages})
                # Show both core brands in "All Brands Overview", or the single filtered brand when scoped.
                compare_ids = (
                    ["real_estate", "numerology"]
                    if len(scoped_biz_ids) > 1 or set(scoped_biz_ids) == {"real_estate", "numerology"}
                    else scoped_biz_ids
                )
                channel_counts = Counter(
                    (str(p.get("business_id", "")), str(p.get("platform", "")).lower())
                    for p in scoped_packages
                )
                brand_rows: List[Dict[str, Any]] = []
                for bid in compare_ids:
                    b_label = brand_label_map.get(bid, bid)
                    for plat_key, plat_label in (("instagram", "Instagram"), ("youtube", "YouTube")):
                        brand_rows.append(
                            {
                                "Brand": b_label,
                                "Platform": plat_label,
                                "Packages": channel_counts.get((bid, plat_key), 0),
                            }
                        )
                brand_df = pd.DataFrame(brand_rows)
                grouped_bars = (
                    alt.Chart(brand_df)
                    .mark_bar(cornerRadiusTopLeft=6, cornerRadiusTopRight=6, size=34)
                    .encode(
                        x=alt.X("Brand:N", title=None, axis=alt.Axis(labelAngle=0)),
                        xOffset=alt.XOffset("Platform:N"),
                        y=alt.Y("Packages:Q", title="Packages", axis=alt.Axis(tickMinStep=1)),
                        color=alt.Color(
                            "Platform:N",
                            scale=alt.Scale(
                                domain=["Instagram", "YouTube"],
                                range=["#7C6BFF", "#06B6D4"],
                            ),
                            legend=alt.Legend(title=None),
                        ),
                        tooltip=[
                            alt.Tooltip("Brand:N", title="Brand"),
                            alt.Tooltip("Platform:N", title="Platform"),
                            alt.Tooltip("Packages:Q", title="Packages"),
                        ],
                    )
                    .properties(height=265)
                )
                st.altair_chart(_apply_dark_chart_theme(grouped_bars), use_container_width=True)

    with row2_right:
        with st.container(border=True):
            _chart_card_header(
                "Content Format Breakdown",
                "Package count across all 7 Instagram and YouTube content formats",
            )
            if total_scoped == 0:
                st.info("No content formats generated yet in the selected scope.")
            else:
                fmt_counts = Counter(str(p.get("content_format", "")) for p in scoped_packages)
                fmt_rows = [
                    {
                        "Format": display_label,
                        "Platform": plat_label,
                        "Packages": fmt_counts.get(raw_fmt, 0),
                        "Color": hex_color,
                    }
                    for raw_fmt, display_label, plat_label, hex_color in _FORMAT_DISPLAY_SPECS
                ]
                fmt_df = pd.DataFrame(fmt_rows)
                fmt_order = [item[1] for item in _FORMAT_DISPLAY_SPECS]
                fmt_colors = [item[3] for item in _FORMAT_DISPLAY_SPECS]
                hbar = (
                    alt.Chart(fmt_df)
                    .mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6, height=20)
                    .encode(
                        y=alt.Y("Format:N", sort=fmt_order, title=None),
                        x=alt.X("Packages:Q", title="Packages", axis=alt.Axis(tickMinStep=1)),
                        color=alt.Color(
                            "Format:N",
                            scale=alt.Scale(domain=fmt_order, range=fmt_colors),
                            legend=None,
                        ),
                        tooltip=[
                            alt.Tooltip("Format:N", title="Format"),
                            alt.Tooltip("Platform:N", title="Platform"),
                            alt.Tooltip("Packages:Q", title="Packages"),
                        ],
                    )
                    .properties(height=265)
                )
                st.altair_chart(_apply_dark_chart_theme(hbar), use_container_width=True)


def render_dashboard(
    *,
    client: MarketingStudioApiClient,
    businesses: List[Dict[str, Any]],
    channels: List[Dict[str, Any]],
    active_business: Optional[Dict[str, Any]],
) -> None:
    # Welcome Command Center Hero
    hero_l, hero_r = st.columns([4, 1.3])
    with hero_l:
        render_html(
            """
            <div class="hero-banner">
                <span class="hero-eyebrow">✦ AI Marketing Studio</span>
                <div class="hero-title">Your Marketing Command Center</div>
                <p class="hero-subtitle">Create, organize and manage intelligent content across your brands.</p>
            </div>
            """
        )
    with hero_r:
        st.markdown("<div style='height:1.15rem;'></div>", unsafe_allow_html=True)
        if st.button("✦ Create Content", type="primary", use_container_width=True, key="hero_create_btn"):
            navigate_to("Create Content")
        if st.button("▤ Open Library", type="secondary", use_container_width=True, key="hero_lib_btn"):
            navigate_to("Content Library")

    # Beginner 4-Step Visual Flowchart (visible by default, collapsible anytime)
    with st.expander("✦ How to Use This Studio — 4 Simple Steps", expanded=True):
        render_html(
            """
            <div class="flowchart-row">
                <div class="flow-step">
                    <div class="flow-title"><span class="flow-badge">1</span> Create Content</div>
                    <div class="flow-desc">Choose your brand, platform &amp; topic to generate a ready-to-use script or post.</div>
                </div>
                <div class="flow-arrow">→</div>
                <div class="flow-step flow-step-2">
                    <div class="flow-title"><span class="flow-badge">2</span> Edit &amp; Polish</div>
                    <div class="flow-desc">Tweak wording, switch English/Hindi, or regenerate any single section.</div>
                </div>
                <div class="flow-arrow">→</div>
                <div class="flow-step flow-step-3">
                    <div class="flow-title"><span class="flow-badge">3</span> Quality Check</div>
                    <div class="flow-desc">Run a 1-click safety &amp; brand accuracy check before publishing.</div>
                </div>
                <div class="flow-arrow">→</div>
                <div class="flow-step flow-step-4">
                    <div class="flow-title"><span class="flow-badge">4</span> Approve Content</div>
                    <div class="flow-desc">Review the final post and click "Approve" to mark it ready to publish.</div>
                </div>
            </div>
            """
        )

    scope_col, _ = st.columns([3, 3])
    with scope_col:
        scope = st.radio(
            "Metrics Scope",
            options=["All Brands Overview", "Active Workspace Only"],
            horizontal=True,
            label_visibility="collapsed",
        )

    filter_biz_id = (
        active_business["business_id"]
        if (scope == "Active Workspace Only" and active_business is not None)
        else None
    )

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
    needs_rev_count = approval_counts.get("needs_revision", 0) + approval_counts.get("rejected", 0)

    # 5 Core KPIs
    k1, k2, k3, k4, k5 = st.columns(5)
    with k1:
        render_kpi_card("Total Content", len(scoped_packages), "All generated packages", icon="▤")
    with k2:
        render_kpi_card("Drafts", approval_counts.get("draft", 0), "In editing / authoring", icon="✎", accent="slate")
    with k3:
        render_kpi_card("Pending Review", approval_counts.get("pending_review", 0), "Awaiting human decision", icon="◷", accent="blue")
    with k4:
        render_kpi_card("Approved", approval_counts.get("approved", 0), "Ready for manual publish", icon="✓", accent="green")
    with k5:
        render_kpi_card("Needs Revision", needs_rev_count, "Revision or rejected", icon="↺", accent="amber")

    # Compact QC Health Strip
    qc_pills = " ".join(
        [
            pill_html("pill-pass", f"QC PASS: {qc_counts.get('PASS', 0)}"),
            pill_html("pill-warning", f"QC WARNING: {qc_counts.get('WARNING', 0)}"),
            pill_html("pill-fail", f"QC FAIL: {qc_counts.get('FAIL', 0)}"),
            pill_html("pill-neutral", f"NOT RUN: {qc_counts.get('NOT_RUN', 0)}"),
        ]
    )
    render_html(
        f'<div class="surface-card" style="display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:0.6rem;">'
        f'<span style="font-weight:700;font-size:0.86rem;color:#F8FAFC;">Quality Control Pipeline</span>'
        f'<div>{qc_pills}</div></div>'
    )

    # Interactive Altair Telemetry Section
    _render_telemetry_section(
        scoped_packages=scoped_packages,
        businesses=businesses,
        approval_counts=approval_counts,
        qc_counts=qc_counts,
    )

    # Business Workspace Showcase (Two Large Visual Cards)
    st.markdown("### Business Workspaces")
    if businesses:
        b_cols = st.columns(len(businesses))
        active_id = active_business["business_id"] if active_business else None
        for idx, biz in enumerate(businesses):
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
            status_pill = (
                pill_html("pill-brand", "✓ Active Workspace")
                if is_curr
                else pill_html("pill-neutral", "Inactive in Sidebar")
            )

            with b_cols[idx]:
                render_html(
                    f"""
                    <div class="{card_cls}">
                        <div class="brand-card-top">
                            <div style="display:flex;gap:0.8rem;align-items:center;">
                                <div class="brand-avatar {meta['avatar']}">{html.escape(meta['code'])}</div>
                                <div>
                                    <div class="brand-title">{html.escape(biz.get('company_name', bid))}</div>
                                    <div style="font-size:0.8rem;color:#94A3B8;">ID: <code>{html.escape(bid)}</code></div>
                                </div>
                            </div>
                            {status_pill}
                        </div>
                        <div class="brand-tags">
                            {pill_html("pill-brand", meta["domain"])}
                            {pill_html("pill-blue", platforms_label)}
                            {pill_html("pill-neutral", str(biz.get("target_market", "Pan India")))}
                        </div>
                        <div class="brand-stats-row">
                            <div><div class="brand-stat-num">{len(biz_pkgs)}</div><div class="brand-stat-lbl">Packages</div></div>
                            <div><div class="brand-stat-num">{biz_pending}</div><div class="brand-stat-lbl">In Review</div></div>
                            <div><div class="brand-stat-num">{biz_approved}</div><div class="brand-stat-lbl">Approved</div></div>
                        </div>
                    </div>
                    """
                )
                if not is_curr:
                    if st.button("Switch Workspace →", key=f"dash_switch_{bid}", use_container_width=True):
                        st.session_state["active_business_id"] = bid
                        st.rerun()

    # Platform Activity Section (Instagram & YouTube)
    st.markdown("### Platform Activity")
    p_col1, p_col2 = st.columns(2)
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
                    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.5rem;">
                        <span style="font-weight:700;font-size:1rem;color:#F8FAFC;">{icon} {html.escape(title)}</span>
                        <span style="font-size:1.35rem;font-weight:800;color:#7C6BFF;">{len(plat_pkgs)}</span>
                    </div>
                    <div>{fmt_pills}</div>
                </div>
                """
            )

    # Recent Content Section (Visual Cards)
    st.markdown("### Recent Content")
    if not scoped_packages:
        st.info("No content packages generated yet. Click **✦ Create Content** to generate your first package.")
        return

    recent = scoped_packages[:6]
    for idx in range(0, len(recent), 2):
        cols = st.columns(2)
        for offset in range(2):
            if idx + offset >= len(recent):
                continue
            pkg = recent[idx + offset]
            with cols[offset]:
                with st.container(border=True):
                    pills = " ".join(
                        [
                            pill_html("pill-brand", str(pkg.get("business_id", ""))),
                            pill_html("pill-blue", f"{str(pkg.get('platform', '')).title()} · {pkg.get('content_format', '')}"),
                            qc_badge_html(str(pkg.get("qc_status", "NOT_RUN"))),
                            approval_badge_html(str(pkg.get("approval_status", "draft"))),
                        ]
                    )
                    st.markdown(pills, unsafe_allow_html=True)
                    st.markdown(f"**{pkg.get('topic', 'Untitled')}**")
                    st.caption(
                        f"{pkg.get('language', '')} · v{pkg.get('version', 1)} · {str(pkg.get('created_at', ''))[:10]}"
                    )
                    st.write((pkg.get("hook") or "")[:130] + ("..." if len(pkg.get("hook") or "") > 130 else ""))
                    b1, b2, b3 = st.columns(3)
                    if b1.button("Open / Edit", key=f"rec_edit_{pkg['id']}", use_container_width=True):
                        navigate_to("Content Details / Editor", content_id=pkg["id"])
                    if b2.button("Run QC", key=f"rec_qc_{pkg['id']}", use_container_width=True):
                        navigate_to("Quality Control", content_id=pkg["id"])
                    if b3.button("Review", key=f"rec_app_{pkg['id']}", use_container_width=True):
                        navigate_to("Approval Center", content_id=pkg["id"])
