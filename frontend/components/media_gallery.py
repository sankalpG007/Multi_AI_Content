"""Shared media gallery helpers for rendering fetched images, downloads, and deletions."""

import html
from typing import Any, Dict, List, Optional

import streamlit as st

from api_client import ApiError, MarketingStudioApiClient
from components.badges import pill_html, render_api_error, render_html

_KIND_LABELS: Dict[str, str] = {
    "generated_visual": "Social Graphic",
    "thumbnail": "Thumbnail",
    "brand_logo": "Brand Logo",
    "speaker_photo": "Speaker / Founder Photo",
    "background_template": "Background Template",
}


def render_media_asset_gallery(
    *,
    client: MarketingStudioApiClient,
    assets: List[Dict[str, Any]],
    business_id: str,
    key_prefix: str,
    allow_delete: bool = True,
    flash_key: Optional[str] = None,
    columns_per_row: int = 2,
    download_label_prefix: str = "⬇ Download Image",
) -> None:
    """Render fetched image assets cleanly with download and optional removal actions."""
    for idx in range(0, len(assets), columns_per_row):
        cols = st.columns(columns_per_row, gap="medium")
        for offset in range(columns_per_row):
            if idx + offset >= len(assets):
                continue
            asset = assets[idx + offset]
            asset_id = str(asset.get("id", ""))
            title = str(asset.get("title") or "Visual Asset")
            kind = str(asset.get("asset_kind") or "generated_visual")
            kind_label = _KIND_LABELS.get(kind, kind.replace("_", " ").title())
            ratio = asset.get("aspect_ratio")
            dims = (
                f"{asset.get('width')}×{asset.get('height')}"
                if asset.get("width") and asset.get("height")
                else ""
            )
            file_name = str(asset.get("file_name") or f"{asset_id}.png")
            mime_type = str(asset.get("mime_type") or "image/png")

            meta_pills = [pill_html("pill-brand", kind_label)]
            if ratio:
                meta_pills.append(pill_html("pill-blue", str(ratio)))
            if dims:
                meta_pills.append(pill_html("pill-neutral", dims))

            with cols[offset]:
                with st.container(border=True):
                    render_html(
                        f"""
                        <div style="margin-bottom:0.45rem;">
                            <div style="font-family:'Space Grotesk',sans-serif;font-size:1.02rem;font-weight:700;color:#111111;margin-bottom:0.3rem;">
                                {html.escape(title)}
                            </div>
                            <div style="display:flex;gap:0.35rem;flex-wrap:wrap;">
                                {" ".join(meta_pills)}
                            </div>
                        </div>
                        """
                    )

                    img_bytes: Optional[bytes] = None
                    try:
                        img_bytes = client.fetch_media_bytes(asset_id)
                    except ApiError:
                        img_bytes = None

                    if img_bytes:
                        st.image(img_bytes, use_container_width=True)
                    else:
                        st.caption("Image preview unavailable (backend file not readable).")

                    ext_suffix = "PNG" if "png" in mime_type.lower() else mime_type.split("/")[-1].upper()
                    dl_label = (
                        f"{download_label_prefix} ({ext_suffix})"
                        if download_label_prefix == "⬇ Download Image"
                        else download_label_prefix
                    )

                    if allow_delete:
                        btn_dl, btn_rm = st.columns([2.2, 1.0], gap="small")
                    else:
                        btn_dl = st.container()
                        btn_rm = None

                    with btn_dl:
                        if img_bytes:
                            st.download_button(
                                dl_label,
                                data=img_bytes,
                                file_name=file_name,
                                mime=mime_type,
                                use_container_width=True,
                                key=f"{key_prefix}_dl_{asset_id}",
                            )

                    if allow_delete and btn_rm is not None:
                        with btn_rm:
                            if st.button(
                                "Remove",
                                key=f"{key_prefix}_rm_{asset_id}",
                                use_container_width=True,
                            ):
                                try:
                                    client.delete_media_asset(asset_id, business_id)
                                except ApiError as exc:
                                    render_api_error(exc, context="Could not remove asset")
                                else:
                                    if flash_key:
                                        st.session_state[flash_key] = f"Removed visual asset: {title}"
                                    st.rerun()
