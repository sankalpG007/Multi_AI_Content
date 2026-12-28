"""Analytics & Insights Dashboard + Strategy Agent Winning-Topics Feedback Loop."""

import html
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import (
    brutal_card,
    brutal_kpi_card,
    pill_html,
    render_api_error,
    render_html,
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
    """Render Neo-Brutalist post analytics KPIs, Strategy Agent feedback loop, and metric logger."""
    active_bid = str((active_business or {}).get("business_id") or "")
    active_name = str((active_business or {}).get("company_name") or active_bid or "Workspace")

    brutal_card(
        title="📈 Analytics & Insights",
        subtitle=f"Track real post performance for {active_name} and feed winning topics back into your Strategy Agent.",
        accent_color="yellow",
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

    # 1. Color-Blocked KPI Summary Strip
    k_cols = st.columns(4, gap="medium")
    with k_cols[0]:
        brutal_kpi_card(
            label="Total Views",
            value=f"{int(overview.get('total_views', 0)):,}",
            delta_text=f"{int(overview.get('total_posts_tracked', 0))} tracked posts",
            bg_color="yellow",
            icon="👁",
        )
    with k_cols[1]:
        brutal_kpi_card(
            label="Total Reach",
            value=f"{int(overview.get('total_reach', 0)):,}",
            delta_text="Unique accounts reached",
            bg_color="blue",
            icon="📡",
        )
    with k_cols[2]:
        brutal_kpi_card(
            label="Total Engagements",
            value=f"{int(overview.get('total_engagements', 0)):,}",
            delta_text="Likes + comments + saves + shares",
            bg_color="green",
            icon="💬",
        )
    with k_cols[3]:
        brutal_kpi_card(
            label="Avg Engagement Rate",
            value=f"{float(overview.get('avg_engagement_rate', 0.0)):.2f}%",
            delta_text="Across tracked posts",
            bg_color="red",
            icon="📈",
        )

    # 2. Prominent Strategy Agent Feedback Loop Card
    summary_text = str(overview.get("strategy_feedback_summary") or "").strip()
    if not summary_text:
        summary_text = (
            "No post performance metrics logged yet for this workspace. "
            "Log results on published posts to feed winning formats and topics into the Strategy Agent."
        )

    with st.container(border=True):
        brutal_card(
            title="🧠 Strategy Agent Feedback Loop",
            subtitle="Auto-injected into Strategy Agent prompts for this workspace",
            body_html=f"<div style='font-size:16.5px;font-weight:600;color:#111111;'>{html.escape(summary_text)}</div>",
            accent_color="charcoal",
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
                    <div class="surface-card">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">
                            <span style="font-family:'Space Grotesk',sans-serif;font-weight:700;color:#111111;font-size:1.05rem;">
                                {html.escape(str(row.get('channel_id') or ''))}
                            </span>
                            {pill_html(plat_pill_cls, plat_label)}
                        </div>
                        <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:0.5rem;margin-top:0.8rem;background:#FAF8F2;border:2px solid #111111;border-radius:12px;padding:0.7rem;">
                            <div>
                                <div style="font-size:0.78rem;font-weight:700;color:#27272A;text-transform:uppercase;">Posts</div>
                                <div style="font-size:1.2rem;font-weight:700;color:#111111;">{int(row.get('posts_tracked', 0))}</div>
                            </div>
                            <div>
                                <div style="font-size:0.78rem;font-weight:700;color:#27272A;text-transform:uppercase;">Views</div>
                                <div style="font-size:1.2rem;font-weight:700;color:#111111;">{int(row.get('total_views', 0)):,}</div>
                            </div>
                            <div>
                                <div style="font-size:0.78rem;font-weight:700;color:#27272A;text-transform:uppercase;">Engagements</div>
                                <div style="font-size:1.2rem;font-weight:700;color:#111111;">{int(row.get('total_engagements', 0)):,}</div>
                            </div>
                            <div>
                                <div style="font-size:0.78rem;font-weight:700;color:#27272A;text-transform:uppercase;">Avg ER</div>
                                <div style="font-size:1.2rem;font-weight:700;color:#111111;">{float(row.get('avg_engagement_rate', 0.0)):.2f}%</div>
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
                    <div class="surface-card">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;flex-wrap:wrap;">
                            <div style="font-family:'Space Grotesk',sans-serif;font-weight:700;color:#111111;font-size:1.05rem;">
                                #{rank} {html.escape(str(post.get('title') or post.get('content_id') or ''))}
                            </div>
                            {pill_html("pill-pass", f"{float(post.get('engagement_rate', 0.0)):.2f}% ER")}
                        </div>
                        <div style="font-size:0.92rem;font-weight:600;color:#27272A;margin-top:0.3rem;">
                            {html.escape(str(post.get('platform') or '').capitalize())} · {html.escape(str(post.get('content_format') or ''))} · {int(post.get('views', 0)):,} views · {int(post.get('reach', 0)):,} reach
                        </div>
                        <div style="font-size:0.96rem;color:#111111;margin-top:0.35rem;">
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
                    <div class="surface-card">
                        <div style="display:flex;align-items:center;justify-content:space-between;gap:0.5rem;">
                            <span style="font-family:'Space Grotesk',sans-serif;font-weight:700;color:#111111;font-size:1.05rem;">
                                {html.escape(str(wf.get('content_format') or 'Unknown Format'))}
                            </span>
                            {pill_html("pill-brand", f"{float(wf.get('avg_engagement_rate', 0.0)):.2f}% Avg ER")}
                        </div>
                        <div style="font-size:0.94rem;font-weight:600;color:#27272A;margin-top:0.35rem;">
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
                "No ready-to-air posts found for this brand yet. Push a post to AIR from Create Content or Content Library first."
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

    # 6. Tracked Metrics History Cards + 1-Click Remove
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
                        f"<div style='font-size:0.95rem;color:#111111;margin-top:0.35rem;'>💡 {html.escape(note)}</div>"
                        if note
                        else ""
                    )
                    render_html(
                        f"""
                        <div>
                            <div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                                <span style="font-family:'Space Grotesk',sans-serif;font-weight:700;color:#111111;font-size:1.05rem;">
                                    {html.escape(title)}
                                </span>
                                {pill_html("pill-blue", plat or "Channel")}
                                {pill_html("pill-pass", f"{er:.2f}% ER")}
                            </div>
                            <div style="font-size:0.94rem;font-weight:600;color:#27272A;margin-top:0.3rem;">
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
