"""Content Details, Editor & Selective Regeneration connected to GET/PATCH and /regenerate-section."""

import base64
import json
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import approval_badge_html, brutal_card, language_badge_html, qc_badge_html, render_api_error
from components.content_preview import render_content_preview
from components.media_gallery import render_media_asset_gallery
from state import WORKSPACE_LABELS, get_workspace_portrait_bytes, navigate_to

_VISUAL_TYPE_OPTIONS: Dict[str, str] = {
    "Cover / Social Graphic": "generated_visual",
    "YouTube Thumbnail": "thumbnail",
}

_ASPECT_RATIO_OPTIONS: Dict[str, Optional[str]] = {
    "Auto (Recommended)": None,
    "Portrait 3:4 (Post / Carousel)": "3:4",
    "Vertical 9:16 (Story / Reel)": "9:16",
    "Widescreen 16:9 (YouTube)": "16:9",
}


def _parse_lines(raw_text: str) -> List[str]:
    return [line.strip() for line in raw_text.splitlines() if line.strip()]


def _available_regen_sections(content_format: str, payload: Dict[str, Any]) -> List[Tuple[str, str, int]]:
    """Return list of (section_key, display_label, item_count) for the format."""
    sections: List[Tuple[str, str, int]] = [
        ("hook", "Regenerate Hook / Opening Headline", 0),
        ("cta", "Improve Call To Action (CTA)", 0),
        ("caption_or_description", "Rewrite Caption / Description", 0),
        ("thumbnail_concept", "Regenerate Thumbnail Concept", 0),
    ]
    if content_format == "Reels" and payload.get("scenes"):
        sections.append(("scene_or_item", "Improve One Reel Scene", len(payload["scenes"])))
    elif content_format == "Carousel posts" and payload.get("slides"):
        sections.append(("scene_or_item", "Improve One Carousel Slide", len(payload["slides"])))
    elif content_format == "Stories" and payload.get("frames"):
        sections.append(("scene_or_item", "Improve One Story Frame", len(payload["frames"])))
    elif content_format == "YouTube Shorts" and payload.get("scenes"):
        sections.append(("scene_or_item", "Improve One YouTube Short Scene", len(payload["scenes"])))
    elif content_format == "Long-form videos":
        if payload.get("structured_script"):
            sections.append(("scene_or_item", "Improve One Script Section", len(payload["structured_script"])))
        sections.append(("youtube_title_options", "Generate Another YouTube Title Option", 0))
    return sections


def render_content_editor(
    *,
    client: MarketingStudioApiClient,
    active_business: Optional[Dict[str, Any]],
) -> None:
    if st.button("← Back to Content Library", key="ed_back_lib"):
        navigate_to("Content Library")

    brutal_card(
        title="✎ Content Details, Visual Prompts & Editor",
        subtitle="Preview your storyboard, generate copy-ready visual prompts, attach graphics, or refine individual sections.",
        accent_color="blue",
    )

    biz_filter = active_business["business_id"] if active_business else None
    try:
        available = list(
            client.list_content(business_id=biz_filter, page=1, page_size=50).get("packages") or []
        )
    except ApiError as exc:
        render_api_error(exc, context="Could not load packages")
        return

    if not available:
        st.info("No content packages available for the active workspace. Create content first.")
        return

    pkg_ids = [p["id"] for p in available]
    pkg_labels = {
        p["id"]: f"{p['topic'][:45]} ({p['content_format']}, v{p['version']}, {p['approval_status']})"
        for p in available
    }
    current_id = st.session_state.get("selected_content_id")
    default_idx = pkg_ids.index(current_id) if current_id in pkg_ids else 0

    selected_id = st.selectbox(
        "Select Content Package",
        options=pkg_ids,
        index=default_idx,
        format_func=lambda cid: pkg_labels.get(cid, cid),
        key="ed_pkg_select",
    )
    st.session_state["selected_content_id"] = selected_id

    try:
        package = client.get_content(selected_id)
    except ApiError as exc:
        render_api_error(exc, context="Failed to retrieve content details")
        return

    qc_status = str(package.get("qc_status", "NOT_RUN"))
    approval_status = str(package.get("approval_status", "draft"))
    status_badges = " ".join(
        [
            language_badge_html(str(package.get("language", ""))),
            qc_badge_html(qc_status),
            approval_badge_html(approval_status),
        ]
    )
    st.markdown(
        f"**Version:** `v{package.get('version', 1)}` &nbsp;|&nbsp; "
        f"**Updated:** `{str(package.get('updated_at', ''))[:19]}` &nbsp;|&nbsp; {status_badges}",
        unsafe_allow_html=True,
    )

    if qc_status == "NOT_RUN" and int(package.get("version", 1)) > 1:
        st.info(
            "You have updated this package to a newer version. Click **🚀 Push to AIR** when you're ready to schedule or post it."
        )

    tab_preview, tab_edit, tab_regen = st.tabs(
        ["✦ Structured Preview", "✎ Edit Content", "↻ Regenerate Section"]
    )

    with tab_preview:
        a1, a2 = st.columns(2)
        if a1.button("🚀 Push to AIR", type="primary", use_container_width=True, key="ed_push_to_air"):
            try:
                client.push_to_air(selected_id)
                st.success("Ready to AIR! You can now schedule or publish this post from Content Calendar.")
                st.rerun()
            except ApiError as exc:
                render_api_error(exc, context="Failed to push content to AIR")
        if a2.button("📅 Content Calendar", use_container_width=True, key="ed_go_cal"):
            navigate_to("Content Calendar", content_id=selected_id)

        vis_flash = st.session_state.pop("editor_visual_flash", None)
        if vis_flash:
            st.success(vis_flash)

        with st.container(border=True):
            st.markdown("##### 🎨 Visuals & Thumbnail")
            st.caption(
                "Generate a free-tier-friendly, copy-ready image prompt for Gemini Web or Canva, then attach your finished graphic below."
            )
            v_col1, v_col2 = st.columns(2, gap="medium")
            with v_col1:
                chosen_vis_label = st.selectbox(
                    "Visual Type",
                    options=list(_VISUAL_TYPE_OPTIONS.keys()),
                    key="ed_visual_type",
                )
            with v_col2:
                chosen_ratio_label = st.selectbox(
                    "Aspect Ratio",
                    options=list(_ASPECT_RATIO_OPTIONS.keys()),
                    key="ed_visual_aspect",
                )

            custom_note = st.text_input(
                "Custom Visual Note (Optional)",
                placeholder="e.g., Bright modern apartment living room with subtle dark space at top for bold text",
                key="ed_visual_prompt_override",
            )

            ws_biz_id = str(package.get("business_id") or "")
            ws_label = WORKSPACE_LABELS.get(ws_biz_id, ws_biz_id.replace("_", " ").title())
            saved_portrait_bytes = get_workspace_portrait_bytes(ws_biz_id)

            ref_img_file = st.file_uploader(
                "Reference Image (Optional — overrides saved workspace portrait)",
                type=["png", "jpg", "jpeg", "webp"],
                key="ed_visual_ref_image",
            )
            use_saved_portrait = False
            if saved_portrait_bytes is not None:
                use_saved_portrait = st.checkbox(
                    f"Use saved workspace portrait ({ws_label}) as reference image",
                    value=(ref_img_file is None),
                    disabled=(ref_img_file is not None),
                    key=f"ed_use_saved_portrait_{selected_id}",
                )

            active_ref_bytes: Optional[bytes] = None
            active_ref_mime: str = "image/png"
            active_ref_caption: str = ""
            if ref_img_file is not None:
                active_ref_bytes = ref_img_file.getvalue()
                active_ref_mime = ref_img_file.type or "image/png"
                active_ref_caption = "Custom reference image attached"
            elif use_saved_portrait and saved_portrait_bytes is not None:
                active_ref_bytes = saved_portrait_bytes
                active_ref_mime = "image/webp"
                active_ref_caption = f"Using saved portrait: {ws_label}"

            if active_ref_bytes is not None:
                st.image(active_ref_bytes, caption=active_ref_caption, width=160)

            if st.button(
                "✨ Generate Ready-to-Use Image Prompt",
                type="primary",
                key="ed_gen_image_prompt_btn",
            ):
                prompt_payload: Dict[str, Any] = {
                    "visual_type": _VISUAL_TYPE_OPTIONS[chosen_vis_label],
                }
                chosen_ratio = _ASPECT_RATIO_OPTIONS[chosen_ratio_label]
                if chosen_ratio is not None:
                    prompt_payload["aspect_ratio"] = chosen_ratio
                if custom_note.strip():
                    prompt_payload["custom_note"] = custom_note.strip()
                if active_ref_bytes is not None:
                    prompt_payload["reference_image_base64"] = base64.b64encode(
                        active_ref_bytes
                    ).decode("ascii")
                    prompt_payload["reference_image_mime_type"] = active_ref_mime

                try:
                    with st.status("Crafting Ready-to-Use Image Prompt...", expanded=True) as prompt_status:
                        pbar = st.progress(0.35)
                        st.write("1/2 Applying brand safety guidelines, channel look & format aspect ratio...")
                        generated_prompt = client.generate_content_image_prompt(selected_id, prompt_payload)
                        pbar.progress(1.0)
                        st.write("2/2 Saved prompt onto your content package.")
                        prompt_status.update(
                            label="Image prompt ready to copy!",
                            state="complete",
                            expanded=False,
                        )
                except ApiError as exc:
                    render_api_error(exc, context="Image prompt generation failed")
                else:
                    st.session_state["ed_generated_image_prompt"] = generated_prompt
                    st.session_state["editor_visual_flash"] = (
                        f"Generated {chosen_vis_label} prompt ({generated_prompt.get('aspect_ratio', '')}) — copy and paste below!"
                    )
                    st.rerun()

            active_prompt_res = st.session_state.get("ed_generated_image_prompt")
            if isinstance(active_prompt_res, dict) and active_prompt_res.get("content_id") == selected_id:
                st.markdown("**Ready-to-Paste Image Prompt**")
                st.caption(
                    "Copy this prompt and paste it into Gemini (gemini.google.com) or Canva Magic Media to create your graphic for free"
                )
                st.code(str(active_prompt_res.get("image_prompt") or ""), language=None)

                p_left, p_right = st.columns(2, gap="medium")
                with p_left:
                    st.markdown("**Suggested Text Overlay**")
                    st.code(str(active_prompt_res.get("text_overlay_suggestion") or ""), language=None)
                with p_right:
                    st.markdown("**Color & Framing Guide**")
                    st.info(str(active_prompt_res.get("composition_notes") or ""))
                st.markdown("**What to Avoid**")
                st.warning(str(active_prompt_res.get("avoid_elements") or ""))

            if st.session_state.pop("ed_upload_visual_reset", False):
                st.session_state["ed_upload_visual_title"] = ""

            with st.expander("📤 Upload & Attach Your Own Graphic (PNG / JPG / WebP)", expanded=False):
                st.caption(
                    "Created an image in Canva or the Gemini web app? Upload it here to attach it directly to this post and download it in Approval Center."
                )
                u_file = st.file_uploader(
                    "Choose Ready Graphic or Thumbnail",
                    type=["png", "jpg", "jpeg", "webp"],
                    key="ed_upload_visual_file",
                )
                u_title = st.text_input(
                    "Image Title (Optional)",
                    placeholder="e.g., Canva Carousel Cover",
                    key="ed_upload_visual_title",
                )
                if st.button(
                    "⬆ Attach Graphic to Post",
                    key="ed_upload_visual_btn",
                ):
                    if u_file is None:
                        st.warning("Please choose a PNG, JPEG, or WebP image file first.")
                    else:
                        try:
                            uploaded_vis = client.upload_content_asset(
                                selected_id,
                                str(package.get("business_id", "")),
                                file_name=str(u_file.name or "attached_visual.png"),
                                file_bytes=u_file.getvalue(),
                                mime_type=str(getattr(u_file, "type", None) or "image/png"),
                                title=u_title.strip() or None,
                                asset_kind=_VISUAL_TYPE_OPTIONS[chosen_vis_label],
                            )
                        except ApiError as exc:
                            render_api_error(exc, context="Could not attach uploaded graphic")
                        else:
                            st.session_state["editor_visual_flash"] = (
                                f"Attached graphic: {uploaded_vis.get('title', u_file.name)}"
                            )
                            st.session_state["ed_upload_visual_reset"] = True
                            st.rerun()

            try:
                content_assets = client.list_content_assets(selected_id)
            except ApiError:
                content_assets = []

            if content_assets:
                render_media_asset_gallery(
                    client=client,
                    assets=content_assets,
                    business_id=str(package.get("business_id", "")),
                    key_prefix="ed_asset",
                    allow_delete=True,
                    flash_key="editor_visual_flash",
                    columns_per_row=2,
                    download_label_prefix="⬇ Download Image",
                )
            else:
                st.caption("No visual images generated yet for this content package.")

        render_content_preview(package, show_header=True)

    with tab_edit:
        if approval_status in ("approved", "pending_review"):
            st.error(
                f"Editing is locked while package status is `{approval_status}`. "
                "The backend blocks edits with HTTP 409 Conflict to protect reviewed/approved content."
            )
        else:
            st.warning(
                "Saving edits will **increment the version**, **reset QC status to `NOT_RUN`**, "
                "**clear previous QC results**, and **reset approval status to `draft`**. "
                "QC must be rerun before approval."
            )

            with st.form(f"edit_form_{selected_id}_v{package.get('version', 1)}"):
                c1, c2 = st.columns(2)
                with c1:
                    topic = st.text_input("Topic", value=str(package.get("topic") or ""))
                    cta = st.text_input("CTA", value=str(package.get("cta") or ""))
                    thumbnail_concept = st.text_input(
                        "Thumbnail Concept (optional)",
                        value=str(package.get("thumbnail_concept") or ""),
                    )
                with c2:
                    objective = st.text_input("Objective", value=str(package.get("objective") or ""))
                    hook = st.text_area("Hook", value=str(package.get("hook") or ""), height=106)

                main_body = st.text_area("Main Body / Script", value=str(package.get("main_body") or ""), height=160)
                caption_or_description = st.text_area(
                    "Caption / Description",
                    value=str(package.get("caption_or_description") or ""),
                    height=110,
                )

                l1, l2, l3 = st.columns(3)
                with l1:
                    hashtags_raw = st.text_area(
                        "Hashtags / Keywords (1 per line)",
                        value="\n".join(package.get("hashtags_or_keywords") or []),
                        height=100,
                    )
                with l2:
                    visual_prompts_raw = st.text_area(
                        "Visual Prompts (1 per line)",
                        value="\n".join(package.get("visual_prompts") or []),
                        height=100,
                    )
                with l3:
                    claims_raw = st.text_area(
                        "Verification Claims (1 per line)",
                        value="\n".join(package.get("claims_requiring_verification") or []),
                        height=100,
                    )

                format_payload_str = st.text_area(
                    "Format-Specific Payload (JSON)",
                    value=json.dumps(package.get("format_payload") or {}, ensure_ascii=False, indent=2),
                    height=260,
                )
                save_btn = st.form_submit_button(
                    "Save Changes & Bump Version",
                    type="primary",
                    use_container_width=True,
                )

            if save_btn:
                try:
                    parsed_payload = json.loads(format_payload_str)
                except json.JSONDecodeError as exc:
                    st.error(f"Invalid JSON in Format-Specific Payload: {exc}")
                else:
                    update_body: Dict[str, Any] = {
                        "topic": topic.strip(),
                        "objective": objective.strip() or None,
                        "hook": hook.strip(),
                        "main_body": main_body.strip(),
                        "caption_or_description": caption_or_description.strip(),
                        "cta": cta.strip(),
                        "hashtags_or_keywords": _parse_lines(hashtags_raw),
                        "visual_prompts": _parse_lines(visual_prompts_raw),
                        "thumbnail_concept": thumbnail_concept.strip() or None,
                        "claims_requiring_verification": _parse_lines(claims_raw),
                        "format_payload": parsed_payload,
                    }
                    try:
                        with st.spinner("Saving edits..."):
                            updated = client.update_content(selected_id, update_body)
                    except ApiError as exc:
                        if exc.status_code == 409:
                            st.error(f"**Edit Blocked (HTTP 409):** {exc.message}")
                        else:
                            render_api_error(exc, context="Failed to save edits")
                    else:
                        st.success(
                            f"Saved! Version **v{updated['version']}**."
                        )
                        st.rerun()

    with tab_regen:
        if approval_status in ("approved", "pending_review"):
            st.error(
                f"Selective regeneration is locked while package status is `{approval_status}`."
            )
            return

        st.warning(
            "Regenerating one section preserves unaffected fields and source references, "
            "**increments version**, **resets QC to `NOT_RUN`**, and **resets approval to `draft`**."
        )

        section_specs = _available_regen_sections(
            str(package.get("content_format") or ""),
            package.get("format_payload") or {},
        )
        sec_keys = [item[0] for item in section_specs]
        sec_labels = {item[0]: item[1] for item in section_specs}
        sec_counts = {item[0]: item[2] for item in section_specs}

        chosen_section = st.selectbox(
            "Section to Regenerate",
            options=sec_keys,
            format_func=lambda k: sec_labels[k],
            key="regen_section_select",
        )

        item_number: Optional[int] = None
        if chosen_section == "scene_or_item":
            max_items = max(1, sec_counts.get("scene_or_item", 1))
            item_number = int(
                st.number_input(
                    "Scene / Slide / Frame / Script Section Number (1-based)",
                    min_value=1,
                    max_value=max_items,
                    value=1,
                    step=1,
                    key="regen_item_number",
                )
            )

        target_lang_choice = st.selectbox(
            "Target Output Language for This Section",
            options=[
                f"Keep Package Language ({package.get('language', 'English')})",
                "English",
                "Hindi",
                "Hinglish",
            ],
            key="regen_lang_select",
        )
        instruction = st.text_input(
            "Optional Improvement Instruction",
            placeholder="e.g., Make the hook punchier / Rewrite conversationally in Hindi or Hinglish",
            key="regen_instruction_input",
        )

        if st.button(
            "↻ Regenerate Selected Section",
            type="primary",
            use_container_width=True,
            key="regen_submit_btn",
        ):
            regen_payload: Dict[str, Any] = {
                "business_id": package["business_id"],
                "section": chosen_section,
            }
            if instruction.strip():
                regen_payload["instruction"] = instruction.strip()
            if item_number is not None:
                regen_payload["item_number"] = item_number
            if target_lang_choice in ("English", "Hindi", "Hinglish"):
                regen_payload["target_language"] = target_lang_choice

            try:
                with st.spinner("Regenerating targeted section safely..."):
                    updated = client.regenerate_content_section(selected_id, regen_payload)
            except ApiError as exc:
                render_api_error(exc, context="Section regeneration failed")
            else:
                st.success(
                    f"Updated `{chosen_section}`! Package bumped to **v{updated['version']}** · "
                    f"QC reset to **{updated['qc_status']}** · Re-run Quality Control before approval."
                )
                st.rerun()
