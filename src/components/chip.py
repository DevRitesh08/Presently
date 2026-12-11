import html

from src.utils.styles import TOKENS

_TONES = {
    "neutral": (TOKENS["text"], TOKENS["border"], "transparent"),
    "success": (TOKENS["success"], TOKENS["success"], "rgba(95, 185, 138, 0.10)"),
    "danger": (TOKENS["danger"], TOKENS["danger"], "rgba(217, 96, 76, 0.10)"),
}


def chip(text: str, tone: str = "neutral") -> str:
    """Return an HTML-escaped pill badge for tags and attendance states."""
    fg, border, bg = _TONES.get(tone, _TONES["neutral"])
    safe = html.escape(str(text))
    return (
        f'<span style="'
        f"display: inline-block; padding: 0.24rem 0.72rem; "
        f"border-radius: 9999px; border: 1px solid {border}; background: {bg}; "
        f"color: {fg}; font-family: 'JetBrains Mono', monospace; "
        f'font-size: 0.82rem; letter-spacing: 0.04em;">{safe}</span>'
    )
