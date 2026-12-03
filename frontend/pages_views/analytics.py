"""Analytics & Insights Dashboard + Strategy Agent Winning-Topics Feedback Loop."""

import html
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import (
    pill_html,
    render_api_error,
    render_html,
    render_kpi_card,
)
from state import navigate_to


def _infer_platform(pkg: Dict[str, Any], channels: Optional[List[Dict[str, Any]]] = None) -> str:
    cid = str(pkg.get("channel_id") or "")
    for ch in channels or []:
        if str(ch.get("channel_id") or "") == cid:
            return str(ch.get("platform") or "").lower()
    if "youtube" in cid.lower():
        return "youtube"
    return "instagram"


def render_analytics(
    *,
    client: MarketingStudioApiClient,
    active_business: Optional[Dict[str, Any]],
    businesses: Optional[List[Dict[str, Any]]] = None,
    channels: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """Render post analytics KPIs, Strategy Agent feedback loop, and metric logger."""
    active_bid = str((active_business or {}).get("business_id") or "")
    active_name = str((active_business or {}).get("company_name") or active_bid or "Workspace")

    render_html(
        f"""
        <div style="margin-bottom:0.85rem;">
            <div style="font-size:1.45rem;font-weight:700;color:#F8FAFC;line-height:1.2;">
                📈 Analytics &amp; Insights
            </div>
            <div style="font-size:0.9rem;color:#94A3B8;margin-top:0.2rem;">
                Track real post performance for {html.escape(active_name)} and feed winning topics back into your Strategy Agent.
            </div>
        </div>
        """
    )

    flash_msg = st.session_state.pop("analytics_flash_msg", None)
    if flash_msg:
        st.success(str(flash_msg))

    scope_choice = st.radio(
        "Analytics Scope",
        options=["Current Workspace", "All Businesses"],
        horizontal=True,
        key="analytics_scope_mode",
        label_visibility="collapsed",
    )
    scoped_bid: Optional[str] = active_bid if (scope_choice == "Current Workspace" and active_bid) else None

    overview: Dict[str, Any] = {}
    metrics: List[Dict[str, Any]] = []
    try:
        overview = client.get_analytics_overview(business_id=scoped_bid) or {}
    except ApiError as exc:
        render_api_error(exc, context="Could not load analytics overview")

    try:
        metrics_payload = client.list_performance_metrics(business_id=scoped_bid) or {}
        metrics = list(metrics_payload.get("metrics") or [])
    except ApiError as exc:
        render_api_error(exc, context="Could not load tracked performance metrics")

    # 1. KPI Summary Strip
    k_cols = st.columns(4, gap="medium")
    with k_cols[0]:
        render_kpi_card(
            "Total Views",
            f"{int(overview.get('total_views', 0)):,}",
            f"{int(overview.get('total_posts_tracked', 0))} tracked posts",
            icon="👁",
            accent="#7C6BFF",
        )
    with k_cols[1]:
        render_kpi_card(
            "Total Reach",
            f"{int(overview.get('total_reach', 0)):,}",
            "Unique accounts reached",
            icon="📡",
            accent="#06B6D4",
        )
    with k_cols[2]:
        render_kpi_card(
            "Total Engagements",
            f"{int(overview.get('total_engagements', 0)):,}",
            "Likes + comments + saves + shares",
            icon="💬",
            accent="#10B981",
        )
    with k_cols[3]:
        render_kpi_card(
            "Avg Engagement Rate",
            f"{float(overview.get('avg_engagement_rate', 0.0)):.2f}%",
            "Across tracked posts",
            icon="📈",
            accent="#F59E0B",
        )

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # 2. Prominent Strategy Agent Feedback Loop Card
    summary_text = str(overview.get("strategy_feedback_summary") or "").strip()
    if not summary_text:
        summary_text = (
            "No post performance metrics logged yet for this workspace. "
            "Log results on published posts to feed winning formats and topics into the Strategy Agent."
        )

    with st.container(border=True):
        render_html(
            f"""
            <div style="
                background: linear-gradient(135deg, rgba(124,107,255,0.16), rgba(6,182,212,0.10));
                border: 1px solid rgba(124,107,255,0.35);
                border-radius: 12px;
                padding: 1rem 1.15rem;
                margin-bottom: 0.65rem;
            ">
                <div style="display:flex;align-items:center;justify-content:space-between;gap:0.75rem;flex-wrap:wrap;">
                    <div style="font-size:1.05rem;font-weight:700;color:#F8FAFC;">
                        🧠 Strategy Agent Feedback Loop
                    </div>
                    {pill_html("pill-brand", "Auto-injected into Strategy")}
                </div>
                <div style="margin-top:0.55rem;font-size:0.92rem;line-height:1.5;color:#E2E8F0;">
                    {html.escape(summary_text)}
                </div>
            </div>
            """
        )
        if st.button(
            "🧭 Run Strategy Using Winning Topics",
            type="primary",
            use_container_width=True,
            key="analytics_run_strategy_btn",
        ):
            st.session_state["gen_creation_mode"] = "Research + Strategy-Backed"
            navigate_to("Research & Strategy")

    # 3. Channel Breakdown (Instagram vs YouTube)
    st.markdown("### 📺 Channel Breakdown")
    channel_rows = list(overview.get("channel_breakdown") or [])
    if not channel_rows:
        st.info("No channel metrics recorded yet. Log post results below to compare Instagram vs YouTube.")
    else:
        ch_cols = st.columns(min(len(channel_rows), 2), gap="medium")
        for idx, row in enumerate(channel_rows):
            plat = str(row.get("platform") or "").lower()
            plat_pill_cls = "pill-brand" if plat == "instagram" else "pill-blue"
            plat_label = plat.capitalize() if plat else "Channel"
            with ch_cols[idx % len(ch_cols)]:
                render_html(
                    f"""
                    <div style="
                        background:#131926;
                        border:1px solid rgba(148,163,184,0.22);
                        border-radius:12px;
                        padding:0.95rem 1.05rem;
                        margin-bottom:0.65rem;
                    ">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">
                            <span style="font-weight:700;color:#F8FAFC;font-size:0.98rem;">
                                {html.escape(str(row.get('channel_id') or ''))}
                            </span>
                            {pill_html(plat_pill_cls, plat_label)}
                        </div>
                        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:0.5rem;margin-top:0.75rem;">
                            <div>
                                <div style="font-size:0.72rem;color:#94A3B8;text-transform:uppercase;">Posts</div>
                                <div style="font-size:1.05rem;font-weight:700;color:#F8FAFC;">{int(row.get('posts_tracked', 0))}</div>
                            </div>
                            <div>
                                <div style="font-size:0.72rem;color:#94A3B8;text-transform:uppercase;">Views</div>
                                <div style="font-size:1.05rem;font-weight:700;color:#F8FAFC;">{int(row.get('total_views', 0)):,}</div>
                            </div>
                            <div>
                                <div style="font-size:0.72rem;color:#94A3B8;text-transform:uppercase;">Engagements</div>
                                <div style="font-size:1.05rem;font-weight:700;color:#F8FAFC;">{int(row.get('total_engagements', 0)):,}</div>
                            </div>
                            <div>
                                <div style="font-size:0.72rem;color:#94A3B8;text-transform:uppercase;">Avg ER</div>
                                <div style="font-size:1.05rem;font-weight:700;color:#10B981;">{float(row.get('avg_engagement_rate', 0.0)):.2f}%</div>
                            </div>
                        </div>
                    </div>
                    """
                )

    # 4. Top-Performing Posts & Winning Formats
    top_col, fmt_col = st.columns([1.35, 1.0], gap="large")
    with top_col:
        st.markdown("### 🏆 Top-Performing Posts")
        top_posts = list(overview.get("top_performing_posts") or [])
        if not top_posts:
            st.info("Top-performing posts will appear here once metrics are logged.")
        else:
            for rank, post in enumerate(top_posts, start=1):
                render_html(
                    f"""
                    <div style="
                        background:#131926;
                        border:1px solid rgba(148,163,184,0.20);
                        border-radius:10px;
                        padding:0.85rem 1rem;
                        margin-bottom:0.55rem;
                    ">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">
                            <div style="font-weight:700;color:#F8FAFC;font-size:0.95rem;">
                                #{rank} {html.escape(str(post.get('title') or post.get('content_id') or ''))}
                            </div>
                            {pill_html("pill-pass", f"{float(post.get('engagement_rate', 0.0)):.2f}% ER")}
                        </div>
                        <div style="font-size:0.8rem;color:#94A3B8;margin-top:0.25rem;">
                            {html.escape(str(post.get('platform') or '').capitalize())} · {html.escape(str(post.get('content_format') or ''))} · {int(post.get('views', 0)):,} views · {int(post.get('reach', 0)):,} reach
                        </div>
                        <div style="font-size:0.83rem;color:#CBD5E1;margin-top:0.35rem;">
                            {html.escape(str(post.get('win_reason') or post.get('topic') or ''))}
                        </div>
                    </div>
                    """
                )

    with fmt_col:
        st.markdown("### 🎯 Winning Formats")
        win_formats = list(overview.get("winning_formats") or [])
        if not win_formats:
            st.info("Winning format benchmarks will appear once posts are tracked.")
        else:
            for wf in win_formats:
                render_html(
                    f"""
                    <div style="
                        background:#131926;
                        border:1px solid rgba(148,163,184,0.20);
                        border-radius:10px;
                        padding:0.85rem 1rem;
                        margin-bottom:0.55rem;
                    ">
                        <div style="display:flex;align-items:center;justify-content:space-between;">
                            <span style="font-weight:700;color:#F8FAFC;">
                                {html.escape(str(wf.get('content_format') or 'Unknown Format'))}
                            </span>
                            {pill_html("pill-brand", f"{float(wf.get('avg_engagement_rate', 0.0)):.2f}% Avg ER")}
                        </div>
                        <div style="font-size:0.82rem;color:#94A3B8;margin-top:0.35rem;">
                            {int(wf.get('posts_tracked', 0))} posts · {int(wf.get('total_views', 0)):,} views · {int(wf.get('total_engagements', 0)):,} engagements
                        </div>
                    </div>
                    """
                )

    # 5. Log / Update Post Metrics Form (Strictly scoped to active/selected business's approved posts)
    st.markdown("### ➕ Log / Update Post Metrics")
    log_bid = scoped_bid or active_bid
    if not log_bid and businesses:
        log_bid = str(businesses[0].get("business_id") or "")

    approved_posts: List[Dict[str, Any]] = []
    if log_bid:
        try:
            content_resp = client.list_content(
                business_id=log_bid,
                approval_status="approved",
                page_size=50,
            )
            if isinstance(content_resp, dict):
                approved_posts = list(content_resp.get("packages") or [])
            elif isinstance(content_resp, list):
                approved_posts = list(content_resp)
        except ApiError as exc:
            render_api_error(exc, context="Could not load approved posts for logging")

    preselected_cid = st.session_state.get("analytics_selected_content_id")
    with st.expander("Log or update metrics for an approved post", expanded=bool(preselected_cid)):
        if not approved_posts:
            st.info(
                "No approved posts found for this brand yet. Approve a post in Approval Center first."
            )
        else:
            post_map: Dict[str, Dict[str, Any]] = {str(p["id"]): p for p in approved_posts if p.get("id")}
            post_ids = list(post_map.keys())
            default_idx = post_ids.index(preselected_cid) if preselected_cid in post_ids else 0

            selected_cid = st.selectbox(
                "Approved Content Package",
                options=post_ids,
                index=default_idx,
                format_func=lambda cid: (
                    f"{post_map[cid].get('title') or post_map[cid].get('topic') or cid} "
                    f"({post_map[cid].get('content_format', '')})"
                ),
                key="analytics_log_content_select",
            )
            chosen_pkg = post_map[selected_cid]
            chosen_platform = _infer_platform(chosen_pkg, channels=channels)

            m1 = st.columns(3, gap="small")
            views = m1[0].number_input("Views", min_value=0, value=0, step=10, key="analytics_log_views")
            reach = m1[1].number_input("Reach", min_value=0, value=0, step=10, key="analytics_log_reach")
            likes = m1[2].number_input("Likes", min_value=0, value=0, step=1, key="analytics_log_likes")

            m2 = st.columns(3, gap="small")
            comments = m2[0].number_input("Comments", min_value=0, value=0, step=1, key="analytics_log_comments")
            saves = m2[1].number_input("Saves", min_value=0, value=0, step=1, key="analytics_log_saves")
            shares = m2[2].number_input("Shares", min_value=0, value=0, step=1, key="analytics_log_shares")

            watch_time_minutes = 0.0
            avg_view_duration_seconds = 0.0
            if chosen_platform == "youtube":
                yt_cols = st.columns(2, gap="small")
                watch_time_minutes = yt_cols[0].number_input(
                    "Watch Time (minutes)",
                    min_value=0.0,
                    value=0.0,
                    step=5.0,
                    key="analytics_log_watch",
                )
                avg_view_duration_seconds = yt_cols[1].number_input(
                    "Avg View Duration (seconds)",
                    min_value=0.0,
                    value=0.0,
                    step=5.0,
                    key="analytics_log_avd",
                )

            performance_note = st.text_input(
                "Win / Learning Note (optional)",
                placeholder="e.g. Clear 3-step RERA checklist earned strong saves",
                key="analytics_log_note",
            )

            if st.button(
                "💾 Save Metrics",
                type="primary",
                use_container_width=True,
                key="analytics_log_save_btn",
            ):
                payload = {
                    "content_id": selected_cid,
                    "business_id": str(chosen_pkg.get("business_id") or log_bid),
                    "channel_id": str(chosen_pkg.get("channel_id") or ""),
                    "views": int(views),
                    "reach": int(reach),
                    "likes": int(likes),
                    "comments": int(comments),
                    "saves": int(saves),
                    "shares": int(shares),
                    "watch_time_minutes": float(watch_time_minutes),
                    "avg_view_duration_seconds": float(avg_view_duration_seconds),
                    "performance_note": performance_note.strip() or None,
                }
                try:
                    saved = client.upsert_performance_metric(payload)
                except ApiError as exc:
                    render_api_error(exc, context="Could not save post metrics")
                else:
                    st.session_state.pop("analytics_selected_content_id", None)
                    st.session_state["analytics_flash_msg"] = (
                        f"✓ Saved metrics ({float(saved.get('engagement_rate', 0.0)):.2f}% ER)."
                    )
                    st.rerun()

    # 6. Tracked Metrics History Table / Cards + 1-Click Remove
    st.markdown("### 📋 Tracked Post Metrics")
    if not metrics:
        st.info("No individual post metrics logged yet.")
    else:
        for row in metrics:
            mid = str(row.get("id") or "")
            row_bid = str(row.get("business_id") or log_bid or active_bid)
            title = str(row.get("content_title") or row.get("topic") or row.get("content_id") or "Untitled Post")
            plat = str(row.get("platform") or "").capitalize()
            fmt = str(row.get("content_format") or "")
            er = float(row.get("engagement_rate") or 0.0)
            note = str(row.get("performance_note") or "").strip()

            with st.container(border=True):
                c_info, c_del = st.columns([4.5, 1.0], gap="medium")
                with c_info:
                    note_html = (
                        f"<div style='font-size:0.82rem;color:#CBD5E1;margin-top:0.35rem;'>💡 {html.escape(note)}</div>"
                        if note
                        else ""
                    )
                    render_html(
                        f"""
                        <div>
                            <div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                                <span style="font-weight:700;color:#F8FAFC;font-size:0.96rem;">
                                    {html.escape(title)}
                                </span>
                                {pill_html("pill-blue", plat or "Channel")}
                                {pill_html("pill-pass", f"{er:.2f}% ER")}
                            </div>
                            <div style="font-size:0.8rem;color:#94A3B8;margin-top:0.3rem;">
                                {html.escape(fmt)} · Views: {int(row.get('views', 0)):,} · Reach: {int(row.get('reach', 0)):,} · Likes: {int(row.get('likes', 0)):,} · Comments: {int(row.get('comments', 0)):,} · Saves: {int(row.get('saves', 0)):,} · Shares: {int(row.get('shares', 0)):,}
                            </div>
                            {note_html}
                        </div>
                        """
                    )
                with c_del:
                    if st.button(
                        "🗑 Remove",
                        use_container_width=True,
                        key=f"analytics_del_{mid}",
                    ):
                        try:
                            client.delete_performance_metric(mid, row_bid)
                        except ApiError as exc:
                            render_api_error(exc, context="Could not delete metric")
                        else:
                            st.session_state["analytics_flash_msg"] = f"Removed metric for '{title}'."
                            st.rerun()
