import os
import warnings

from dotenv import load_dotenv

# Missing .env is fine at import time; load_dotenv() is a no-op then.
load_dotenv()

_DEFAULT_HIGH = 0.50
_DEFAULT_LOW = 0.35
_DEFAULT_MARGIN = 0.05


def _float_env(name: str, default: float) -> float:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        warnings.warn(f"Invalid float for {name}; using default {default}", stacklevel=2)
        return default


def _load_thresholds() -> tuple[float, float, float]:
    high = _float_env("HIGH_THRESHOLD", _DEFAULT_HIGH)
    low = _float_env("LOW_THRESHOLD", _DEFAULT_LOW)
    margin = _float_env("MARGIN", _DEFAULT_MARGIN)
    if not (0.0 <= low < high <= 1.0) or not (0.0 <= margin <= 0.5):
        warnings.warn(
            "Invalid threshold bounds (require 0 <= LOW < HIGH <= 1); using defaults",
            stacklevel=2,
        )
        return _DEFAULT_HIGH, _DEFAULT_LOW, _DEFAULT_MARGIN
    return high, low, margin


SUPABASE_URL: str = (os.getenv("SUPABASE_URL") or "").strip()
SUPABASE_KEY: str = (os.getenv("SUPABASE_KEY") or "").strip()
APP_TZ: str = (os.getenv("APP_TZ") or "Asia/Kolkata").strip()
APP_DOMAIN: str = (os.getenv("APP_DOMAIN") or "http://localhost:8501").strip().rstrip("/")
ENCODER_BACKEND: str = (os.getenv("ENCODER_BACKEND") or "insightface").strip().lower()
HIGH_THRESHOLD, LOW_THRESHOLD, MARGIN = _load_thresholds()
_raw_shortage = _float_env("SHORTAGE_PERCENT", 75.0)
SHORTAGE_PERCENT: float = _raw_shortage if 0.0 < _raw_shortage < 100.0 else 75.0
