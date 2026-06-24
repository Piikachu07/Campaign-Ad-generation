"""
styles.py
─────────
All custom CSS and branded HTML for YES Bank Image Compositor.
Call inject_css() once at app startup, then render_header() for the logo bar.
"""

import streamlit as st

# ── CSS ────────────────────────────────────────────────────────────────────────
_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp { background: linear-gradient(135deg, #0a0a1a 0%, #0d1b2a 50%, #0a0a1a 100%); min-height: 100vh; }
.main-header {
    display: inline-block;
    width: fit-content;
    border: 1px solid rgba(0,163,255,0.2); border-radius: 12px;
    padding: 0; margin-bottom: 28px; overflow: hidden;
    box-shadow: 0 8px 32px rgba(0,163,255,0.08);
}
.main-header img.logo-full {
    display: block;
    width: 220px;
    height: auto;
    border-radius: 11px;
}
.step-card {
    background: linear-gradient(145deg, #131325, #1a1a35);
    border: 1px solid rgba(0,163,255,0.15); border-radius: 14px;
    padding: 20px 24px; margin-bottom: 18px;
}
.step-label { color: #00a3ff; font-size: 0.72rem; font-weight: 700; letter-spacing: 2px; text-transform: uppercase; margin-bottom: 6px; }
.step-title { color: #ffffff; font-size: 1.05rem; font-weight: 600; margin-bottom: 14px; }
.info-pill    { display:inline-block; background:rgba(0,163,255,0.12); border:1px solid rgba(0,163,255,0.3); color:#00a3ff; font-size:0.78rem; font-weight:600; padding:4px 12px; border-radius:20px; margin:3px 2px; }
.success-pill { display:inline-block; background:rgba(0,212,170,0.12); border:1px solid rgba(0,212,170,0.3); color:#00d4aa; font-size:0.78rem; font-weight:600; padding:4px 12px; border-radius:20px; margin:3px 2px; }
.warn-pill    { display:inline-block; background:rgba(255,165,0,0.12);  border:1px solid rgba(255,165,0,0.3);  color:#ffa500; font-size:0.78rem; font-weight:600; padding:4px 12px; border-radius:20px; margin:3px 2px; }
.output-header { color:#ffffff; font-size:1.1rem; font-weight:700; margin:18px 0 10px; padding-bottom:8px; border-bottom:2px solid rgba(0,163,255,0.25); }
.output-sub    { color:rgba(255,255,255,0.5); font-size:0.8rem; margin-bottom:12px; }
.fancy-divider { height:1px; background:linear-gradient(90deg,transparent,rgba(0,163,255,0.4),transparent); margin:24px 0; }
section[data-testid="stSidebar"] { background:linear-gradient(180deg,#0d1117 0%,#0a0a1a 100%) !important; border-right:1px solid rgba(0,163,255,0.12); }
section[data-testid="stSidebar"] .stMarkdown, section[data-testid="stSidebar"] label { color:rgba(255,255,255,0.8) !important; }
div.stButton > button[kind="primary"] {
    background:linear-gradient(135deg,#00a3ff,#0070e0) !important; border:none !important;
    border-radius:10px !important; color:white !important; font-weight:700 !important;
    font-size:0.95rem !important; padding:0.6rem 1.8rem !important;
    box-shadow:0 4px 20px rgba(0,163,255,0.35) !important; transition:all 0.2s ease !important;
}
div.stButton > button[kind="primary"]:hover { transform:translateY(-2px) !important; box-shadow:0 8px 28px rgba(0,163,255,0.5) !important; }
</style>
"""


def inject_css() -> None:
    """Inject the full premium dark-UI stylesheet into the Streamlit page."""
    st.markdown(_CSS, unsafe_allow_html=True)


def render_header(logo_b64: str) -> None:
    """Render the YES Bank logo header bar at the top of the page."""
    if logo_b64:
        logo_html = f'<img class="logo-full" src="data:image/png;base64,{logo_b64}" alt="YES Bank">'
    else:
        logo_html = '<div style="padding:28px 36px;"><h1 style="margin:0;color:#fff;">YES Bank Image Compositor</h1></div>'

    st.markdown(
        f'<div class="main-header">{logo_html}</div>',
        unsafe_allow_html=True,
    )


def divider() -> None:
    """Render a thin gradient divider line."""
    st.markdown("<div class='fancy-divider'></div>", unsafe_allow_html=True)


def step_card(step_label: str, step_title: str) -> None:
    """Render a titled step card (Step 1 / Step 2 etc.)."""
    st.markdown(
        f"""
        <div class="step-card">
          <div class="step-label">{step_label}</div>
          <div class="step-title">{step_title}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
