"""
outputs.py
──────────
Output generation for YES Bank Image Compositor.

Handles both output variants and their Streamlit display + download buttons.

Functions
─────────
generate_outputs() – builds Output 1 (user-drawn boxes) and
                     Output 2 (CV smart auto-placement), then renders them.
"""

from __future__ import annotations

from io import BytesIO

import streamlit as st
from PIL import Image, ImageDraw

from image_utils import (
    add_text_auto,
    find_best_text_location,
    render_apply_now_box,
    render_text_in_box,
)
from styles import divider


def generate_outputs(
    composite_img: Image.Image,
    box_configs: list[dict],
    apply_now_box_rect,
    apply_now_box_idx,
    auto_text_input: str,
    align_choice: str,
    font_path: str,
    text_color_rgba: tuple,
    global_font_size: int,
    export_format: str,
) -> None:
    """
    Render and display both output images.

    Parameters
    ----------
    composite_img      : The base RGBA image loaded in Step 1
    box_configs        : Per-box config dicts from render_step3_box_config()
    apply_now_box_rect : Rect tuple (or None) for the first APPLY NOW box
    apply_now_box_idx  : Index into box_configs for the APPLY NOW box (or None)
    auto_text_input    : Text for Output 2 CV auto-placement
    align_choice       : "left" | "center" | "right"
    font_path          : Absolute path to the selected .ttf file
    text_color_rgba    : (R, G, B, 255) global text colour
    global_font_size   : Starting font size for Output 2
    export_format      : "PNG (lossless)" or "JPEG (quality 100)"
    """

    # ── OUTPUT 1: User-drawn boxes ────────────────────────────────────────────
    st.markdown(
        """
        <div class="output-header">🖼️ Output 1 — User-Defined Boxes</div>
        <div class="output-sub">Text &amp; APPLY NOW buttons rendered exactly where you drew each box. Box outlines are invisible.</div>
        """,
        unsafe_allow_html=True,
    )

    out1 = composite_img.copy()
    has_content = (
        any(cfg["is_apply_now"] or cfg["text"].strip() for cfg in box_configs)
        if box_configs
        else False
    )

    if box_configs and has_content:
        for cfg in box_configs:
            rect         = cfg["rect"]
            is_apply_now = cfg["is_apply_now"]
            bg_rgba      = cfg["bg_rgba"]
            btn_txt_rgba = cfg["btn_txt_rgba"]
            user_text    = cfg["text"]

            if is_apply_now:
                out1 = render_apply_now_box(
                    out1, rect,
                    font_file=font_path,
                    bg_color_rgba=bg_rgba,
                    text_color=btn_txt_rgba,
                    label="APPLY NOW",
                )
            elif user_text.strip():
                x1, y1, x2, y2 = rect
                if bg_rgba != (0, 0, 0, 255):
                    bg_layer = Image.new("RGBA", out1.size, (0, 0, 0, 0))
                    ImageDraw.Draw(bg_layer).rectangle([x1, y1, x2, y2], fill=bg_rgba)
                    out1 = Image.alpha_composite(out1.convert("RGBA"), bg_layer)
                out1 = render_text_in_box(
                    out1, user_text, rect,
                    font_file=font_path,
                    color_rgba=text_color_rgba,
                    align=align_choice,
                    font_size_override=cfg["font_size"],
                )

        st.image(out1.convert("RGB"), caption="Output 1 — User-defined boxes", use_column_width=True)
    else:
        st.warning("No boxes configured or no text/APPLY NOW set. Showing image only.")
        st.image(composite_img.convert("RGB"), caption="Output 1 — original image", use_column_width=True)
        out1 = composite_img.copy()

    # Download button for Output 1
    buf1 = BytesIO()
    if export_format.startswith("PNG"):
        out1.convert("RGBA").save(buf1, format="PNG", optimize=False)
        mime1, ext1 = "image/png", "png"
    else:
        out1.convert("RGB").save(buf1, format="JPEG", quality=100, subsampling=0)
        mime1, ext1 = "image/jpeg", "jpg"

    st.download_button(
        label=f"⬇️ Download Output 1 (.{ext1})",
        data=buf1.getvalue(),
        file_name=f"yes_bank_output1_userbox.{ext1}",
        mime=mime1,
    )

    divider()

    # ── OUTPUT 2: CV Auto-placement ───────────────────────────────────────────
    st.markdown(
        """
        <div class="output-header">🤖 Output 2 — CV Smart Auto-Placement</div>
        <div class="output-sub">Saliency detection finds the emptiest region and places text there. APPLY NOW button added if a box was configured.</div>
        """,
        unsafe_allow_html=True,
    )

    # Fall back to the first non-empty text box if the global field is blank
    auto_text = auto_text_input.strip()
    if not auto_text:
        auto_text = next(
            (cfg["text"] for cfg in box_configs if not cfg["is_apply_now"] and cfg["text"].strip()),
            "",
        )

    out2          = composite_img.copy()
    rendered_out2 = False

    if auto_text:
        with st.spinner("Running CV saliency analysis…"):
            coords = find_best_text_location(composite_img.convert("RGB"))

        st.markdown(
            f'<span class="info-pill">🎯 Auto-placed → <strong>{coords["half"].upper()}</strong> half</span>',
            unsafe_allow_html=True,
        )
        out2 = add_text_auto(
            out2, auto_text, coords,
            font_file=font_path,
            color_rgba=text_color_rgba,
            font_size_override=global_font_size,
        )
        rendered_out2 = True

    # Overlay the APPLY NOW button on Output 2 if one was configured
    if apply_now_box_rect is not None:
        apply_cfg = box_configs[apply_now_box_idx]
        out2 = render_apply_now_box(
            out2, apply_now_box_rect,
            font_file=font_path,
            bg_color_rgba=apply_cfg["bg_rgba"],
            text_color=apply_cfg["btn_txt_rgba"],
            label="APPLY NOW",
        )
        rendered_out2 = True

    if rendered_out2:
        st.image(out2.convert("RGB"), caption="Output 2 — CV smart placement", use_column_width=True)

        buf2 = BytesIO()
        if export_format.startswith("PNG"):
            out2.convert("RGBA").save(buf2, format="PNG", optimize=False)
            mime2, ext2 = "image/png", "png"
        else:
            out2.convert("RGB").save(buf2, format="JPEG", quality=100, subsampling=0)
            mime2, ext2 = "image/jpeg", "jpg"

        st.download_button(
            label=f"⬇️ Download Output 2 (.{ext2})",
            data=buf2.getvalue(),
            file_name=f"yes_bank_output2_autoplace.{ext2}",
            mime=mime2,
        )
    else:
        st.info(
            "Enter text in the 'Auto-Placement' field above "
            "(or configure an APPLY NOW box) to generate Output 2."
        )
