# YES Bank Image Compositor — Architecture & Flow

---

## 1. Project Overview

YES Bank Image Compositor is a **Streamlit web application** that lets a marketing / design user:

1. Upload a pre-composed banner image (already stacked with the YES Bank template)
2. Draw rectangular regions on the image using an interactive canvas
3. Configure each region as either a **text block** or a styled **"APPLY NOW" button**
4. Generate two output images:
   - **Output 1** — text/buttons placed exactly where the user drew the boxes
   - **Output 2** — text auto-placed by a **computer vision saliency engine** that finds the emptiest region of the image

---

## 2. File Architecture

```
project/
│
├── app.py               ← Entry point  (~55 lines)
├── config.py            ← Constants & shared helpers  (~40 lines)
├── styles.py            ← CSS + branded HTML  (~90 lines)
├── image_utils.py       ← Pure image-processing  (~225 lines)
├── ui_components.py     ← Streamlit UI widgets  (~190 lines)
└── outputs.py           ← Output generation + downloads  (~130 lines)
```

### Dependency Graph

```
app.py
 ├── config.py          (no deps on other project files)
 ├── styles.py          (no deps on other project files)
 ├── ui_components.py
 │    ├── config.py
 │    └── styles.py
 └── outputs.py
      ├── image_utils.py (no deps on other project files)
      └── styles.py
```

> **Key design rule:** `image_utils.py` has **zero Streamlit imports** — it is pure
> Python/PIL/OpenCV and can be tested or reused completely independently.

---

## 3. Module-by-Module Breakdown

### 3.1 `config.py` — Central Configuration

| Item | Description |
|---|---|
| `FONT_DIR` | Absolute path to the project folder (where `.ttf` files live) |
| `CAIRO_FONTS` | Dict mapping human-readable font names → absolute `.ttf` paths |
| `LOGO_PATH` | Absolute path to `YES BANK Logo.png` |
| `SESSION_STATE_DEFAULTS` | Dict of all Streamlit session-state keys and their initial values |
| `load_logo_b64()` | Reads the logo PNG and returns a base64 string for inline HTML embedding |
| `hex_to_rgba()` | Converts a CSS `#RRGGBB` colour string to a `(R, G, B, 255)` tuple |

**Why it exists:** Any time you add a new font, change the logo path, or add a new
session-state variable, you touch **only this file**.

---

### 3.2 `styles.py` — CSS & Branded HTML

| Function | Description |
|---|---|
| `inject_css()` | Injects the full premium dark-UI stylesheet via `st.markdown` |
| `render_header(logo_b64)` | Renders the YES Bank logo bar at the top of the page |
| `divider()` | Renders a thin gradient horizontal rule |
| `step_card(label, title)` | Renders a titled step card (e.g. "Step 1 / Upload Image") |

The CSS defines a dark-gradient background, glassmorphism step cards, blue accent
colour (`#00a3ff`), pill badges, and hover-lift button animations. All visual
changes to the app UI are contained here.

---

### 3.3 `image_utils.py` — Pure Image Processing

This module has **no Streamlit dependency** and contains all PIL + OpenCV logic.

#### `find_best_text_location(image)` → `dict`

```
Input  : PIL Image (RGB)
Output : dict { xmin, ymin, xmax, ymax, align, half }
```

**How it works:**

```
Step 1 → Convert PIL image to OpenCV (BGR) format
Step 2 → Run SpectralResidual saliency detector
           (falls back to Canny edge map if saliency unavailable)
Step 3 → Add a vertical bias gradient (higher weight toward bottom)
           so the engine naturally prefers bottom placement (foot-of-banner text)
Step 4 → Split the combined heat-map into 4 halves (left/right/top/bottom)
Step 5 → Pick the half with the LOWEST average score (least busy / most empty)
Step 6 → Return that half's bounding-box fractions + alignment hint
```

#### `render_text_in_box(image, text, box_px, font_file, ...)` → `Image`

```
Input  : PIL Image, text string, pixel rectangle (x1,y1,x2,y2), .ttf path
Output : RGBA PIL Image with text rendered inside the box
```

**Algorithm:**
1. Calculate inner padding from the box size
2. Start at `font_size_override` (or auto-calculate from box height)
3. Loop: wrap text to fit `inner_w`, measure rendered size, shrink by 1px if overflow
4. Draw a drop-shadow pass (black, 130 alpha) then the actual text pass (user colour)

#### `render_apply_now_box(image, box_px, font_file, ...)` → `Image`

```
Input  : PIL Image, pixel rectangle, .ttf path, bg colour, text colour
Output : RGBA PIL Image with a filled rounded-rectangle button
```

**Algorithm:**
1. Draw a rounded-rectangle background (with Pillow < 9.2 fallback using circles + rects)
2. Alpha-composite the button layer onto the image
3. Auto-shrink font until label fits inside the button with padding
4. Draw label with `anchor="mm"` (perfectly centred); shadow pass first, then colour

#### `add_text_auto(image, text, coords, font_file, ...)` → `Image`

```
Input  : PIL Image, text string, coords dict from find_best_text_location()
Output : RGBA PIL Image with gradient + auto-placed text
```

**Algorithm:**
1. Build a directional gradient overlay (black fade from the detected edge inward,
   max alpha 155) to create contrast behind the text
2. Alpha-composite the gradient onto the image
3. Auto-size font + wrap text to fit the detected half-region
4. Draw with drop-shadow + colour passes

---

### 3.4 `ui_components.py` — Streamlit UI Widgets

Each function maps 1-to-1 with a visible step in the app.

#### `render_sidebar()` → `(font_path, text_color_rgba, global_font_size, export_format)`

Renders the left sidebar with:
- Font-weight selectbox (drives `font_path`)
- Text colour picker → `text_color_rgba` via `hex_to_rgba()`
- Global font-size slider (used by Output 2 auto-placement)
- Export format radio (PNG lossless / JPEG quality 100)

#### `render_step1_upload()` → `None` (side-effects on session state)

Renders the Step 1 upload card. On file upload:
- Converts image to RGBA
- Serialises it to PNG bytes for the canvas background
- Computes a `scale` factor so the canvas fits ≤ 900 px wide
- Writes `composite_img`, `composite_bytes`, `canvas_w`, `canvas_h`, `scale` to `st.session_state`

#### `render_step2_canvas()` → `list[tuple]`

Renders the Step 2 `st_canvas` drawable rectangle widget. On each interaction:
- Reads `canvas_result.json_data["objects"]`
- Filters to `type == "rect"` objects
- Scales canvas coordinates back to original-image pixels using the stored `scale`
- Returns `drawn_rects` as a list of `(px1, py1, px2, py2)` tuples

#### `render_step3_box_config(drawn_rects, text_color_rgba)` → `(box_configs, ...)`

For each rectangle in `drawn_rects`, renders:
- Checkbox — "Make this an APPLY NOW button"
- Colour picker — background colour
- Colour picker — text/button label colour
- Text input — copy for text boxes
- Number input — per-box font size override

Also renders the global **auto-text input** (for Output 2) and the **alignment radio**.

Returns:
- `box_configs` — list of per-box dicts
- `apply_now_box_idx` / `apply_now_box_rect` — first APPLY NOW box (used by Output 2)
- `auto_text_input` — text for CV smart placement
- `align_choice` — text alignment

---

### 3.5 `outputs.py` — Output Generation

#### `generate_outputs(composite_img, box_configs, ..., export_format)` → `None`

**Output 1 pipeline:**

```
composite_img (copy)
    │
    ├── for each box_config:
    │    ├── is_apply_now = True  →  render_apply_now_box()
    │    └── is_apply_now = False →  optional bg fill + render_text_in_box()
    │
    ├── st.image()         ← display
    └── st.download_button ← PNG or JPEG
```

**Output 2 pipeline:**

```
composite_img (copy)
    │
    ├── find_best_text_location()  ← CV saliency (spinner shown)
    ├── add_text_auto()            ← gradient + auto-placed text
    ├── render_apply_now_box()     ← if user configured one (same rect as Output 1)
    │
    ├── st.image()         ← display
    └── st.download_button ← PNG or JPEG
```

---

### 3.6 `app.py` — Entry Point

The entry point is intentionally minimal (~55 lines). It:

1. Calls `st.set_page_config()` (must be the very first Streamlit call)
2. Initialises `st.session_state` from `SESSION_STATE_DEFAULTS`
3. Injects CSS and renders the header
4. Calls `render_sidebar()` → collects settings
5. Calls `render_step1_upload()` → waits for image
6. If image is loaded:
   - Calls `render_step2_canvas()` → gets drawn rectangles
   - Calls `render_step3_box_config()` → gets box configurations
   - Shows the **Generate** button
   - On click → calls `generate_outputs()` with all collected data
7. Renders the footer

---

## 4. Complete User-to-Output Data Flow

```
USER ACTION                  FUNCTION CALLED              DATA PRODUCED
────────────────────────────────────────────────────────────────────────────
Select font & colour         render_sidebar()          →  font_path
                                                           text_color_rgba
                                                           global_font_size
                                                           export_format

Upload image                 render_step1_upload()     →  session_state:
                                                             composite_img (RGBA)
                                                             composite_bytes (PNG)
                                                             canvas_w / canvas_h
                                                             scale

Draw rectangles on canvas    render_step2_canvas()     →  drawn_rects [(x1,y1,x2,y2)]

Configure each rectangle     render_step3_box_config() →  box_configs [dict per box]
  (text / APPLY NOW /                                      apply_now_box_rect
   colours / font size)                                    auto_text_input
                                                           align_choice

Click "Generate"             generate_outputs()
  ├─ Output 1                  render_apply_now_box()   →  RGBA image (button stamped)
  │                            render_text_in_box()     →  RGBA image (text stamped)
  │
  └─ Output 2                  find_best_text_location()→  coords dict (half + bbox)
                               add_text_auto()          →  RGBA image (gradient + text)
                               render_apply_now_box()   →  RGBA image (button stamped)

User clicks Download         st.download_button        →  PNG or JPEG file
```

---

## 5. Session State Reference

All persistent state lives in `st.session_state`. Initialised by `config.SESSION_STATE_DEFAULTS`.

| Key | Type | Set by | Used by |
|---|---|---|---|
| `composite_img` | `PIL.Image` | `render_step1_upload` | `render_step2_canvas`, `generate_outputs` |
| `composite_bytes` | `bytes` | `render_step1_upload` | `render_step2_canvas` (canvas background) |
| `text_boxes` | `list` | `render_step1_upload` | reserved for future use |
| `canvas_w` | `int` | `render_step1_upload` | `render_step2_canvas` |
| `canvas_h` | `int` | `render_step1_upload` | `render_step2_canvas` |
| `scale` | `float` | `render_step1_upload` | `render_step2_canvas` (coord back-projection) |

---

## 6. Adding / Modifying Features

| What you want to change | File to edit |
|---|---|
| Add a new Cairo / custom font | `config.py` → `CAIRO_FONTS` dict |
| Change colours, card styles, CSS | `styles.py` → `_CSS` string |
| Tweak CV saliency / gradient logic | `image_utils.py` |
| Add a new sidebar control | `ui_components.py` → `render_sidebar()` |
| Add a new per-box control (e.g. opacity) | `ui_components.py` → `render_step3_box_config()` |
| Change how Output 1/2 are rendered | `outputs.py` → `generate_outputs()` |
| Change page layout / step order | `app.py` |

---

## 7. External Dependencies

| Package | Purpose |
|---|---|
| `streamlit` | Web UI framework |
| `streamlit-drawable-canvas` | Interactive rectangle-drawing canvas widget |
| `Pillow` (PIL) | Image loading, drawing, compositing, font rendering |
| `opencv-python` | Saliency map computation, Canny edge fallback |
| `numpy` | Array operations for saliency heat-maps |

Install all with:
```bash
pip install -r requirements.txt
```

Run the app with:
```bash
streamlit run app.py
```
