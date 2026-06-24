"""
ui_components.py
────────────────
All Streamlit UI widgets for YES Bank Image Compositor.

Each render_* function corresponds to one step in the user flow and returns
structured data so the caller (app.py) can pass it between steps cleanly.

Functions
─────────
render_sidebar()          → (font_path, text_color_rgba, global_font_size, export_format)
render_step1_upload()     → None  (writes composite_img / composite_bytes to session state)
render_step2_canvas()     → list[tuple]  (drawn_rects in original-image pixels)
render_step3_box_config() → (box_configs, apply_now_box_idx, apply_now_box_rect,
                              auto_text_input, align_choice)
"""

from __future__ import annotations

from io import BytesIO

import streamlit as st
from PIL import Image
from streamlit_drawable_canvas import st_canvas

from config import CAIRO_FONTS, hex_to_rgba
from styles import divider, step_card


# ══════════════════════════════════════════════════════════════════════════════
# Sidebar
# ══════════════════════════════════════════════════════════════════════════════

def render_sidebar() -> tuple:
    """
    Renders the left sidebar (font, text colour, font size, export format).

    Returns
    -------
    font_path       : str   – absolute path to the selected .ttf file
    text_color_rgba : tuple – (R, G, B, 255)
    global_font_size: int   – starting font size for Output 2 auto-placement
    export_format   : str   – "PNG (lossless)" or "JPEG (quality 100)"
    """
    with st.sidebar:
        st.markdown("### 🔤 Font Settings")

        selected_font_name = st.selectbox(
            "Font Weight", list(CAIRO_FONTS.keys()), index=0
        )
        font_path = CAIRO_FONTS[selected_font_name]

        text_color_hex  = st.color_picker("Text Colour", value="#FFFFFF")
        text_color_rgba = hex_to_rgba(text_color_hex)

        divider()
        st.markdown("### 🔡 Text Size")
        st.caption(
            "Global size for Output 2 (auto-placement). "
            "Each box in Step 3 has its own size control."
        )
        global_font_size = st.slider(
            "Font Size (px)",
            min_value=8, max_value=300, value=60, step=1,
            help="Starting font size. The engine will shrink it automatically if text overflows the region.",
        )

        divider()
        st.markdown("### 📤 Export Format")
        export_format = st.radio(
            "Format", ["PNG (lossless)", "JPEG (quality 100)"], index=0
        )

    return font_path, text_color_rgba, global_font_size, export_format


# ══════════════════════════════════════════════════════════════════════════════
# Step 1 – Upload
# ══════════════════════════════════════════════════════════════════════════════

def render_step1_upload() -> None:
    """
    Renders the Step 1 file-uploader card.

    Side-effects: populates st.session_state keys:
        composite_img, composite_bytes, text_boxes,
        canvas_w, canvas_h, scale
    """
    step_card("Step 1", "📂 Upload Your Image (with template already stacked)")

    uploaded = st.file_uploader(
        "Upload the final stacked image (JPG / PNG)",
        type=["jpg", "jpeg", "png"],
        key="base_img",
    )

    if uploaded:
        img_obj = Image.open(uploaded)
        st.markdown(
            f'<span class="info-pill">📐 {img_obj.width} × {img_obj.height} px</span>',
            unsafe_allow_html=True,
        )
        st.image(uploaded, caption="Uploaded Image", use_column_width=True)

        composite = img_obj.convert("RGBA")
        buf = BytesIO()
        composite.save(buf, format="PNG")

        st.session_state.composite_img   = composite
        st.session_state.composite_bytes = buf.getvalue()
        st.session_state.text_boxes      = []

        orig_w, orig_h = composite.size
        scale = min(1.0, 900 / orig_w)
        st.session_state.canvas_w = int(orig_w * scale)
        st.session_state.canvas_h = int(orig_h * scale)
        st.session_state.scale    = scale


# ══════════════════════════════════════════════════════════════════════════════
# Step 2 – Draw boxes on canvas
# ══════════════════════════════════════════════════════════════════════════════

def render_step2_canvas() -> list[tuple]:
    """
    Renders the Step 2 drawable canvas and parses drawn rectangles.

    Returns
    -------
    drawn_rects : list of (px1, py1, px2, py2) tuples in original-image pixels
    """
    divider()
    step_card("Step 2", "✏️ Draw Boxes on the Image")
    st.markdown(
        """
        > **How to use:** Draw rectangles on the canvas below.
        > Each box can hold text **or** an APPLY NOW button — configure each below.
        > Boxes won't be visible in the final output, only their content.
        """
    )

    canvas_w = st.session_state.canvas_w
    canvas_h = st.session_state.canvas_h
    scale    = st.session_state.scale
    orig_w, orig_h = st.session_state.composite_img.size

    canvas_result = st_canvas(
        fill_color       = "rgba(0, 163, 255, 0.10)",
        stroke_width     = 2,
        stroke_color     = "#00a3ff",
        background_image = Image.open(BytesIO(st.session_state.composite_bytes)),
        update_streamlit = True,
        height           = canvas_h,
        width            = canvas_w,
        drawing_mode     = "rect",
        key              = "canvas_draw",
        display_toolbar  = True,
    )

    drawn_rects: list[tuple] = []
    if canvas_result.json_data is not None:
        for obj in canvas_result.json_data.get("objects", []):
            if obj.get("type") == "rect":
                cx1 = obj.get("left", 0)
                cy1 = obj.get("top",  0)
                cw  = obj.get("width",  0) * obj.get("scaleX", 1)
                ch  = obj.get("height", 0) * obj.get("scaleY", 1)
                px1 = max(0, min(int(cx1 / scale), orig_w))
                py1 = max(0, min(int(cy1 / scale), orig_h))
                px2 = max(0, min(int((cx1 + cw) / scale), orig_w))
                py2 = max(0, min(int((cy1 + ch) / scale), orig_h))
                if px2 - px1 > 5 and py2 - py1 > 5:
                    drawn_rects.append((px1, py1, px2, py2))

    if drawn_rects:
        st.markdown(
            f'<span class="info-pill">📦 {len(drawn_rects)} box(es) detected</span>',
            unsafe_allow_html=True,
        )

    return drawn_rects


# ══════════════════════════════════════════════════════════════════════════════
# Step 3 – Configure each box
# ══════════════════════════════════════════════════════════════════════════════

def render_step3_box_config(
    drawn_rects: list[tuple],
    text_color_rgba: tuple,
) -> tuple:
    """
    Renders Step 3 per-box configuration controls plus global auto-text input.

    Parameters
    ----------
    drawn_rects     : list of (px1, py1, px2, py2) from render_step2_canvas()
    text_color_rgba : (R, G, B, 255) from the sidebar colour picker

    Returns
    -------
    box_configs          : list[dict]  – one dict per box
    apply_now_box_idx    : int | None  – index of first APPLY NOW box
    apply_now_box_rect   : tuple | None – rect of first APPLY NOW box
    auto_text_input      : str         – text for Output 2 auto-placement
    align_choice         : str         – "left" | "center" | "right"
    """
    divider()
    step_card("Step 3", "🔵 Configure Each Box — Text · APPLY NOW · Colours")

    box_configs:        list[dict]  = []
    apply_now_box_idx:  int | None  = None
    apply_now_box_rect: tuple | None = None

    if drawn_rects:
        for i, rect in enumerate(drawn_rects):
            px1, py1, px2, py2 = rect
            bw_px = px2 - px1
            bh_px = py2 - py1

            st.markdown(
                f'<div style="color:#00a3ff;font-weight:700;margin-top:16px;">'
                f'Box {i + 1} &nbsp;<span style="color:rgba(255,255,255,0.35);'
                f'font-size:0.78rem;font-weight:400;">{bw_px}×{bh_px} px</span></div>',
                unsafe_allow_html=True,
            )

            col_a, col_b, col_c = st.columns([3, 1.4, 1.4])

            with col_a:
                is_apply = st.checkbox(
                    "🔵 Make this an APPLY NOW button",
                    key=f"is_apply_{i}",
                    value=False,
                    help="Renders a styled filled-button with 'APPLY NOW' centred in the box.",
                )

            with col_b:
                default_bg = "#0064FF" if is_apply else "#000000"
                bg_hex     = st.color_picker("BG colour", value=default_bg, key=f"bg_color_{i}")
                bg_clean   = bg_hex.lstrip("#")
                bg_rgba    = tuple(int(bg_clean[j:j + 2], 16) for j in (0, 2, 4)) + (255,)

            with col_c:
                if is_apply:
                    btn_txt_hex   = st.color_picker("Text colour", value="#FFFFFF", key=f"btn_txt_{i}")
                    btn_txt_clean = btn_txt_hex.lstrip("#")
                    btn_txt_rgba  = tuple(int(btn_txt_clean[j:j + 2], 16) for j in (0, 2, 4)) + (255,)
                else:
                    btn_txt_rgba = text_color_rgba
                    st.empty()

            if not is_apply:
                txt_col, size_col = st.columns([3, 1])
                with txt_col:
                    user_text = st.text_input(
                        f"Text for Box {i + 1}", key=f"box_text_{i}",
                        placeholder=f"Text to place in box {i + 1}…",
                    )
                with size_col:
                    box_font_size = st.number_input(
                        "Font size (px)",
                        min_value=8, max_value=500, value=60, step=1,
                        key=f"font_size_{i}",
                        help="Font size in pixels. Auto-shrinks if text overflows the box.",
                    )
            else:
                user_text     = "APPLY NOW"
                box_font_size = 60          # irrelevant for APPLY NOW (auto-sized to button)
                if apply_now_box_idx is None:
                    apply_now_box_idx  = i
                    apply_now_box_rect = rect

            box_configs.append({
                "rect":         rect,
                "text":         user_text,
                "bg_rgba":      bg_rgba,
                "is_apply_now": is_apply,
                "btn_txt_rgba": btn_txt_rgba,
                "font_size":    box_font_size,
            })
    else:
        st.info("Draw at least one rectangle on the canvas above to configure text / APPLY NOW.")

    # Global auto-text input (Output 2)
    divider()
    auto_text_input = st.text_input(
        "📍 Text for Auto-Placement (Output 2 — CV smart placement)",
        placeholder="Enter the text for smart CV placement…",
        key="auto_text",
    )
    align_choice = st.radio(
        "Text alignment (both outputs)", ["left", "center", "right"], horizontal=True
    )

    return box_configs, apply_now_box_idx, apply_now_box_rect, auto_text_input, align_choice
