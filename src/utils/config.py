import os
import warnings

from dotenv import load_dotenv

# Missing .env is fine at import time; load_dotenv() is a no-op then.
load_dotenv()

_DEFAULT_HIGH = 0.50
_DEFAULT_LOW = 0.35
_DEFAULT_MARGIN = 0.05


def get_setting(name: str, default: str = "") -> str:
    """Read a setting from environment variables first, then Streamlit secrets."""
    env_val = (os.getenv(name) or "").strip()
    if env_val:
        return env_val
    try:
        import streamlit as st

        secret_val = st.secrets.get(name)
        if secret_val is not None:
            text = str(secret_val).strip()
            if text:
                return text
    except Exception:
        pass
    return default


def _float_env(name: str, default: float) -> float:
    raw = get_setting(name)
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


SUPABASE_URL: str = get_setting("SUPABASE_URL")
SUPABASE_KEY: str = get_setting("SUPABASE_KEY")
APP_TZ: str = get_setting("APP_TZ", "Asia/Kolkata")
APP_DOMAIN: str = get_setting("APP_DOMAIN", "http://localhost:8501").rstrip("/")
ENCODER_BACKEND: str = get_setting("ENCODER_BACKEND", "insightface").lower()
HIGH_THRESHOLD, LOW_THRESHOLD, MARGIN = _load_thresholds()
_raw_shortage = _float_env("SHORTAGE_PERCENT", 75.0)
SHORTAGE_PERCENT: float = _raw_shortage if 0.0 < _raw_shortage < 100.0 else 75.0
