import html

from src.utils.styles import get_tokens


def chip(text: str, tone: str = "neutral") -> str:
    """Return an HTML-escaped pill badge for tags and attendance states."""
    t = get_tokens()
    tones = {
        "neutral": (t["text"], t["border"], "transparent"),
        "success": (t["success"], t["success"], t["success_bg"]),
        "danger": (t["danger"], t["danger"], t["danger_bg"]),
    }
    fg, border, bg = tones.get(tone, tones["neutral"])
    safe = html.escape(str(text))
    return (
        f'<span style="'
        f"display: inline-block; padding: 0.24rem 0.72rem; "
        f"border-radius: 9999px; border: 1px solid {border}; background: {bg}; "
        f"color: {fg}; font-family: 'JetBrains Mono', monospace; "
        f'font-size: 0.82rem; letter-spacing: 0.04em;">{safe}</span>'
    )
