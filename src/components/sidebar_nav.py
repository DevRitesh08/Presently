import html

import streamlit as st

from src.utils.session import logout
from src.utils.styles import get_tokens, theme_toggle_button


def sidebar_nav(
    items: list[str],
    state_key: str,
    user_name: str,
    badge_counts: dict[str, int] | None = None,
) -> str:
    """Render sidebar branding, page navigation, user name, theme switch, and logout."""
    t = get_tokens()
    counts = badge_counts or {}
    if state_key not in st.session_state or st.session_state[state_key] not in items:
        st.session_state[state_key] = items[0]

    def _format_item(name: str) -> str:
        n = counts.get(name, 0)
        return f"{name} ({n})" if n > 0 else name

    with st.sidebar:
        st.markdown(
            f"""
            <div style="
                font-family: 'Inter Tight', sans-serif;
                font-weight: 300;
                font-size: 1.65rem;
                letter-spacing: -0.02em;
                color: {t["text"]};
                margin-bottom: 1.25rem;
            ">Presently <span style="font-size: 0.8rem; color: {t["muted"]};
                vertical-align: super;">(c)</span></div>
            """,
            unsafe_allow_html=True,
        )

        selected = st.radio(
            "Navigation",
            options=items,
            index=items.index(st.session_state[state_key]),
            format_func=_format_item,
            label_visibility="collapsed",
            key=f"{state_key}_radio",
        )
        st.session_state[state_key] = selected

        st.divider()
        safe_name = html.escape(user_name)
        st.markdown(
            f'<div style="font-size: 0.95rem; color: {t["muted"]}; '
            f'margin-bottom: 0.65rem;">{safe_name}</div>',
            unsafe_allow_html=True,
        )
        theme_toggle_button(key=f"{state_key}_theme_btn", use_container_width=True)
        if st.button("Log out", use_container_width=True, key=f"{state_key}_logout_btn"):
            logout()
            st.rerun()

    return selected
