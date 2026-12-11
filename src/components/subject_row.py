import html
from collections.abc import Callable

import streamlit as st

from src.components.chip import chip
from src.utils.styles import get_tokens


def subject_row(
    name: str,
    code: str,
    stats: list[str] | str = "",
    progress: float | None = None,
    badges_html: list[str] | None = None,
    render_actions: Callable[[], None] | None = None,
    key: str = "",
) -> None:
    """Render a bordered horizontal row for one subject."""
    t = get_tokens()
    with st.container(border=True, key=key or None):
        left, mid, right = st.columns([3.2, 2.2, 2.2], vertical_alignment="center")
        with left:
            safe_name = html.escape(name)
            badges = " ".join([chip(code)] + (badges_html or []))
            st.markdown(
                f'<div style="padding: 0.2rem 0 0.35rem 0;">'
                f'<div style="font-size: 1.12rem; font-weight: 500; color: {t["text"]}; '
                f'margin-bottom: 0.55rem;">{safe_name}</div>'
                f'<div style="line-height: 1.8;">{badges}</div>'
                f"</div>",
                unsafe_allow_html=True,
            )
        with mid:
            stat_items = [stats] if isinstance(stats, str) else list(stats)
            lines = "".join(
                f'<div style="font-family: \'JetBrains Mono\', monospace; font-size: 0.88rem; '
                f'line-height: 1.5; color: {t["muted"]};">{html.escape(s)}</div>'
                for s in stat_items
                if s
            )
            if lines:
                st.markdown(lines, unsafe_allow_html=True)
        with right:
            if progress is not None:
                st.progress(max(0.0, min(1.0, float(progress))))
            if render_actions is not None:
                render_actions()
