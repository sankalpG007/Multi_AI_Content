"""Content Calendar: Visual IST schedule planner for approved social media packages."""

from collections import OrderedDict
from datetime import datetime, time as dt_time, timedelta, timezone
import html
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import brutal_card, pill_html, render_api_error, render_html
from state import navigate_to

_IST_FALLBACK = timezone(timedelta(hours=5, minutes=30))

_STATUS_PILLS = {
    "scheduled": ("pill-blue", "◷ Scheduled"),
    "aired": ("pill-pass", "✓ Aired"),
    "cancelled": ("pill-neutral", "✕ Cancelled"),
}


def _ist_tz():
    try:
        return ZoneInfo("Asia/Kolkata")
    except (ZoneInfoNotFoundError, ValueError):
        return _IST_FALLBACK


def _to_ist_dt(raw_ts: Any) -> datetime:
    text = str(raw_ts or "").strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_ist_tz())


def _brand_label(business_id: str, businesses: Optional[List[Dict[str, Any]]]) -> str:
    if businesses:
        for b in businesses:
            if b.get("business_id") == business_id:
                return str(b.get("company_name") or business_id)
    if business_id == "real_estate":
        return "Real Game Changer"
    if business_id == "numerology":
        return "Megha Maurya - Numerology & Astro"
    return business_id


def _channel_badge_label(channel_id: str, platform: str, channels: Optional[List[Dict[str, Any]]]) -> str:
    if channels:
        for ch in channels:
            if ch.get("channel_id") == channel_id:
                plat = str(ch.get("platform") or platform).title()
                url = str(ch.get("account_url") or "")
                handle = url.rstrip("/").split("/")[-1] if url else ""
                return f"{plat} ({handle})" if handle else plat
    return platform.title() or channel_id


def render_content_calendar(
    *,
    client: MarketingStudioApiClient,
    active_business: Optional[Dict[str, Any]],
    businesses: Optional[List[Dict[str, Any]]] = None,
    channels: Optional[List[Dict[str, Any]]] = None,
) -> None:
    flash_msg = st.session_state.pop("calendar_flash_msg", None)
    if flash_msg:
        st.success(flash_msg)

    brutal_card(
        title="📅 Social Media Publishing Calendar (IST)",
        subtitle="Plan human-approved posts in India Standard Time, jump straight to Air Launchpad, or log post performance.",
        accent_color="blue",
    )

    active_biz_id = str(active_business["business_id"]) if active_business else None

    # Scope & status filters
    f_col1, f_col2 = st.columns([2.2, 1.4], gap="medium")
    with f_col1:
        if active_biz_id:
            scope_choice = st.radio(
                "Calendar Brand View",
                options=["Active Workspace", "All Businesses"],
                index=0,
                horizontal=True,
                key="cal_scope_radio",
            )
            filter_biz_id = active_biz_id if scope_choice == "Active Workspace" else None
        else:
            filter_biz_id = None
    with f_col2:
        status_choice = st.selectbox(
            "Filter Status",
            options=["All", "scheduled", "aired", "cancelled"],
            format_func=lambda s: "All Statuses" if s == "All" else s.title(),
            key="cal_status_filter",
        )
        filter_status = None if status_choice == "All" else status_choice

    # ------------------------------------------------------------------
    # Top Quick-Add Bar: Schedule an Approved Post
    # ------------------------------------------------------------------
    try:
        approved_resp = client.list_content(
            business_id=filter_biz_id,
            approval_status="approved",
            page=1,
            page_size=100,
        )
        approved_pkgs = list(approved_resp.get("packages") or [])
    except ApiError as exc:
        render_api_error(exc, context="Could not load approved packages for scheduling")
        approved_pkgs = []

    with st.container(border=True):
        st.markdown("##### ➕ Schedule an Approved Post")
        st.caption(
            "Only human-approved content packages can be added to the publishing calendar (IST)."
        )
        if not approved_pkgs:
            st.info(
                "No approved posts are waiting right now. Approve a draft in Approval Center first, then add it here."
            )
            if st.button("⚑ Open Approval Center", key="cal_goto_approval_empty"):
                navigate_to("Approval Center")
        else:
            pkg_ids = [p["id"] for p in approved_pkgs]
            pkg_map = {p["id"]: p for p in approved_pkgs}
            p_col, d_col, t_col = st.columns([2.4, 1.1, 1.0], gap="medium")
            with p_col:
                chosen_pkg_id = st.selectbox(
                    "Approved Content Package",
                    options=pkg_ids,
                    format_func=lambda pid: (
                        f"{pkg_map[pid]['topic'][:52]} ({pkg_map[pid]['content_format']} · {str(pkg_map[pid]['platform']).title()})"
                    ),
                    key="cal_add_pkg_select",
                )
            with d_col:
                default_date = (datetime.now(_ist_tz()) + timedelta(days=1)).date()
                picked_date = st.date_input(
                    "Publish Date",
                    value=default_date,
                    key="cal_add_date",
                )
            with t_col:
                picked_time = st.time_input(
                    "Publish Time (IST)",
                    value=dt_time(10, 0),
                    key="cal_add_time",
                )

            n_col, b_col = st.columns([3.2, 1.3], gap="medium")
            with n_col:
                add_note = st.text_input(
                    "Schedule Note (Optional)",
                    placeholder="e.g., Pin first comment with RERA checklist link",
                    key="cal_add_note",
                )
            with b_col:
                render_html("<div style='height:1.72rem;'></div>")
                add_clicked = st.button(
                    "📅 Add to Calendar",
                    type="primary",
                    use_container_width=True,
                    key="cal_add_submit_btn",
                )

            if add_clicked and chosen_pkg_id in pkg_map:
                target_pkg = pkg_map[chosen_pkg_id]
                dt_ist = datetime.combine(picked_date, picked_time, tzinfo=_ist_tz())
                sched_payload: Dict[str, Any] = {
                    "business_id": str(target_pkg["business_id"]),
                    "channel_id": str(target_pkg["channel_id"]),
                    "content_id": chosen_pkg_id,
                    "scheduled_for": dt_ist.isoformat(),
                    "timezone_label": "Asia/Kolkata",
                    "created_by": str(target_pkg.get("reviewed_by") or "Content Studio User"),
                }
                if add_note.strip():
                    sched_payload["schedule_note"] = add_note.strip()
                try:
                    client.create_schedule(sched_payload)
                except ApiError as exc:
                    render_api_error(exc, context="Could not add post to calendar")
                else:
                    st.session_state["calendar_flash_msg"] = (
                        f"✓ Added '{target_pkg.get('topic', 'Post')}' for {dt_ist.strftime('%Y-%m-%d %I:%M %p')} IST!"
                    )
                    st.rerun()

    # ------------------------------------------------------------------
    # Visual Calendar & Chronological Queue
    # ------------------------------------------------------------------
    st.markdown("### Upcoming & Scheduled Content")
    try:
        schedules = client.list_schedules(
            business_id=filter_biz_id,
            status=filter_status,
        )
    except ApiError as exc:
        render_api_error(exc, context="Could not load scheduled posts")
        return

    if not schedules:
        st.info(
            "Your calendar queue is empty for the current filter. Schedule any approved post above or from Approval Center."
        )
        return

    grouped: OrderedDict[str, List[tuple[datetime, Dict[str, Any]]]] = OrderedDict()
    for item in schedules:
        try:
            local_dt = _to_ist_dt(item.get("scheduled_for"))
        except (ValueError, TypeError):
            local_dt = datetime.now(_ist_tz())
        date_heading = local_dt.strftime("%Y-%m-%d · %A")
        grouped.setdefault(date_heading, []).append((local_dt, item))

    for date_heading, day_entries in grouped.items():
        render_html(
            f"""
            <div style="margin:0.95rem 0 0.55rem 0;padding:0.55rem 0.9rem;background:#FFE033;border:2px solid #111111;border-radius:10px;box-shadow:3px 3px 0px #111111;display:flex;align-items:center;justify-content:space-between;">
                <strong style="font-family:'Space Grotesk',sans-serif;font-size:1.08rem;color:#111111;">📅 {html.escape(date_heading)}</strong>
                <span class="pill pill-neutral">{len(day_entries)} post{'s' if len(day_entries) != 1 else ''}</span>
            </div>
            """
        )

        for local_dt, sched in day_entries:
            sid = str(sched.get("id", ""))
            cid = str(sched.get("content_id", ""))
            sched_biz = str(sched.get("business_id", ""))
            sched_ch = str(sched.get("channel_id", ""))
            plat = str(sched.get("platform", ""))
            fmt = str(sched.get("content_format", ""))
            lang = str(sched.get("language", ""))
            title = str(sched.get("content_title") or "Approved Post")
            note = str(sched.get("schedule_note") or "").strip()
            status = str(sched.get("status", "scheduled"))

            time_str = local_dt.strftime("%I:%M %p IST")
            brand_name = _brand_label(sched_biz, businesses)
            ch_label = _channel_badge_label(sched_ch, plat, channels)
            status_cls, status_lbl = _STATUS_PILLS.get(status, ("pill-neutral", status.title()))
            brand_pill_cls = "pill-brand" if sched_biz == "real_estate" else "pill-warning"

            with st.container(border=True):
                note_html = (
                    f'<div style="font-size:0.95rem;font-weight:600;color:#27272A;margin-top:0.35rem;">Note: {html.escape(note)}</div>'
                    if note
                    else ""
                )
                render_html(
                    f"""
                    <div style="margin-bottom:0.55rem;">
                        <div style="display:flex;align-items:center;gap:0.4rem;flex-wrap:wrap;margin-bottom:0.35rem;">
                            {pill_html("pill-blue", time_str)}
                            {pill_html(brand_pill_cls, brand_name)}
                            {pill_html("pill-neutral", ch_label)}
                            {pill_html("pill-neutral", fmt)}
                            {pill_html("pill-neutral", lang)}
                            {pill_html(status_cls, status_lbl)}
                        </div>
                        <div style="font-family:'Space Grotesk',sans-serif;font-size:1.15rem;font-weight:700;color:#111111;">
                            {html.escape(title)}
                        </div>
                        {note_html}
                    </div>
                    """
                )

                act_cols = st.columns([1.4, 1.2, 1.1, 0.9], gap="medium")
                with act_cols[0]:
                    if st.button(
                        "🚀 Open in Launchpad",
                        type="primary",
                        use_container_width=True,
                        key=f"cal_launch_{sid}",
                    ):
                        st.session_state["air_launchpad_content_id"] = cid
                        navigate_to("Approval Center", content_id=cid)
                with act_cols[1]:
                    if status != "aired":
                        if st.button(
                            "✓ Mark as Aired",
                            use_container_width=True,
                            key=f"cal_aired_{sid}",
                        ):
                            try:
                                client.update_schedule(
                                    sid,
                                    {"business_id": sched_biz, "status": "aired"},
                                )
                            except ApiError as exc:
                                render_api_error(exc, context="Could not mark as aired")
                            else:
                                st.session_state["calendar_flash_msg"] = f"✓ Marked '{title}' as Aired."
                                st.rerun()
                    else:
                        st.success("✓ Aired")
                with act_cols[2]:
                    if st.button(
                        "📈 Log Results",
                        use_container_width=True,
                        key=f"cal_log_{sid}",
                    ):
                        st.session_state["analytics_selected_content_id"] = cid
                        navigate_to("Analytics & Insights")
                with act_cols[3]:
                    if st.button(
                        "🗑 Remove",
                        use_container_width=True,
                        key=f"cal_remove_{sid}",
                    ):
                        try:
                            client.delete_schedule(sid, sched_biz)
                        except ApiError as exc:
                            render_api_error(exc, context="Could not remove schedule")
                        else:
                            st.session_state["calendar_flash_msg"] = f"Removed '{title}' from calendar."
                            st.rerun()
