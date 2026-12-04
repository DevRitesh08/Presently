import io

import numpy as np
from PIL import Image, ImageDraw

_STATUS_COLORS = {
    "present": "#5FB98A",
    "pending_review": "#D9A441",
    "unknown": "#8E8C88",
}


def draw_boxes(image_rgb: np.ndarray, items: list[dict], max_side: int = 1024) -> bytes:
    """Draw face boxes and roll-number labels onto an RGB image and return PNG bytes."""
    img = Image.fromarray(image_rgb)
    orig_w, orig_h = img.size
    if max_side > 0 and max(orig_w, orig_h) > max_side:
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    new_w, new_h = img.size
    sx = new_w / orig_w if orig_w else 1.0
    sy = new_h / orig_h if orig_h else 1.0

    draw = ImageDraw.Draw(img)
    for item in items:
        x1, y1, x2, y2 = item["box"]
        box = (int(round(x1 * sx)), int(round(y1 * sy)), int(round(x2 * sx)), int(round(y2 * sy)))
        color = _STATUS_COLORS.get(item.get("status", "unknown"), _STATUS_COLORS["unknown"])
        draw.rectangle(box, outline=color, width=2)
        label = (item.get("label") or "").strip()
        if label:
            text_y = max(0, box[1] - 14)
            draw.rectangle((box[0], text_y, box[0] + len(label) * 7 + 8, text_y + 14), fill=color)
            draw.text((box[0] + 4, text_y + 2), label, fill="#0B0B0D")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
