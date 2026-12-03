"""Clean, non-technical Research Findings & Strategy Preview UI components."""

from typing import Any, Dict, List

import streamlit as st

from components.badges import pill_html


def render_research_findings_card(research: Dict[str, Any], *, business_id: str) -> None:
    """Display concise, business-friendly research insights with technical details tucked into expanders."""
    sources: List[Dict[str, Any]] = list(research.get("source_references") or [])
    findings: List[str] = list(research.get("key_findings") or [])
    angles: List[str] = list(research.get("potential_content_angles") or [])
    keywords: List[str] = list(research.get("relevant_keywords") or [])
    claims: List[str] = list(research.get("claims_requiring_company_verification") or [])
    limitations: List[str] = list(research.get("research_limitations") or [])

    with st.container(border=True):
        pills = [
            pill_html("pill-pass", "✓ Web Research Ready"),
            pill_html("pill-blue", f"{len(sources)} Reference Article(s)"),
            pill_html("pill-neutral", str(research.get("language", ""))),
        ]
        st.markdown(" ".join(pills), unsafe_allow_html=True)

        if research.get("research_summary"):
            st.markdown("**Quick Summary**")
            st.write(research["research_summary"])

        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Top Key Findings**")
            if findings:
                for item in findings[:5]:
                    st.markdown(f"- {item}")
            else:
                st.caption("No key findings listed yet.")
        with c2:
            st.markdown("**Catchy Video / Post Title Ideas**")
            if angles:
                for angle in angles[:5]:
                    st.markdown(f"- {angle}")
            else:
                st.caption("No title ideas suggested yet.")
            if keywords:
                st.caption("Suggested Tags: " + ", ".join(str(kw) for kw in keywords[:8]))

        with st.expander("View Web Sources & Fact-Check Notes", expanded=False):
            if business_id == "real_estate":
                st.info(
                    "Reminder: Always confirm project prices, RERA IDs, availability, amenities, and ROI "
                    "using verified company documents before publishing."
                )
            elif business_id == "numerology":
                st.info(
                    "Reminder: Keep numerology and astrology messaging framed around traditional/symbolic beliefs "
                    "and avoid promising guaranteed life, health, relationship, or financial results."
                )
            st.caption(f"**Search Query Used:** {research.get('search_query', '')}")
            st.markdown("**Reference Articles**")
            if sources:
                for src in sources:
                    title = str(src.get("title") or src.get("url") or "Untitled Source")
                    url = str(src.get("url") or "")
                    st.markdown(f"- [{title}]({url})")
                    if src.get("snippet"):
                        st.caption(str(src["snippet"]))
            else:
                st.caption("No external web articles were attached to this research run.")

            if claims:
                st.markdown("**Items to Verify Before Publishing**")
                for claim in claims:
                    st.markdown(f"- {claim}")
            if limitations:
                st.markdown("**Research Scope Notes**")
                for lim in limitations:
                    st.markdown(f"- {lim}")

        with st.expander("Technical Reference IDs", expanded=False):
            st.caption(
                f"Campaign ID: `{research.get('campaign_id', '')}` · "
                f"Research ID: `{research.get('research_id') or research.get('id', '')}`"
            )

        st.success(
            "Ready! Your research insights are attached. Build a Strategy below (optional) "
            "or click **'✦ Generate Content Package'** on the right."
        )


def render_strategy_preview_card(strategy: Dict[str, Any]) -> None:
    """Display StrategyResponse fields in plain, approachable business language."""
    audience_hyp = bool(strategy.get("target_audience_is_hypothesis"))
    themes: List[str] = list(strategy.get("suggested_campaign_themes") or [])
    angles: List[str] = list(strategy.get("suggested_content_angles") or [])
    rec_formats: List[str] = list(strategy.get("recommended_formats") or [])
    keywords: List[str] = list(strategy.get("suggested_keywords") or [])
    compliance: List[str] = list(strategy.get("compliance_notes") or [])

    with st.container(border=True):
        badges = [
            pill_html("pill-pass", "✓ Content Strategy Ready"),
            pill_html("pill-neutral", str(strategy.get("language", ""))),
        ]
        if audience_hyp:
            badges.append(pill_html("pill-blue", "Suggested Viewer Profile"))
        st.markdown(" ".join(badges), unsafe_allow_html=True)

        st.markdown(f"**Main Goal:** {strategy.get('campaign_objective', '')}")
        st.markdown(f"**Ideal Viewer:** {strategy.get('suggested_target_audience', '')}")
        st.markdown(
            f"**What Viewers Should Do Next (Call to Action):** {strategy.get('potential_cta', '')}"
        )
        if rec_formats:
            st.caption(f"Recommended Formats: {', '.join(rec_formats)}")

        s1, s2 = st.columns(2)
        with s1:
            st.markdown("**Main Topic Themes**")
            for t in themes[:5]:
                st.markdown(f"- {t}")
        with s2:
            st.markdown("**Catchy Video / Post Title Ideas**")
            for a in angles[:5]:
                st.markdown(f"- {a}")

        if keywords or compliance:
            with st.expander("Fact-Check & Safety Reminders & Keywords", expanded=False):
                if keywords:
                    st.markdown("**Suggested Keywords:** " + ", ".join(str(kw) for kw in keywords))
                if compliance:
                    st.markdown("**Fact-Check & Safety Reminders:**")
                    for note in compliance:
                        clean_note = str(note).replace("Phase 2 production", "final publishing")
                        st.markdown(f"- {clean_note}")

        with st.expander("Technical Reference IDs", expanded=False):
            st.caption(
                f"Strategy ID: `{strategy.get('strategy_id') or strategy.get('id', '')}` · "
                f"Campaign ID: `{strategy.get('campaign_id', '')}` · "
                f"Research ID: `{strategy.get('research_id', '')}`"
            )

        st.success(
            "Ready! Now click **'✦ Generate Content Package'** on the right to create your final script and post."
        )
