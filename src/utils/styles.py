import html

import streamlit as st

TOKENS = {
    "bg": "#0B0B0D",
    "surface": "#131316",
    "raised": "#2B2A29",
    "border": "#26262B",
    "text": "#F2F0EC",
    "muted": "#8E8C88",
    "accent": "#E8E4DC",
    "info": "#10131F",
    "success": "#5FB98A",
    "danger": "#D9604C",
}


def apply_theme() -> None:
    """Inject Presently dark editorial fonts, tokens, and component overrides."""
    t = TOKENS
    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;400;500&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"], .stApp {{
        background-color: {t["bg"]};
        color: {t["text"]};
        font-family: 'Inter Tight', -apple-system, BlinkMacSystemFont, sans-serif;
        font-weight: 400;
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    #MainMenu, footer, [data-testid="stDeployButton"], [data-testid="stStatusWidget"] {{
        visibility: hidden;
        display: none;
    }}

    [data-testid="stSidebar"] {{
        background-color: {t["bg"]};
        border-right: 1px solid {t["border"]};
    }}

    h1, h2, h3, h4 {{
        font-family: 'Inter Tight', sans-serif;
        font-weight: 300;
        letter-spacing: -0.02em;
        color: {t["text"]};
    }}

    [data-testid="stVerticalBlockBorderWrapper"] {{
        border: 1px solid {t["border"]} !important;
        border-radius: 14px !important;
        background-color: {t["surface"]};
    }}

    [data-testid="stMetric"] {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]};
        border-radius: 14px;
        padding: 0.9rem 1.1rem;
    }}

    [data-testid="stMetricLabel"] {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: {t["muted"]};
    }}

    [data-testid="stMetricValue"] {{
        font-family: 'Inter Tight', sans-serif;
        font-weight: 300;
        color: {t["text"]};
    }}

    .stButton > button,
    [data-testid="stFormSubmitButton"] > button {{
        border-radius: 9999px !important;
        font-weight: 500;
        padding: 0.45rem 1.25rem;
        box-shadow: none !important;
        transition: background-color 150ms ease, border-color 150ms ease;
    }}

    .stButton > button[kind="primary"],
    [data-testid="stBaseButton-primary"] {{
        background-color: {t["accent"]} !important;
        color: {t["bg"]} !important;
        border: 1px solid {t["accent"]} !important;
    }}

    .stButton > button[kind="primary"]:hover,
    [data-testid="stBaseButton-primary"]:hover {{
        background-color: {t["text"]} !important;
        border-color: {t["text"]} !important;
    }}

    .stButton > button[kind="secondary"],
    [data-testid="stBaseButton-secondary"] {{
        background-color: transparent !important;
        color: {t["text"]} !important;
        border: 1px solid {t["border"]} !important;
    }}

    .stButton > button[kind="secondary"]:hover,
    [data-testid="stBaseButton-secondary"]:hover {{
        background-color: {t["raised"]} !important;
    }}

    .stButton > button[kind="tertiary"],
    [data-testid="stBaseButton-tertiary"] {{
        background-color: transparent !important;
        color: {t["muted"]} !important;
        border: none !important;
        padding: 0.2rem 0 !important;
    }}

    .stButton > button[kind="tertiary"]:hover,
    [data-testid="stBaseButton-tertiary"]:hover {{
        color: {t["text"]} !important;
        background-color: transparent !important;
    }}

    input, textarea, [data-baseweb="input"] > div, [data-baseweb="select"] > div {{
        background-color: {t["surface"]} !important;
        border-color: {t["border"]} !important;
        color: {t["text"]} !important;
        border-radius: 10px !important;
    }}

    hr {{
        border: none;
        border-top: 1px solid {t["border"]};
        margin: 1.25rem 0;
    }}

    .presently-eyebrow {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.72rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.14em;
        color: {t["muted"]};
        margin-bottom: 0.35rem;
    }}

    .presently-title {{
        font-family: 'Inter Tight', sans-serif;
        font-weight: 300;
        font-size: 2.2rem;
        line-height: 1.1;
        letter-spacing: -0.02em;
        color: {t["text"]};
        margin: 0 0 0.4rem 0;
    }}

    .presently-subtitle {{
        font-size: 0.95rem;
        color: {t["muted"]};
        margin: 0 0 1rem 0;
    }}

    .presently-info {{
        background-color: {t["info"]};
        border: 1px solid {t["border"]};
        border-radius: 9999px;
        padding: 0.35rem 0.9rem;
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.75rem;
        color: {t["text"]};
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def hide_sidebar() -> None:
    """Hide the sidebar and center logged-out content in a narrow column."""
    st.markdown(
        """
        <style>
        [data-testid="stSidebar"],
        [data-testid="collapsedControl"] {
            display: none !important;
        }
        .block-container {
            max-width: 520px;
            padding-top: 4.5rem;
            padding-bottom: 3rem;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def eyebrow(text: str) -> None:
    """Render a small uppercase monospace section eyebrow."""
    safe = html.escape(text)
    st.markdown(f'<div class="presently-eyebrow">{safe}</div>', unsafe_allow_html=True)


def page_header(eyebrow_text: str, title: str, subtitle: str | None = None) -> None:
    """Render an eyebrow, light-weight heading, and optional muted subtitle."""
    eyebrow(eyebrow_text)
    safe_title = html.escape(title)
    st.markdown(f'<h1 class="presently-title">{safe_title}</h1>', unsafe_allow_html=True)
    if subtitle:
        safe_sub = html.escape(subtitle)
        st.markdown(f'<p class="presently-subtitle">{safe_sub}</p>', unsafe_allow_html=True)


def sidebar_shell(logout_key: str) -> bool:
    """Render the Presently sidebar wordmark and logout button; return True on logout."""
    with st.sidebar:
        st.markdown(
            f"""
            <div style="
                font-family: 'Inter Tight', sans-serif;
                font-weight: 300;
                font-size: 1.5rem;
                letter-spacing: -0.02em;
                color: {TOKENS["text"]};
                margin-bottom: 1.5rem;
            ">Presently <span style="font-size: 0.75rem; color: {TOKENS["muted"]};
                vertical-align: super;">(c)</span></div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()
        return st.button("Log out", use_container_width=True, key=logout_key)
