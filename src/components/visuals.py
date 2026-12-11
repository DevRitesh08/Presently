import base64
import io
from pathlib import Path

import streamlit as st
from PIL import Image

from src.utils.styles import get_tokens

_DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"
_ASSET_DIRS = (_DOCS_DIR / "assets", _DOCS_DIR)

_FOCUS_Y = {
    "teacher": 0.74,
    "student": 0.73,
    "face_enroll": 0.48,
}

_VARIANT_DIMS = {
    "thumb": (240, 240, "108px"),
    "banner": (680, 250, "195px"),
    "card": (560, 350, "225px"),
}

_SVGS = {
    "teacher": """
<svg viewBox="0 0 320 180" width="100%" xmlns="http://www.w3.org/2000/svg" role="img"
     aria-label="Teacher portal illustration">
  <rect width="320" height="180" rx="12" fill="#0B0B0D"/>
  <rect x="20" y="20" width="280" height="140" rx="10" fill="#131316" stroke="#26262B"/>
  <path d="M56 54 H70 M56 54 V68 M264 54 H250 M264 54 V68
           M56 132 H70 M56 132 V118 M264 132 H250 M264 132 V118"
        stroke="#26262B" stroke-width="1.5" fill="none" stroke-linecap="round"/>
  <circle cx="160" cy="74" r="20" fill="none" stroke="#E8E4DC" stroke-width="1.6"/>
  <path d="M124 128 C124 108 196 108 196 128"
        fill="none" stroke="#E8E4DC" stroke-width="1.6" stroke-linecap="round"/>
  <circle cx="102" cy="84" r="12" fill="none" stroke="#8E8C88" stroke-width="1.2"/>
  <path d="M82 122 C82 109 122 109 122 122"
        fill="none" stroke="#8E8C88" stroke-width="1.2" stroke-linecap="round"/>
  <circle cx="218" cy="84" r="12" fill="none" stroke="#8E8C88" stroke-width="1.2"/>
  <path d="M198 122 C198 109 238 109 238 122"
        fill="none" stroke="#8E8C88" stroke-width="1.2" stroke-linecap="round"/>
  <circle cx="182" cy="54" r="4" fill="#5FB98A"/>
</svg>
""",
    "student": """
<svg viewBox="0 0 320 180" width="100%" xmlns="http://www.w3.org/2000/svg" role="img"
     aria-label="Student portal illustration">
  <rect width="320" height="180" rx="12" fill="#0B0B0D"/>
  <rect x="20" y="20" width="280" height="140" rx="10" fill="#131316" stroke="#26262B"/>
  <path d="M104 46 H118 M104 46 V60 M216 46 H202 M216 46 V60
           M104 134 H118 M104 134 V120 M216 134 H202 M216 134 V120"
        stroke="#E8E4DC" stroke-width="1.6" fill="none" stroke-linecap="round"/>
  <ellipse cx="160" cy="84" rx="22" ry="28" fill="none" stroke="#E8E4DC" stroke-width="1.6"/>
  <line x1="126" y1="84" x2="194" y2="84" stroke="#5FB98A" stroke-width="1.4"
        stroke-dasharray="4 4"/>
  <path d="M138 128 C144 118 176 118 182 128"
        fill="none" stroke="#8E8C88" stroke-width="1.4" stroke-linecap="round"/>
  <circle cx="216" cy="46" r="3.5" fill="#5FB98A"/>
</svg>
""",
    "face_enroll": """
<svg viewBox="0 0 320 140" width="100%" xmlns="http://www.w3.org/2000/svg" role="img"
     aria-label="Biometric enrollment visual">
  <rect width="320" height="140" rx="12" fill="#131316" stroke="#26262B"/>
  <ellipse cx="160" cy="70" rx="28" ry="36" fill="none" stroke="#E8E4DC" stroke-width="1.5"/>
  <path d="M114 34 H126 M114 34 V46 M206 34 H194 M206 34 V46
           M114 106 H126 M114 106 V94 M206 106 H194 M206 106 V94"
        stroke="#8E8C88" stroke-width="1.4" fill="none" stroke-linecap="round"/>
  <circle cx="206" cy="34" r="3.5" fill="#5FB98A"/>
</svg>
""",
}


def find_asset(name: str, asset_dir: Path | None = None) -> Path | None:
    """Return the first matching image file in docs/assets/ or docs/ for the given stem."""
    dirs = (asset_dir,) if asset_dir is not None else _ASSET_DIRS
    for base in dirs:
        for ext in (".png", ".webp", ".jpg", ".jpeg"):
            candidate = base / f"{name}{ext}"
            if candidate.is_file():
                return candidate
    return None


@st.cache_data(show_spinner=False)
def _cached_data_uri(
    path_str: str,
    mtime_ns: int,
    focus_y: float,
    target_w: int,
    target_h: int,
) -> str:
    del mtime_ns  # Used strictly to invalidate cache when file changes on disk.
    raw_path = Path(path_str)
    try:
        with Image.open(raw_path) as img:
            rgb = img.convert("RGB")
            src_w, src_h = rgb.size
            crop_w = src_w
            crop_h = min(src_h, max(1, int(round(src_w * (target_h / target_w)))))
            top_max = max(0, src_h - crop_h)
            top = int(round(max(0.0, min(1.0, focus_y)) * top_max))
            cropped = rgb.crop((0, top, crop_w, top + crop_h))
            resized = cropped.resize((target_w, target_h), Image.Resampling.LANCZOS)
            buf = io.BytesIO()
            resized.save(buf, format="WEBP", quality=86, method=4)
            encoded = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:image/webp;base64,{encoded}"
    except Exception:
        encoded = base64.b64encode(raw_path.read_bytes()).decode("ascii")
        return f"data:image/png;base64,{encoded}"


def render_visual(name: str, variant: str = "card") -> None:
    """Render a cached, cropped image from docs/assets/ or docs/, or its minimalist SVG."""
    t = get_tokens()
    path = find_asset(name)
    if path is not None:
        target_w, target_h, css_height = _VARIANT_DIMS.get(variant, _VARIANT_DIMS["card"])
        uri = _cached_data_uri(
            str(path),
            path.stat().st_mtime_ns,
            _FOCUS_Y.get(name, 0.5),
            target_w,
            target_h,
        )
        st.markdown(
            f'<div style="margin-bottom: 0.75rem; overflow: hidden; border-radius: 12px; '
            f'border: 1px solid {t["border"]}; background: #0B0B0D;">'
            f'<img src="{uri}" alt="{name}" '
            f'style="display: block; width: 100%; height: {css_height}; object-fit: cover;" />'
            f"</div>",
            unsafe_allow_html=True,
        )
        return

    svg = _SVGS.get(name)
    if svg:
        st.markdown(
            f'<div style="margin-bottom: 0.75rem; overflow: hidden; border-radius: 12px;">'
            f"{svg}</div>",
            unsafe_allow_html=True,
        )
