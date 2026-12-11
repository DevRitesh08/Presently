import io

import numpy as np
from PIL import Image, ImageOps


def to_rgb_array(file, max_side: int = 1280) -> np.ndarray:
    """Decode an uploaded or camera image with EXIF rotation into a downscaled RGB array."""
    img = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
    if max_side > 0 and max(img.size) > max_side:
        img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return np.asarray(img, dtype=np.uint8)


def make_thumbnail_bytes(image_rgb: np.ndarray, max_side: int = 96) -> bytes:
    """Encode an RGB array as small PNG bytes for UI thumbnails."""
    img = Image.fromarray(image_rgb)
    img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
