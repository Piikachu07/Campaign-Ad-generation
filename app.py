"""
app.py  ←  entry point
───────────────────────
YES Bank Image Compositor
Streamlit app that lets users upload a pre-stacked banner image, draw
text/button regions on a canvas, and export two polished outputs:

  Output 1 – user-positioned text & APPLY NOW buttons
  Output 2 – CV saliency smart auto-placement

Architecture
────────────
  app.py           ← this file  (wires everything together, ~50 lines)
  config.py        ← constants: font paths, session-state defaults, logo loader
  styles.py        ← CSS injection + branded HTML helpers
  image_utils.py   ← pure PIL/OpenCV functions (zero Streamlit imports)
  ui_components.py ← Streamlit widgets for Sidebar + Steps 1–3
  outputs.py       ← Output 1 & Output 2 rendering + download buttons
"""

import streamlit as st

from config import SESSION_STATE_DEFAULTS, load_logo_b64
from styles import divider, inject_css, render_header
from ui_components import (
    render_sidebar,
    render_step1_upload,
    render_step2_canvas,
    render_step3_box_config,
)
from outputs import generate_outputs

# ── Page config (must be the very first Streamlit call) ───────────────────────
st.set_page_config(
    page_title="YES Bank Image Compositor",
    layout="wide",
    page_icon="",
)

# ── Session state initialisation ──────────────────────────────────────────────
for key, default in SESSION_STATE_DEFAULTS.items():
    if key not in st.session_state:
        st.session_state[key] = default

# ── Styles & header ───────────────────────────────────────────────────────────
inject_css()
render_header(load_logo_b64())

# ── Sidebar → settings ────────────────────────────────────────────────────────
font_path, text_color_rgba, global_font_size, export_format = render_sidebar()

# ── Step 1: Upload image ──────────────────────────────────────────────────────
render_step1_upload()

# ── Steps 2-4: only shown once an image is loaded ─────────────────────────────
if st.session_state.composite_img is not None:

    # Step 2: Draw boxes
    drawn_rects = render_step2_canvas()

    # Step 3: Configure each box + global auto-text
    (
        box_configs,
        apply_now_box_idx,
        apply_now_box_rect,
        auto_text_input,
        align_choice,
    ) = render_step3_box_config(drawn_rects, text_color_rgba)

    # Step 4: Generate button
    divider()
    if st.button("✨ Generate Both Outputs", type="primary"):
        generate_outputs(
            composite_img    = st.session_state.composite_img,
            box_configs      = box_configs,
            apply_now_box_rect = apply_now_box_rect,
            apply_now_box_idx  = apply_now_box_idx,
            auto_text_input  = auto_text_input,
            align_choice     = align_choice,
            font_path        = font_path,
            text_color_rgba  = text_color_rgba,
            global_font_size = global_font_size,
            export_format    = export_format,
        )

# ── Footer ────────────────────────────────────────────────────────────────────
divider()
st.markdown(
    """
    <div style="text-align:center;color:rgba(255,255,255,0.25);font-size:0.78rem;padding:12px 0 24px;">
      YES Bank Image Compositor · Cairo Font · Smart Text Placement · Lossless Export
    </div>
    """,
    unsafe_allow_html=True,
)
