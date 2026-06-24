"""
config.py
─────────
Central configuration for YES Bank Image Compositor.
Contains font paths, session-state defaults, and the logo loader.
"""

import os
import base64

# ── Paths ──────────────────────────────────────────────────────────────────────
FONT_DIR = os.path.dirname(os.path.abspath(__file__))

# Cairo font family map  (name → absolute path)
CAIRO_FONTS: dict[str, str] = {
    "Cairo Bold":       os.path.join(FONT_DIR, "Cairo-Bold.ttf"),
    "Cairo SemiBold":   os.path.join(FONT_DIR, "Cairo-SemiBold.ttf"),
    "Cairo Regular":    os.path.join(FONT_DIR, "Cairo-Regular.ttf"),
    "Cairo Black":      os.path.join(FONT_DIR, "Cairo-Black.ttf"),
    "Cairo Light":      os.path.join(FONT_DIR, "Cairo-Light.ttf"),
    "Cairo ExtraLight": os.path.join(FONT_DIR, "Cairo-ExtraLight.ttf"),
}

LOGO_PATH = os.path.join(FONT_DIR, "YES BANK Logo.png")

# ── Session-state defaults ─────────────────────────────────────────────────────
SESSION_STATE_DEFAULTS: dict = {
    "composite_img":   None,
    "composite_bytes": None,
    "text_boxes":      [],
    "canvas_w":        800,
    "canvas_h":        450,
    "scale":           1.0,
}

# ── Helpers ────────────────────────────────────────────────────────────────────

def load_logo_b64() -> str:
    """Returns the YES Bank logo as a base64-encoded string, or '' on failure."""
    try:
        with open(LOGO_PATH, "rb") as f:
            return base64.b64encode(f.read()).decode("utf-8")
    except Exception:
        return ""


def hex_to_rgba(hex_color: str) -> tuple:
    """Convert a CSS hex color string (#RRGGBB) to an (R, G, B, 255) tuple."""
    h = hex_color.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4)) + (255,)
