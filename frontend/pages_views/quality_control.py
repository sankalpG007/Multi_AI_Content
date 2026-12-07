"""Quality Control: Plain-English safety checks, readable dark cards, and 1-click Approval path."""

import html
import re
from typing import Any, Dict, List, Optional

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

_CHECK_LABEL_MAP: Dict[str, str] = {
    "business_channel_ownership": "Brand & Channel Match",
    "format_schema_validation": "Post Format Check",
    "required_fields": "All Sections Complete",
    "language_consistency": "Language & Script Check",
    "language_mixed_script": "Hindi / English Fluency Check",
    "brand_name_preservation": "Brand Name Spelling Check",
    "narrative_readability": "Readability & Variety Check",
    "research_provenance": "Web Research Source Check",
    "verification_tracking": "Fact-Check List Check",
    "real_estate_guardrails": "Real Estate Accuracy & Safety Check",
    "real_estate_pricing_guardrail": "Unverified Pricing Check",
    "real_estate_roi_guardrail": "Guaranteed Returns Safety Check",
    "real_estate_rera_guardrail": "Project RERA Approval Check",
    "real_estate_achievement_guardrail": "Brand Claims & Awards Check",
    "numerology_guardrails": "Numerology Accuracy & Safety Check",
    "numerology_scientific_claim_guardrail": "Traditional Framing Check",
    "numerology_guarantee_guardrail": "Outcome Guarantee Check",
    "numerology_service_pricing_guardrail": "Service Pricing Safety Check",
    "numerology_epistemic_framing": "Traditional Perspective Reminder",
    "qualitative_gemini_review": "AI Editorial Review",
    "qualitative_recommendation": "Editorial Improvement Tip",
}

_BRACKET_PREFIX_RE = re.compile(r"^\[[^\]]+\]\s*")


def _friendly_check_label(check_name: str) -> str:
    if check_name in _CHECK_LABEL_MAP:
        return _CHECK_LABEL_MAP[check_name]
    if check_name.startswith("qualitative_"):
        return "Brand Safety & Tone Review"
    return check_name.replace("_", " ").title()


def _plain_english_text(raw_text: Optional[str]) -> str:
    """Clean internal bracketed field prefixes and CLI slash-command jargon for business users."""
    text = str(raw_text or "").strip()
    if not text:
        return ""
    text = _BRACKET_PREFIX_RE.sub("", text)
    text = text.replace(
        "Run /research for factual topics or verify statements against approved company documents.",
        "Tip: For factual topics, generate with Research-Backed mode or verify facts with your team.",
    )
    text = text.replace(
        "Standalone generation without linked Tavily research; verify any factual claims manually.",
        "Written directly from your prompt without web research. Double-check any factual statements before posting.",
    )
    return text.replace("/research", "Research-Backed mode")


def _default_reviewer_name(business_id: Optional[str]) -> str:
    if business_id == "real_estate":
        return "Dr. Amol Mourya"
    if business_id == "numerology":
        return "Megha Maurya"
    return "Studio Reviewer"


def _render_check_group(title: str, items: List[Dict[str, Any]]) -> None:
    st.markdown(f"#### {title}")
    if not items:
        st.caption("No checks recorded in this section yet.")
        return
    for check in items:
        c_status = str(check.get("status", "PASS"))
        pill_cls = (
            "pill-pass"
            if c_status == "PASS"
            else ("pill-warning" if c_status == "WARNING" else "pill-fail")
        )
        border_color = (
            "#1ED760"
            if c_status == "PASS"
            else ("#FFE033" if c_status == "WARNING" else "#F04438")
        )
        friendly_title = _friendly_check_label(str(check.get("check_name", "")))
        detail_txt = _plain_english_text(check.get("detail"))
        rec_txt = _plain_english_text(check.get("recommendation"))
        rec_html = (
            f'<div style="margin-top:0.5rem;font-size:0.96rem;color:#111111;">'
            f'<strong>Suggestion:</strong> {html.escape(rec_txt)}</div>'
            if rec_txt
            else ""
        )
        render_html(
            f"""
            <div class="scene-card" style="border-left-color:{border_color};">
                <div style="display:flex;flex-wrap:wrap;align-items:center;gap:0.55rem;margin-bottom:0.45rem;">
                    {pill_html(pill_cls, c_status)}
                    <span style="font-family:'Space Grotesk',sans-serif;font-size:1.05rem;font-weight:700;color:#111111;">{html.escape(friendly_title)}</span>
                </div>
                <div style="font-size:1rem;color:#111111;line-height:1.5;">{html.escape(detail_txt)}</div>
                {rec_html}
            </div>
            """
        )


def _render_approval_next_step_panel(
    *,
    client: MarketingStudioApiClient,
    package: Dict[str, Any],
    selected_id: str,
) -> None:
    """Render crystal-clear approval or edit action panel directly on the QC page."""
    qc_status = str(package.get("qc_status", "NOT_RUN"))
    approval_status = str(package.get("approval_status", "draft"))

    if approval_status == "approved":
        reviewer = package.get("reviewed_by") or "Reviewer"
        st.success(
            f"✓ **Content Approved and Ready to Publish!** (Approved by **{reviewer}**)"
        )
        return

    if qc_status == "FAIL":
        render_html(
            """
            <div class="qc-action-card-fail">
                <div style="font-family:'Space Grotesk',sans-serif;font-size:1.15rem;font-weight:700;color:#111111;margin-bottom:0.3rem;">
                    ⛔ Fix Required Before Approval
                </div>
                <div style="font-size:1rem;font-weight:600;color:#111111;">
                    Approval is paused because one or more safety or formatting checks failed below. Edit the content to resolve the flagged issue, then re-run this check.
                </div>
            </div>
            """
        )
        if st.button(
            "✎ Edit Content to Fix Issues",
            type="primary",
            use_container_width=True,
            key="qc_goto_edit_fix",
        ):
            navigate_to("Content Details / Editor", content_id=selected_id)
        return

    if qc_status not in ("PASS", "WARNING"):
        return

    render_html(
        """
        <div class="qc-action-card">
            <div style="font-family:'Space Grotesk',sans-serif;font-size:1.15rem;font-weight:700;color:#111111;margin-bottom:0.3rem;">
                ✓ Next Step: Ready for Approval
            </div>
            <div style="font-size:1rem;font-weight:600;color:#111111;">
                This content passed Quality Control! Confirm below to approve it right away, or open the Approval Center for full side-by-side review.
            </div>
        </div>
        """
    )

    default_reviewer = _default_reviewer_name(package.get("business_id"))
    with st.container(border=True):
        c_rev, c_chk = st.columns([1.2, 1.8], gap="large")
        with c_rev:
            reviewer_name = st.text_input(
                "Approving Reviewer Name",
                value=default_reviewer,
                key="qc_direct_reviewer",
            )
        with c_chk:
            st.markdown("<div style='height:1.55rem;'></div>", unsafe_allow_html=True)
            confirmed = st.checkbox(
                "I reviewed the checks above and confirm this content is ready to approve.",
                key="qc_direct_approve_confirm",
            )

        b_left, b_right = st.columns(2, gap="medium")
        with b_left:
            approve_clicked = st.button(
                "✓ Approve This Content Now",
                type="primary",
                use_container_width=True,
                key="qc_direct_approve_btn",
            )
        with b_right:
            alt_label = (
                "✓ Submit & Go to Approve"
                if approval_status in ("draft", "needs_revision", "rejected")
                else "⚑ Open Approval Center"
            )
            alt_clicked = st.button(
                alt_label,
                use_container_width=True,
                key="qc_submit_and_goto_app",
            )

        if approve_clicked:
            if not confirmed:
                st.warning("Please tick the confirmation box above before approving.")
            elif not reviewer_name.strip():
                st.warning("Please enter the approving reviewer's name.")
            else:
                try:
                    with st.spinner("Recording approval..."):
                        if approval_status in ("draft", "needs_revision", "rejected"):
                            client.submit_for_approval(
                                selected_id,
                                submitted_by=reviewer_name.strip(),
                                notes="Submitted from Quality Control.",
                            )
                        client.approve_content(
                            selected_id,
                            reviewed_by=reviewer_name.strip(),
                            reviewer_notes="Approved directly after Quality Control.",
                        )
                except ApiError as exc:
                    render_api_error(exc, context="Could not complete approval")
                else:
                    st.session_state.pop("qc_auto_pushed_id", None)
                    st.session_state["qc_just_approved_id"] = selected_id
                    st.success("✓ Content Approved and Ready to Publish!")
                    st.rerun()

        if alt_clicked:
            if approval_status in ("draft", "needs_revision", "rejected"):
                try:
                    with st.spinner("Submitting for approval..."):
                        client.submit_for_approval(
                            selected_id,
                            notes="Submitted from Quality Control.",
                        )
                except ApiError as exc:
                    render_api_error(exc, context="Could not submit for approval")
                else:
                    navigate_to("Approval Center", content_id=selected_id)
            else:
                navigate_to("Approval Center", content_id=selected_id)


def render_quality_control(
    *,
    client: MarketingStudioApiClient,
    active_business: Optional[Dict[str, Any]],
) -> None:
    biz_filter = active_business["business_id"] if active_business else None
    try:
        packages = list(
            client.list_content(business_id=biz_filter, page=1, page_size=50).get("packages") or []
        )
    except ApiError as exc:
        render_api_error(exc, context="Could not load content packages")
        return

    if not packages:
        st.info("No content packages found for the active workspace. Create content first.")
        return

    pkg_ids = [p["id"] for p in packages]
    pkg_labels = {
        p["id"]: f"{p['topic'][:48]} ({p['content_format']}, v{p['version']}, QC={p['qc_status']})"
        for p in packages
    }
    current_id = st.session_state.get("selected_content_id")
    default_idx = pkg_ids.index(current_id) if current_id in pkg_ids else 0

    sel_col, btn_col1, btn_col2 = st.columns([3.5, 1.3, 1.2])
    with sel_col:
        selected_id = st.selectbox(
            "Select Content Package",
            options=pkg_ids,
            index=default_idx,
            format_func=lambda cid: pkg_labels.get(cid, cid),
            key="qc_pkg_select",
        )
        st.session_state["selected_content_id"] = selected_id

    try:
        package = client.get_content(selected_id)
    except ApiError as exc:
        render_api_error(exc, context="Failed to load content package")
        return

    with btn_col1:
        st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
        run_qc = st.button("✓ Run Quality Check", type="primary", use_container_width=True, key="qc_run_btn")
    with btn_col2:
        st.markdown("<div style='height:1.72rem;'></div>", unsafe_allow_html=True)
        if st.button("⚑ Approval Center", use_container_width=True, key="qc_goto_app"):
            navigate_to("Approval Center", content_id=selected_id)

    if run_qc:
        try:
            with st.spinner("Running safety, brand accuracy, and readability checks..."):
                package = client.run_quality_check(selected_id)
                qc_res = str(package.get("qc_status", "NOT_RUN")).upper()
                app_stat = str(package.get("approval_status", "draft"))
                if qc_res in ("PASS", "WARNING") and app_stat in ("draft", "needs_revision"):
                    package = client.submit_for_approval(
                        selected_id,
                        notes="Auto-pushed to Ready to Push after passing Quality Control.",
                    )
                    st.session_state["qc_auto_pushed_id"] = selected_id
                else:
                    st.session_state.pop("qc_auto_pushed_id", None)
                st.session_state.pop("qc_just_approved_id", None)
        except ApiError as exc:
            render_api_error(exc, context="Quality check failed")
        else:
            st.success(f"Quality check complete: {package.get('qc_status')}")
            st.rerun()

    st.markdown(
        f"**Version:** `v{package.get('version', 1)}` &nbsp;|&nbsp; "
        f"{qc_badge_html(str(package.get('qc_status', 'NOT_RUN')))} &nbsp; "
        f"{approval_badge_html(str(package.get('approval_status', 'draft')))}",
        unsafe_allow_html=True,
    )

    if st.session_state.get("qc_just_approved_id") == selected_id:
        st.success("✓ Content Approved and Ready to Publish!")

    if (
        st.session_state.get("qc_auto_pushed_id") == selected_id
        and package.get("approval_status") == "pending_review"
    ):
        st.success("✓ Quality Check Complete — Moved to 'Ready to Push' in Approval Center!")
        if st.button(
            "🚀 Open Approval Center (Ready to Push)",
            type="primary",
            use_container_width=True,
            key="qc_goto_approval_push",
        ):
            navigate_to("Approval Center", content_id=selected_id)

    qc_status = str(package.get("qc_status", "NOT_RUN"))
    qc_report = package.get("qc_results")

    if qc_status == "NOT_RUN" or qc_report is None:
        st.info("Quality check has not been run on this version yet. Click **✓ Run Quality Check** above.")
        return

    qual_status = str(qc_report.get("qualitative_review_status", "COMPLETED"))
    if qc_status == "PASS":
        st.success("**All Checks Passed!** This content meets brand safety, format, and language guidelines.")
    elif qc_status == "WARNING":
        st.warning("**Passed with Reminders** — Ready for review after checking the reminders below.")
    else:
        st.error("**Fix Required** — Please resolve the blocking issue(s) listed below before approving.")

    if qual_status == "UNAVAILABLE":
        st.warning("AI Editorial Review was temporarily unavailable; automated safety rules still completed cleanly.")

    # Direct Approval / Next-Step Action Panel right near the top
    _render_approval_next_step_panel(
        client=client,
        package=package,
        selected_id=selected_id,
    )

    # Prominent Blocking Issues Card
    blocking = [_plain_english_text(item) for item in (qc_report.get("blocking_issues") or [])]
    if blocking:
        with st.container(border=True):
            st.markdown("#### ⛔ Blocking Issues (Action Required)")
            for issue in blocking:
                st.error(issue)

    k1, k2, k3, k4 = st.columns(4)
    score = qc_report.get("overall_score")
    provenance_raw = str(qc_report.get("provenance_status", "unknown"))
    provenance_label = (
        "Web Research Linked"
        if provenance_raw == "research_backed"
        else ("Prompt Only (No Research)" if provenance_raw == "standalone" else provenance_raw.replace("_", " ").title())
    )
    with k1:
        render_kpi_card("Overall Quality Score", f"{score}/100" if score is not None else "N/A", "Editorial rating", icon="★")
    with k2:
        render_kpi_card(
            "Safety Gate",
            "PASSED" if qc_report.get("deterministic_passed") else "NEEDS FIX",
            f"Version v{qc_report.get('reviewed_version', package.get('version'))}",
            icon="🛡",
            accent="green" if qc_report.get("deterministic_passed") else "red",
        )
    with k3:
        render_kpi_card("Source Backing", provenance_label, "Research check", icon="🔗", accent="blue")
    with k4:
        render_kpi_card(
            "Editorial Review",
            "Completed" if qual_status == "COMPLETED" else qual_status.replace("_", " ").title(),
            str(qc_report.get("checked_at", ""))[:19],
            icon="✦",
            accent="slate",
        )

    scores: Dict[str, int] = qc_report.get("qualitative_scores") or {}
    if scores:
        with st.container(border=True):
            st.markdown("#### Category Ratings (out of 10)")
            s_cols = st.columns(len(scores))
            for idx, (cat, val) in enumerate(scores.items()):
                s_cols[idx].metric(cat.replace("_", " ").title(), f"{val}/10")

    w_col, f_col, v_col = st.columns(3)
    with w_col:
        with st.container(border=True):
            st.markdown("#### ▲ Helpful Reminders")
            warnings = [_plain_english_text(w) for w in (qc_report.get("warnings") or [])]
            if warnings:
                for w in warnings:
                    st.warning(w)
            else:
                st.success("No warnings.")
    with f_col:
        with st.container(border=True):
            st.markdown("#### 💡 Suggested Improvements")
            feedback = [_plain_english_text(item) for item in (qc_report.get("actionable_feedback") or [])]
            if feedback:
                for item in feedback:
                    st.markdown(f"- {item}")
            else:
                st.caption("No extra suggestions.")
    with v_col:
        with st.container(border=True):
            st.markdown("#### 📋 Facts to Confirm")
            reqs = [_plain_english_text(req) for req in (qc_report.get("verification_requirements") or [])]
            if reqs:
                for req in reqs:
                    st.markdown(f"- {req}")
            else:
                st.caption("None listed.")

    all_checks = list(qc_report.get("checks") or [])
    det_checks = [c for c in all_checks if not str(c.get("check_name", "")).startswith("qualitative_")]
    qual_checks = [c for c in all_checks if str(c.get("check_name", "")).startswith("qualitative_")]

    g1, g2 = st.columns(2, gap="large")
    with g1:
        _render_check_group("Safety, Format & Accuracy Checks", det_checks)
    with g2:
        _render_check_group("Editorial Quality Review", qual_checks)

    # Bottom Next-Step Shortcut Strip (so users scrolling to bottom never have to scroll back up)
    st.divider()
    if package.get("approval_status") == "approved":
        st.success("✓ **Content Approved and Ready to Publish!**")
    elif qc_status in ("PASS", "WARNING"):
        b1, b2 = st.columns(2, gap="medium")
        if b1.button(
            "⚑ Open Approval Center" if package.get("approval_status") == "pending_review" else "✓ Go to Approval Center",
            type="primary",
            use_container_width=True,
            key="qc_bottom_goto_app",
        ):
            navigate_to("Approval Center", content_id=selected_id)
        if b2.button("✎ Edit Content", use_container_width=True, key="qc_bottom_goto_edit"):
            navigate_to("Content Details / Editor", content_id=selected_id)
    else:
        if st.button(
            "✎ Edit Content to Fix Issues",
            type="primary",
            use_container_width=True,
            key="qc_bottom_goto_edit_fail",
        ):
            navigate_to("Content Details / Editor", content_id=selected_id)

    # Collapsed Developer Details at the bottom
    with st.expander("Technical Check Details (For Developers)", expanded=False):
        if all_checks:
            for c in all_checks:
                st.markdown(
                    f"- `{c.get('check_name', '')}` · Status: `{c.get('status', '')}` · "
                    f"Category: `{c.get('category', '')}` · Severity: `{c.get('severity', '')}` · "
                    f"Field: `{c.get('affected_field', 'package')}`"
                )
        else:
            st.caption("No technical check records.")
