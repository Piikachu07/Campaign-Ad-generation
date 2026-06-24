"""
image_utils.py
──────────────
Pure image-processing helpers for YES Bank Image Compositor.
No Streamlit imports — these functions can be called or tested independently.

Functions
─────────
find_best_text_location  – CV saliency → picks the emptiest half-region
render_text_in_box       – draws wrapped text inside a drawn rectangle
render_apply_now_box     – draws a styled filled APPLY NOW button
add_text_auto            – gradient overlay + text in the CV-detected region
"""

from __future__ import annotations

import textwrap

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont


# ══════════════════════════════════════════════════════════════════════════════
# 1. Smart text-location finder (CV saliency)
# ══════════════════════════════════════════════════════════════════════════════

def find_best_text_location(image: Image.Image) -> dict:
    """
    Returns the half-region (left / right / top / bottom) with the lowest
    combined saliency + vertical-bias score.

    Returns a dict with keys: xmin, ymin, xmax, ymax, align, half.
    """
    width, height = image.size
    halves = {
        "left":   {"xmin": 0.0, "ymin": 0.0, "xmax": 0.5, "ymax": 1.0, "align": "left",   "half": "left"},
        "right":  {"xmin": 0.5, "ymin": 0.0, "xmax": 1.0, "ymax": 1.0, "align": "right",  "half": "right"},
        "top":    {"xmin": 0.0, "ymin": 0.0, "xmax": 1.0, "ymax": 0.5, "align": "center", "half": "top"},
        "bottom": {"xmin": 0.0, "ymin": 0.5, "xmax": 1.0, "ymax": 1.0, "align": "center", "half": "bottom"},
    }

    def _pick_quietest(m):
        h, w = m.shape
        scores = {
            "left":   float(np.mean(m[:, :w // 2])),
            "right":  float(np.mean(m[:, w // 2:])),
            "top":    float(np.mean(m[:h // 2, :])),
            "bottom": float(np.mean(m[h // 2:, :])),
        }
        return halves[min(scores, key=scores.get)]

    try:
        cv_img = cv2.cvtColor(np.array(image.convert("RGB")), cv2.COLOR_RGB2BGR)
        img_h, img_w = cv_img.shape[:2]
        combined = np.zeros((img_h, img_w), dtype=np.float32)

        # Layer 1: spectral-residual saliency (falls back to edge map)
        try:
            sal = cv2.saliency.StaticSaliencySpectralResidual_create()
            ok, sal_map = sal.computeSaliency(cv_img)
            if ok:
                sal_map = cv2.GaussianBlur((sal_map * 255).astype(np.float32), (51, 51), 0)
                combined += cv2.normalize(sal_map, None, 0, 255, cv2.NORM_MINMAX)
        except Exception:
            gray  = cv2.cvtColor(cv_img, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 0), 50, 150).astype(np.float32)
            combined += edges

        # Layer 2: prefer bottom half (foot-level text)
        combined += np.tile(
            np.linspace(200, 0, img_h, dtype=np.float32)[:, np.newaxis],
            (1, img_w),
        )

        return _pick_quietest(combined)
    except Exception:
        return halves["bottom"]


# ══════════════════════════════════════════════════════════════════════════════
# 2. Text inside a drawn rectangle
# ══════════════════════════════════════════════════════════════════════════════

def render_text_in_box(
    image: Image.Image,
    text: str,
    box_px: tuple,
    font_file: str,
    color_rgba: tuple = (255, 255, 255, 255),
    padding_frac: float = 0.08,
    align: str = "left",
    font_size_override: int | None = None,
) -> Image.Image:
    """
    Auto-sizes and draws `text` inside `box_px` on a copy of `image`.

    If font_size_override is given the loop starts from that size and shrinks
    only if the text overflows the region.  Returns RGBA image.
    """
    img  = image.convert("RGBA")
    draw = ImageDraw.Draw(img)
    x1, y1, x2, y2 = box_px
    bw, bh = x2 - x1, y2 - y1
    if bw <= 0 or bh <= 0 or not text.strip():
        return img

    pad_x   = max(4, int(bw * padding_frac))
    pad_y   = max(4, int(bh * padding_frac))
    inner_w = bw - 2 * pad_x
    inner_h = bh - 2 * pad_y
    if inner_w <= 0 or inner_h <= 0:
        return img

    font_size = (
        font_size_override
        if font_size_override and font_size_override >= 8
        else max(8, min(inner_h, bh // 2))
    )

    best_font = None
    best_wrap = text
    best_th   = 0

    while font_size >= 8:
        try:
            fnt = ImageFont.truetype(font_file, font_size)
        except Exception:
            fnt = ImageFont.load_default()
        try:
            avg_cw = fnt.getbbox("A")[2]
        except Exception:
            avg_cw = font_size * 0.6
        avg_cw  = max(1, avg_cw)
        wrapped = textwrap.fill(text, width=max(1, int(inner_w / avg_cw)))
        try:
            l, t, r, b = draw.multiline_textbbox((0, 0), wrapped, font=fnt, spacing=int(font_size * 0.3))
            tw, th = r - l, b - t
        except Exception:
            tw, th = draw.multiline_textsize(wrapped, font=fnt, spacing=int(font_size * 0.3))  # type: ignore[attr-defined]
        if tw <= inner_w and th <= inner_h:
            best_font, best_wrap, best_th = fnt, wrapped, th
            break
        font_size -= 1

    if best_font is None:
        best_font = ImageFont.load_default()
        best_wrap = text

    so      = max(1, font_size // 25)
    spacing = int(font_size * 0.3)
    text_x  = x1 + pad_x
    text_y  = y1 + pad_y + max(0, (inner_h - best_th) // 2)

    draw.multiline_text(
        (text_x + so, text_y + so), best_wrap,
        font=best_font, fill=(0, 0, 0, 130), align=align, spacing=spacing,
    )
    draw.multiline_text(
        (text_x, text_y), best_wrap,
        font=best_font, fill=color_rgba, align=align, spacing=spacing,
    )
    return img


# ══════════════════════════════════════════════════════════════════════════════
# 3. APPLY NOW button
# ══════════════════════════════════════════════════════════════════════════════

def render_apply_now_box(
    image: Image.Image,
    box_px: tuple,
    font_file: str,
    bg_color_rgba: tuple = (0, 100, 255, 255),
    text_color: tuple    = (255, 255, 255, 255),
    label: str = "APPLY NOW",
) -> Image.Image:
    """
    Draws a filled rounded-rectangle button inside box_px.

    - Background fills the entire drawn box.
    - Label is perfectly centred both horizontally and vertically.
    - Font auto-shrinks so the label never leaks outside.

    Returns RGBA image.
    """
    img = image.convert("RGBA")
    x1, y1, x2, y2 = [int(v) for v in box_px]
    bw, bh = x2 - x1, y2 - y1
    if bw <= 4 or bh <= 4:
        return img

    # ── Rounded-rectangle background ──────────────────────────────────────────
    radius    = min(int(min(bw, bh) * 0.20), 60)
    btn_layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    btn_draw  = ImageDraw.Draw(btn_layer)
    try:
        btn_draw.rounded_rectangle([x1, y1, x2, y2], radius=radius, fill=bg_color_rgba)
    except AttributeError:                          # Pillow < 9.2 fallback
        btn_draw.rectangle([x1 + radius, y1, x2 - radius, y2], fill=bg_color_rgba)
        btn_draw.rectangle([x1, y1 + radius, x2, y2 - radius], fill=bg_color_rgba)
        for cx, cy in [
            (x1 + radius, y1 + radius), (x2 - radius, y1 + radius),
            (x1 + radius, y2 - radius), (x2 - radius, y2 - radius),
        ]:
            btn_draw.ellipse(
                [cx - radius, cy - radius, cx + radius, cy + radius],
                fill=bg_color_rgba,
            )

    img  = Image.alpha_composite(img, btn_layer)
    draw = ImageDraw.Draw(img)

    # ── Auto-size font ─────────────────────────────────────────────────────────
    pad_x   = max(8, int(bw * 0.08))
    pad_y   = max(4, int(bh * 0.10))
    inner_w = bw - 2 * pad_x
    inner_h = bh - 2 * pad_y

    font_size = max(8, inner_h)
    best_font = None
    best_tw = best_th = 0

    while font_size >= 8:
        try:
            fnt = ImageFont.truetype(font_file, font_size)
        except Exception:
            fnt = ImageFont.load_default()
        try:
            l, t, r, b = draw.textbbox((0, 0), label, font=fnt)
            tw, th = r - l, b - t
        except Exception:
            tw, th = draw.textsize(label, font=fnt)  # type: ignore[attr-defined]
        if tw <= inner_w and th <= inner_h:
            best_font = fnt
            best_tw, best_th = tw, th
            break
        font_size -= 1

    if best_font is None:
        best_font = ImageFont.load_default()
        try:
            l, t, r, b = draw.textbbox((0, 0), label, font=best_font)
            best_tw, best_th = r - l, b - t
        except Exception:
            best_tw, best_th = draw.textsize(label, font=best_font)  # type: ignore[attr-defined]

    # ── Perfect centring ───────────────────────────────────────────────────────
    center_x = x1 + bw // 2
    center_y = y1 + bh // 2
    so = max(1, font_size // 30)

    try:
        draw.text((center_x + so, center_y + so), label, font=best_font, fill=(0, 0, 0, 90), anchor="mm")
        draw.text((center_x, center_y), label, font=best_font, fill=text_color, anchor="mm")
    except Exception:
        try:
            bl, bt, br, bb = draw.textbbox((0, 0), label, font=best_font)
            tw_real = br - bl
            th_real = bb - bt
            text_x = center_x - tw_real // 2 - bl
            text_y = center_y - th_real // 2 - bt
        except Exception:
            text_x = center_x - best_tw // 2
            text_y = center_y - best_th // 2
        draw.text((text_x + so, text_y + so), label, font=best_font, fill=(0, 0, 0, 90))
        draw.text((text_x, text_y), label, font=best_font, fill=text_color)

    return img


# ══════════════════════════════════════════════════════════════════════════════
# 4. CV auto-placed text (Output 2)
# ══════════════════════════════════════════════════════════════════════════════

def add_text_auto(
    image: Image.Image,
    text: str,
    coords: dict,
    font_file: str,
    color_rgba: tuple = (255, 255, 255, 255),
    font_size_override: int | None = None,
) -> Image.Image:
    """
    Renders text in the CV-detected half-region with a soft directional
    gradient for contrast.

    If font_size_override is given the loop starts from that size and shrinks
    only if text overflows.  Returns RGBA image.
    """
    if not text.strip() or not coords:
        return image

    result = image.convert("RGBA")
    width, height = result.size
    half  = coords.get("half", "bottom")
    xmin  = int(coords["xmin"] * width)
    ymin  = int(coords["ymin"] * height)
    xmax  = int(coords["xmax"] * width)
    ymax  = int(coords["ymax"] * height)
    bw, bh = xmax - xmin, ymax - ymin
    pad_x   = int(width  * 0.06)
    pad_y   = int(height * 0.06)
    inner_w = bw - 2 * pad_x
    inner_h = bh - 2 * pad_y

    # ── Soft directional gradient overlay ─────────────────────────────────────
    overlay = Image.new("RGBA", result.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    MAX_A = 155
    ease  = lambda t: t * (2 - t)

    if half == "left":
        for x in range(0, int(width * 0.6)):
            od.line([(x, 0), (x, height)], fill=(0, 0, 0, int(MAX_A * ease(1 - x / (width * 0.6)))))
    elif half == "right":
        for x in range(int(width * 0.4), width):
            od.line([(x, 0), (x, height)], fill=(0, 0, 0, int(MAX_A * ease((x - width * 0.4) / (width * 0.6)))))
    elif half == "top":
        for y in range(0, int(height * 0.5)):
            od.line([(0, y), (width, y)], fill=(0, 0, 0, int(MAX_A * ease(1 - y / (height * 0.5)))))
    else:
        for y in range(int(height * 0.5), height):
            od.line([(0, y), (width, y)], fill=(0, 0, 0, int(MAX_A * ease((y - height * 0.5) / (height * 0.5)))))

    result = Image.alpha_composite(result, overlay)

    # ── Font sizing & wrapping ─────────────────────────────────────────────────
    draw = ImageDraw.Draw(result)
    font_size = (
        font_size_override
        if font_size_override and font_size_override >= 12
        else max(12, int(height * 0.07))
    )
    min_size  = 12
    best_font = None
    best_wrap = text

    while font_size >= min_size:
        try:
            fnt = ImageFont.truetype(font_file, font_size)
        except Exception:
            fnt = ImageFont.load_default()
        try:
            avg_cw = max(1, fnt.getbbox("A")[2])
        except Exception:
            avg_cw = font_size * 0.6
        wrapped = textwrap.fill(text, width=max(1, int(inner_w / avg_cw)))
        try:
            l, t, r, b = draw.multiline_textbbox((0, 0), wrapped, font=fnt, spacing=int(font_size * 0.3))
            tw, th = r - l, b - t
        except Exception:
            tw, th = draw.multiline_textsize(wrapped, font=fnt, spacing=int(font_size * 0.3))  # type: ignore[attr-defined]
        if tw <= inner_w and th <= inner_h:
            best_font, best_wrap = fnt, wrapped
            break
        font_size -= 2

    if best_font is None:
        best_font = ImageFont.load_default()
        best_wrap = text

    spacing = int(font_size * 0.3)
    so      = max(1, font_size // 22)
    align   = coords.get("align", "left")

    if   half == "left":   tx, ty = xmin + pad_x, ymin + pad_y + (inner_h // 2)
    elif half == "right":  tx, ty = xmin + pad_x, ymin + pad_y + (inner_h // 2)
    elif half == "top":    tx, ty = xmin + pad_x, ymin + pad_y
    else:                  tx, ty = xmin + pad_x, ymax - pad_y - int(height * 0.25)

    draw.multiline_text((tx + so, ty + so), best_wrap, font=best_font, fill=(0, 0, 0, 120), align=align, spacing=spacing)
    draw.multiline_text((tx, ty),           best_wrap, font=best_font, fill=color_rgba,     align=align, spacing=spacing)
    return result
