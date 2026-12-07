"""Approval Center: Simplified 2-tab workflow ('Ready to Push' & 'Draft') with Air Launchpad, Delete & Scheduling."""

from datetime import datetime, time as dt_time, timedelta, timezone
import html
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import brutal_card, pill_html, qc_badge_html, render_api_error, render_html
from components.content_preview import render_content_preview
from components.media_gallery import render_media_asset_gallery
from state import navigate_to

_IST_TZ = timezone(timedelta(hours=5, minutes=30))

_FALLBACK_SOCIAL_URLS: Dict[tuple[str, str], str] = {
    ("real_estate", "instagram"): "https://www.instagram.com/realestatewithdr.amol/",
    ("real_estate", "youtube"): "https://studio.youtube.com/",
    ("numerology", "instagram"): "https://www.instagram.com/meghamaurya001/",
    ("numerology", "youtube"): "https://studio.youtube.com/",
}


def _default_reviewer_name(business_id: Optional[str]) -> str:
    if business_id == "real_estate":
        return "Dr. Amol Mourya"
    if business_id == "numerology":
        return "Megha Maurya"
    return "Studio Reviewer"


def _brand_display_name(business_id: str, active_business: Optional[Dict[str, Any]]) -> str:
    if active_business and active_business.get("business_id") == business_id:
        return str(active_business.get("company_name") or business_id)
    if business_id == "real_estate":
        return "Real Game Changer by Dr. Amol Mourya"
    if business_id == "numerology":
        return "Megha Maurya - Numerology & Astro"
    return business_id


def _resolve_social_url(
    *,
    pkg: Dict[str, Any],
    active_business: Optional[Dict[str, Any]],
    channels: Optional[List[Dict[str, Any]]],
) -> str:
    bid = str(pkg.get("business_id", ""))
    cid = str(pkg.get("channel_id", ""))
    platform = str(pkg.get("platform", "")).lower()

    if channels:
        for ch in channels:
            if ch.get("channel_id") == cid and ch.get("account_url"):
                return str(ch["account_url"])

    if active_business and active_business.get("business_id") == bid:
        social_accounts = active_business.get("social_accounts") or {}
        if social_accounts.get(platform):
            return str(social_accounts[platform])

    return _FALLBACK_SOCIAL_URLS.get((bid, platform), "https://www.instagram.com/")


def _channel_display_name(
    *,
    pkg: Dict[str, Any],
    channels: Optional[List[Dict[str, Any]]],
) -> str:
    cid = str(pkg.get("channel_id", ""))
    platform = str(pkg.get("platform", "")).title()
    if channels:
        for ch in channels:
            if ch.get("channel_id") == cid:
                url = str(ch.get("account_url") or "")
                handle = url.rstrip("/").split("/")[-1] if url else ""
                if handle:
                    return f"{platform} ({handle})"
    return platform or cid


def _build_download_text(pkg: Dict[str, Any], brand_name: str) -> str:
    tags = " ".join(str(t) for t in (pkg.get("hashtags_or_keywords") or []))
    visuals = "\n".join(f"- {v}" for v in (pkg.get("visual_prompts") or []))
    lines = [
        f"BRAND: {brand_name}",
        f"PLATFORM: {str(pkg.get('platform', '')).title()} | FORMAT: {pkg.get('content_format', '')}",
        f"LANGUAGE: {pkg.get('language', '')}",
        f"TOPIC: {pkg.get('topic', '')}",
        "",
        "--- OPENING HOOK ---",
        str(pkg.get("hook") or ""),
        "",
        "--- SPOKEN SCRIPT / MAIN BODY ---",
        str(pkg.get("main_body") or ""),
        "",
        "--- CAPTION / DESCRIPTION ---",
        str(pkg.get("caption_or_description") or ""),
        "",
        "--- CALL TO ACTION ---",
        str(pkg.get("cta") or ""),
        "",
        "--- HASHTAGS / KEYWORDS ---",
        tags or "(None)",
    ]
    if visuals:
        lines.extend(["", "--- VISUAL / CAMERA IDEAS ---", visuals])
    if pkg.get("thumbnail_concept"):
        lines.extend(["", "--- THUMBNAIL IDEA ---", str(pkg["thumbnail_concept"])])
    return "\n".join(lines)


def _render_safe_delete_control(
    *,
    pid: str,
    biz_id: str,
    client: Optional[MarketingStudioApiClient],
) -> None:
    """Render two-step inline confirmation before permanently deleting a ContentPackage."""
    if client is None:
        return
    confirm_key = f"ac_del_pending_{pid}"
    if not st.session_state.get(confirm_key):
        if st.button(
            "🗑 Delete",
            key=f"ac_del_init_{pid}",
            use_container_width=True,
        ):
            st.session_state[confirm_key] = True
            st.rerun()
        return

    st.warning("Delete this content package permanently (including attached media & schedules)?")
    c_yes, c_no = st.columns(2, gap="small")
    with c_yes:
        if st.button(
            "✓ Confirm Delete",
            type="primary",
            key=f"ac_del_confirm_{pid}",
            use_container_width=True,
        ):
            try:
                client.delete_content(pid, biz_id)
            except ApiError as exc:
                render_api_error(exc, context="Delete failed")
            else:
                st.session_state.pop(confirm_key, None)
                if st.session_state.get("air_launchpad_content_id") == pid:
                    st.session_state.pop("air_launchpad_content_id", None)
                if st.session_state.get("selected_content_id") == pid:
                    st.session_state["selected_content_id"] = None
                st.session_state["approval_flash_msg"] = "✓ Content package permanently deleted."
                st.rerun()
    with c_no:
        if st.button(
            "Cancel",
            key=f"ac_del_cancel_{pid}",
            use_container_width=True,
        ):
            st.session_state.pop(confirm_key, None)
            st.rerun()


def _render_inline_scheduler(
    *,
    pkg: Dict[str, Any],
    client: Optional[MarketingStudioApiClient],
    key_prefix: str,
) -> None:
    """Render 1-click IST scheduling controls for an approved ContentPackage."""
    if client is None or str(pkg.get("approval_status", "")) != "approved":
        return
    pid = str(pkg.get("id", ""))
    default_date = (datetime.now(_IST_TZ) + timedelta(days=1)).date()

    with st.expander("📅 Schedule Post", expanded=False):
        d_col, t_col = st.columns(2, gap="medium")
        with d_col:
            picked_date = st.date_input(
                "Publish Date",
                value=default_date,
                key=f"{key_prefix}_sched_date_{pid}",
            )
        with t_col:
            picked_time = st.time_input(
                "Publish Time (IST)",
                value=dt_time(10, 0),
                key=f"{key_prefix}_sched_time_{pid}",
            )
        sched_note = st.text_input(
            "Schedule Note (Optional)",
            placeholder="e.g., Post alongside RERA carousel link",
            key=f"{key_prefix}_sched_note_{pid}",
        )

        b_sched, b_cal = st.columns(2, gap="medium")
        with b_sched:
            if st.button(
                "📅 Schedule Post (IST)",
                type="primary",
                use_container_width=True,
                key=f"{key_prefix}_sched_btn_{pid}",
            ):
                dt_ist = datetime.combine(picked_date, picked_time, tzinfo=_IST_TZ)
                sched_payload: Dict[str, Any] = {
                    "business_id": str(pkg.get("business_id", "")),
                    "channel_id": str(pkg.get("channel_id", "")),
                    "content_id": pid,
                    "scheduled_for": dt_ist.isoformat(),
                    "timezone_label": "Asia/Kolkata",
                    "created_by": str(pkg.get("reviewed_by") or "Content Studio User"),
                }
                if sched_note.strip():
                    sched_payload["schedule_note"] = sched_note.strip()
                try:
                    client.create_schedule(sched_payload)
                except ApiError as exc:
                    render_api_error(exc, context="Could not schedule post")
                else:
                    st.session_state["approval_flash_msg"] = (
                        f"✓ Scheduled '{pkg.get('topic', 'Post')}' for {dt_ist.strftime('%Y-%m-%d %I:%M %p')} IST!"
                    )
                    st.rerun()
        with b_cal:
            if st.button(
                "📅 View Content Calendar",
                use_container_width=True,
                key=f"{key_prefix}_view_cal_{pid}",
            ):
                navigate_to("Content Calendar")


def _render_air_launchpad(
    *,
    pkg: Dict[str, Any],
    active_business: Optional[Dict[str, Any]],
    channels: Optional[List[Dict[str, Any]]],
    client: Optional[MarketingStudioApiClient] = None,
) -> None:
    """Dedicated Air Content — Social Media Launchpad panel at top of Approval Center."""
    pid = str(pkg.get("id", ""))
    bid = str(pkg.get("business_id", ""))
    platform = str(pkg.get("platform", "")).lower()
    fmt = str(pkg.get("content_format", ""))
    brand_name = _brand_display_name(bid, active_business)
    channel_label = _channel_display_name(pkg=pkg, channels=channels)
    social_url = _resolve_social_url(pkg=pkg, active_business=active_business, channels=channels)
    aired_ids: List[str] = list(st.session_state.get("aired_content_ids") or [])
    is_aired = pid in aired_ids

    with st.container(border=True):
        top_l, top_r = st.columns([4.5, 1.2])
        with top_l:
            badges = [
                pill_html("pill-brand", f"{brand_name} · {channel_label}"),
                pill_html("pill-blue", fmt),
                pill_html("pill-neutral", str(pkg.get("language", ""))),
                pill_html("pill-pass", "✓ Marked as Aired") if is_aired else pill_html("pill-pass", "✓ Ready to Air"),
            ]
            render_html(
                f"""
                <div class="qc-action-card" style="margin-top:0;">
                    <div style="font-family:'Space Grotesk',sans-serif;font-size:0.84rem;font-weight:700;text-transform:uppercase;letter-spacing:0.06em;color:#111111;margin-bottom:0.25rem;">
                        📡 Air Content — Social Media Launchpad
                    </div>
                    <div style="font-family:'Space Grotesk',sans-serif;font-size:1.22rem;font-weight:700;color:#111111;margin-bottom:0.45rem;">
                        {html.escape(str(pkg.get("topic", "Approved Content")))}
                    </div>
                    <div style="display:flex;flex-wrap:wrap;gap:0.4rem;">
                        {" ".join(badges)}
                    </div>
                </div>
                """
            )
        with top_r:
            st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
            if st.button("✕ Close Launchpad", key="air_close_btn", use_container_width=True):
                st.session_state.pop("air_launchpad_content_id", None)
                st.rerun()

        st.info(
            "Manual airing is active now — copy or download your approved post below and upload it directly to your social channel. "
            "Automated 1-click social API publishing will connect in Phase 13."
        )

        with st.container(border=True):
            c_left, c_right = st.columns(2, gap="large")
            with c_left:
                st.caption("Opening Hook")
                st.code(str(pkg.get("hook") or ""), language=None)
                st.caption("Spoken Script / Main Body")
                st.code(str(pkg.get("main_body") or ""), language=None)
            with c_right:
                st.caption("Caption / Description & Call to Action")
                caption_cta = f"{pkg.get('caption_or_description', '')}\n\n{pkg.get('cta', '')}".strip()
                st.code(caption_cta, language=None)
                tags_txt = " ".join(str(t) for t in (pkg.get("hashtags_or_keywords") or []))
                st.caption("Hashtags / Keywords")
                st.code(tags_txt or "(None)", language=None)

            attached_assets: List[Dict[str, Any]] = []
            if client is not None:
                try:
                    attached_assets = client.list_content_assets(pid)
                except ApiError:
                    attached_assets = []

            if attached_assets:
                st.markdown("##### 🎨 Attached Cover / Thumbnail Visuals")
                render_media_asset_gallery(
                    client=client,
                    assets=attached_assets,
                    business_id=bid,
                    key_prefix=f"air_asset_{pid}",
                    allow_delete=False,
                    columns_per_row=2,
                    download_label_prefix="⬇ Download Image",
                )

        # Action Bar: Download, Open Social Page, Mark as Aired
        a1, a2, a3 = st.columns(3, gap="medium")
        with a1:
            st.download_button(
                "⬇ Download Full Post Text (.txt)",
                data=_build_download_text(pkg, brand_name),
                file_name=f"{pid}_ready_to_post.txt",
                mime="text/plain",
                use_container_width=True,
                key="air_download_btn",
            )
        with a2:
            link_label = (
                "↗ Open YouTube Studio / Channel"
                if platform == "youtube"
                else "↗ Open Brand Instagram Page"
            )
            st.link_button(
                link_label,
                url=social_url,
                use_container_width=True,
            )
        with a3:
            if is_aired:
                st.success("✓ Marked as Aired (Done)")
            else:
                if st.button(
                    "✓ Mark as Aired (Done)",
                    type="primary",
                    use_container_width=True,
                    key="air_mark_done_btn",
                ):
                    if pid not in aired_ids:
                        aired_ids.append(pid)
                    st.session_state["aired_content_ids"] = aired_ids
                    st.rerun()

        _render_inline_scheduler(pkg=pkg, client=client, key_prefix="air")
        _render_quick_metric_logger(
            pkg=pkg,
            client=client,
            platform=platform,
            fallback_business_id=bid,
            key_prefix="air",
        )


def _render_quick_metric_logger(
    *,
    pkg: Dict[str, Any],
    client: Optional[MarketingStudioApiClient],
    platform: str,
    fallback_business_id: str,
    key_prefix: str,
) -> None:
    """Compact expander inside Launchpad to log post views and engagement."""
    if client is None:
        return

    pid = str(pkg["id"])
    bid = str(pkg.get("business_id") or fallback_business_id)
    cid = str(pkg.get("channel_id") or "")
    is_youtube = str(platform or "").lower() == "youtube"

    with st.expander("📈 Log Post Results (Views & Engagement)", expanded=False):
        r1 = st.columns(3, gap="small")
        views = r1[0].number_input(
            "Views", min_value=0, value=0, step=10, key=f"{key_prefix}_m_views_{pid}"
        )
        reach = r1[1].number_input(
            "Reach", min_value=0, value=0, step=10, key=f"{key_prefix}_m_reach_{pid}"
        )
        likes = r1[2].number_input(
            "Likes", min_value=0, value=0, step=1, key=f"{key_prefix}_m_likes_{pid}"
        )

        r2 = st.columns(3, gap="small")
        comments = r2[0].number_input(
            "Comments", min_value=0, value=0, step=1, key=f"{key_prefix}_m_comments_{pid}"
        )
        saves = r2[1].number_input(
            "Saves", min_value=0, value=0, step=1, key=f"{key_prefix}_m_saves_{pid}"
        )
        shares = r2[2].number_input(
            "Shares", min_value=0, value=0, step=1, key=f"{key_prefix}_m_shares_{pid}"
        )

        watch_time_minutes = 0.0
        avg_view_duration_seconds = 0.0
        if is_youtube:
            yt_cols = st.columns(2, gap="small")
            watch_time_minutes = yt_cols[0].number_input(
                "Watch Time (minutes)",
                min_value=0.0,
                value=0.0,
                step=5.0,
                key=f"{key_prefix}_m_watch_{pid}",
            )
            avg_view_duration_seconds = yt_cols[1].number_input(
                "Avg View Duration (seconds)",
                min_value=0.0,
                value=0.0,
                step=5.0,
                key=f"{key_prefix}_m_avd_{pid}",
            )

        performance_note = st.text_input(
            "What worked / Win note (optional)",
            placeholder="e.g. Strong opening hook drove high saves and shares",
            key=f"{key_prefix}_m_note_{pid}",
        )

        if st.button(
            "💾 Save Post Metrics",
            type="primary",
            use_container_width=True,
            key=f"{key_prefix}_m_save_{pid}",
        ):
            payload = {
                "content_id": pid,
                "business_id": bid,
                "channel_id": cid,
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
                eng_rate = float(saved.get("engagement_rate", 0.0))
                st.success(
                    f"Metrics saved! Computed Engagement Rate: {eng_rate:.2f}%"
                )
            except ApiError as exc:
                render_api_error(exc)


def _render_ready_to_push_card(
    *,
    pkg: Dict[str, Any],
    client: MarketingStudioApiClient,
    active_business: Optional[Dict[str, Any]],
    channels: Optional[List[Dict[str, Any]]] = None,
) -> None:
    pid = str(pkg["id"])
    status = str(pkg.get("approval_status", "pending_review"))
    qc_status = str(pkg.get("qc_status", "NOT_RUN"))
    channel_label = _channel_display_name(pkg=pkg, channels=channels)
    aired_ids: List[str] = list(st.session_state.get("aired_content_ids") or [])
    is_aired = pid in aired_ids

    with st.container(border=True):
        pills = [
            pill_html("pill-brand", str(pkg.get("content_format", ""))),
            pill_html("pill-blue", channel_label),
            pill_html("pill-neutral", str(pkg.get("language", ""))),
            qc_badge_html(qc_status),
        ]
        if status == "approved":
            pills.append(pill_html("pill-pass", "✓ Approved — Ready to Air"))
            if is_aired:
                pills.append(pill_html("pill-blue", "✓ Marked as Aired"))
        else:
            pills.append(pill_html("pill-blue", "◷ Waiting Your Final Approval"))

        st.markdown(" ".join(pills), unsafe_allow_html=True)
        st.markdown(f"#### {pkg.get('topic', 'Untitled Topic')}")
        hook_txt = str(pkg.get("hook") or "")
        st.caption(f"Opening Hook: {hook_txt[:150]}{'...' if len(hook_txt) > 150 else ''}")

        if status == "pending_review":
            default_reviewer = _default_reviewer_name(pkg.get("business_id"))
            col_rev, col_chk = st.columns([1.2, 1.8], gap="medium")
            with col_rev:
                reviewer_input = st.text_input(
                    "Approving Reviewer",
                    value=default_reviewer,
                    key=f"push_rev_name_{pid}",
                )
            with col_chk:
                st.markdown("<div style='height:1.55rem;'></div>", unsafe_allow_html=True)
                confirmed = st.checkbox(
                    "I reviewed this post and confirm it is ready to approve.",
                    key=f"push_confirm_{pid}",
                )

            b_app, b_back = st.columns([1.5, 1.0], gap="medium")
            with b_app:
                if st.button(
                    "✓ Approve & Prepare to Air",
                    type="primary",
                    use_container_width=True,
                    key=f"push_approve_{pid}",
                ):
                    if not confirmed:
                        st.warning("Please check the confirmation box before approving.")
                    elif not reviewer_input.strip():
                        st.warning("Please enter the reviewer's name.")
                    else:
                        try:
                            with st.spinner("Approving content..."):
                                client.approve_content(
                                    pid,
                                    reviewed_by=reviewer_input.strip(),
                                    reviewer_notes="Approved in Ready to Push.",
                                )
                        except ApiError as exc:
                            render_api_error(exc, context="Approval failed")
                        else:
                            st.session_state["selected_content_id"] = pid
                            st.session_state["air_launchpad_content_id"] = pid
                            st.success("✓ Approved and ready to air!")
                            st.rerun()

            with b_back:
                with st.expander("↺ Send Back to Draft", expanded=False):
                    note = st.text_input(
                        "Reason / Edit Requested *",
                        placeholder="e.g., Shorten opening line",
                        key=f"push_back_note_{pid}",
                    )
                    if st.button(
                        "Confirm Send Back",
                        use_container_width=True,
                        key=f"push_sendback_{pid}",
                    ):
                        if not note.strip():
                            st.warning("Enter a brief reason before sending back to Draft.")
                        else:
                            try:
                                with st.spinner("Sending back to Draft..."):
                                    client.reject_content(
                                        pid,
                                        reviewed_by=reviewer_input.strip() or default_reviewer,
                                        reviewer_notes=note.strip(),
                                        revision_requested=True,
                                    )
                            except ApiError as exc:
                                render_api_error(exc, context="Could not send back to Draft")
                            else:
                                st.warning("Moved back to Draft for edits.")
                                st.rerun()

        else:  # approved
            reviewer = pkg.get("reviewed_by") or "Reviewer"
            st.caption(f"Approved by **{reviewer}** · Ready to publish manually on social media.")
            render_html(
                """
                <div class="qc-action-card" style="padding:0.9rem 1.05rem;margin:0.45rem 0;">
                    <div style="font-family:'Space Grotesk',sans-serif;font-size:1.02rem;font-weight:700;color:#111111;">
                        📡 Air Content Stage
                    </div>
                    <div style="font-size:0.95rem;font-weight:600;color:#111111;margin-top:0.2rem;">
                        Open the Social Media Launchpad to copy/download the finished post, open your social page, and mark it as aired.
                    </div>
                </div>
                """
            )
            a1, a2 = st.columns(2, gap="medium")
            with a1:
                if st.button(
                    "🚀 Air This Content",
                    type="primary",
                    use_container_width=True,
                    key=f"push_air_open_{pid}",
                ):
                    st.session_state["selected_content_id"] = pid
                    st.session_state["air_launchpad_content_id"] = pid
                    st.rerun()
            with a2:
                if is_aired:
                    st.success("✓ Marked as Aired (Done)")
                else:
                    if st.button(
                        "✓ Mark as Aired (Done)",
                        use_container_width=True,
                        key=f"push_mark_aired_{pid}",
                    ):
                        if pid not in aired_ids:
                            aired_ids.append(pid)
                        st.session_state["aired_content_ids"] = aired_ids
                        st.rerun()

        with st.expander("👁 Preview Full Script & Post", expanded=False):
            render_content_preview(pkg, show_header=False)

        if status == "approved":
            _render_inline_scheduler(pkg=pkg, client=client, key_prefix="push")

        _render_safe_delete_control(
            pid=pid,
            biz_id=str(pkg.get("business_id", "")),
            client=client,
        )


def _render_draft_card(
    pkg: Dict[str, Any],
    *,
    client: Optional[MarketingStudioApiClient] = None,
) -> None:
    pid = str(pkg["id"])
    status = str(pkg.get("approval_status", "draft"))
    qc_status = str(pkg.get("qc_status", "NOT_RUN"))

    with st.container(border=True):
        if status == "needs_revision":
            state_pill = pill_html("pill-warning", "↺ Sent Back for Edits")
        elif qc_status == "FAIL":
            state_pill = pill_html("pill-fail", "✕ Fix Needed After QC")
        elif qc_status in ("PASS", "WARNING"):
            state_pill = pill_html("pill-pass", "✓ Passed QC — Ready to Check")
        else:
            state_pill = pill_html("pill-neutral", "○ Needs Quality Check")

        pills = [
            pill_html("pill-brand", str(pkg.get("content_format", ""))),
            pill_html("pill-blue", str(pkg.get("platform", "")).title()),
            pill_html("pill-neutral", str(pkg.get("language", ""))),
            state_pill,
        ]
        st.markdown(" ".join(pills), unsafe_allow_html=True)
        st.markdown(f"#### {pkg.get('topic', 'Untitled Topic')}")

        if pkg.get("reviewer_notes"):
            st.warning(f"**Edit Note:** {pkg['reviewer_notes']}")

        hook_txt = str(pkg.get("hook") or "")
        st.caption(f"Opening Hook: {hook_txt[:150]}{'...' if len(hook_txt) > 150 else ''}")

        b_qc, b_edit = st.columns(2, gap="medium")
        with b_qc:
            if st.button(
                "✓ Run Quality Check",
                type="primary",
                use_container_width=True,
                key=f"draft_qc_{pid}",
            ):
                st.session_state["selected_content_id"] = pid
                navigate_to("Quality Control", content_id=pid)
        with b_edit:
            if st.button(
                "✎ Edit Content",
                use_container_width=True,
                key=f"draft_edit_{pid}",
            ):
                navigate_to("Content Details / Editor", content_id=pid)

        _render_safe_delete_control(
            pid=pid,
            biz_id=str(pkg.get("business_id", "")),
            client=client,
        )


def render_approval_center(
    *,
    client: MarketingStudioApiClient,
    active_business: Optional[Dict[str, Any]],
    businesses: Optional[List[Dict[str, Any]]] = None,
    channels: Optional[List[Dict[str, Any]]] = None,
) -> None:
    _ = businesses
    flash_msg = st.session_state.pop("approval_flash_msg", None)
    if flash_msg:
        st.success(flash_msg)

    brutal_card(
        title="⚑ Approval Center & Air Launchpad",
        subtitle="Review QC-passed scripts in Ready to Push, approve for social airing, schedule in IST, or log live post results.",
        accent_color="green",
    )

    biz_filter = active_business["business_id"] if active_business else None
    try:
        all_pkgs = list(
            client.list_content(business_id=biz_filter, page=1, page_size=100).get("packages") or []
        )
    except ApiError as exc:
        render_api_error(exc, context="Could not load approval queues")
        return

    ready_to_push_queue = [
        p for p in all_pkgs if p.get("approval_status") in ("pending_review", "approved")
    ]
    draft_queue = [
        p for p in all_pkgs if p.get("approval_status") in ("draft", "needs_revision")
    ]

    # Top Air Content Launchpad (shown when user clicks "🚀 Air This Content")
    air_id = st.session_state.get("air_launchpad_content_id")
    if air_id:
        matching_pkg = next(
            (p for p in ready_to_push_queue if p.get("id") == air_id and p.get("approval_status") == "approved"),
            None,
        )
        if matching_pkg is None:
            st.session_state.pop("air_launchpad_content_id", None)
        else:
            _render_air_launchpad(
                pkg=matching_pkg,
                active_business=active_business,
                channels=channels,
                client=client,
            )

    tab_ready, tab_draft = st.tabs(
        [
            f"🚀 Ready to Push ({len(ready_to_push_queue)})",
            f"📝 Draft ({len(draft_queue)})",
        ]
    )

    with tab_ready:
        if not ready_to_push_queue:
            st.info(
                "Nothing is waiting to push yet. Open **📝 Draft** and click **✓ Run Quality Check** — "
                "passing content moves here automatically."
            )
        else:
            for pkg in ready_to_push_queue:
                _render_ready_to_push_card(
                    pkg=pkg,
                    client=client,
                    active_business=active_business,
                    channels=channels,
                )

    with tab_draft:
        if not draft_queue:
            st.info("No drafts waiting right now. Head to **Create Content** to generate new posts.")
        else:
            for pkg in draft_queue:
                _render_draft_card(pkg, client=client)
