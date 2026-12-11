import html

import streamlit as st

from src.utils.session import get_theme, toggle_theme

DARK_TOKENS = {
    "bg": "#0B0B0D",
    "surface": "#131316",
    "raised": "#2B2A29",
    "border": "#26262B",
    "text": "#F2F0EC",
    "muted": "#8E8C88",
    "accent": "#E8E4DC",
    "on_accent": "#0B0B0D",
    "hover_accent": "#FFFFFF",
    "info": "#10131F",
    "success": "#5FB98A",
    "danger": "#D9604C",
    "success_bg": "rgba(95, 185, 138, 0.12)",
    "danger_bg": "rgba(217, 96, 76, 0.12)",
}

LIGHT_TOKENS = {
    "bg": "#F4F1EA",
    "surface": "#FFFFFF",
    "raised": "#EAE5DC",
    "border": "#DED8CE",
    "text": "#141416",
    "muted": "#5E5B56",
    "accent": "#141416",
    "on_accent": "#F4F1EA",
    "hover_accent": "#2B2A29",
    "info": "#EAE5DC",
    "success": "#1E7D52",
    "danger": "#B83B28",
    "success_bg": "rgba(30, 125, 82, 0.10)",
    "danger_bg": "rgba(184, 59, 40, 0.10)",
}

TOKENS = DARK_TOKENS


def get_tokens(theme: str | None = None) -> dict[str, str]:
    """Return the active theme color token mapping."""
    active = theme if theme in ("dark", "light") else get_theme()
    return LIGHT_TOKENS if active == "light" else DARK_TOKENS


def apply_theme(theme: str | None = None) -> None:
    """Inject Presently dark/light editorial fonts, tokens, and component overrides."""
    t = get_tokens(theme)
    css = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter+Tight:wght@300;400;500&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"], .stApp, [data-testid="stAppViewContainer"] {{
        background-color: {t["bg"]};
        color: {t["text"]};
        font-family: 'Inter Tight', -apple-system, BlinkMacSystemFont, sans-serif;
        font-weight: 400;
        font-size: 16px;
    }}

    .block-container {{
        max-width: 960px;
        padding-top: 2.5rem;
        padding-bottom: 3rem;
    }}

    .stMarkdown p, .stMarkdown li {{
        font-size: 1rem;
        line-height: 1.55;
        color: {t["text"]};
    }}

    [data-testid="stWidgetLabel"] p {{
        font-size: 0.96rem !important;
        color: {t["text"]} !important;
    }}

    [data-testid="stCaptionContainer"] p {{
        font-size: 0.92rem !important;
        line-height: 1.45;
        color: {t["muted"]} !important;
    }}

    [data-testid="stSidebar"] label p {{
        font-size: 1rem !important;
        color: {t["text"]} !important;
    }}

    [data-testid="stCode"] pre,
    [data-testid="stCode"] code {{
        white-space: pre-wrap !important;
        word-break: break-all !important;
        font-size: 0.92rem !important;
        background-color: {t["surface"]} !important;
        color: {t["text"]} !important;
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

    [data-testid="stDialog"] [role="dialog"] {{
        background-color: {t["surface"]} !important;
        color: {t["text"]} !important;
        border: 1px solid {t["border"]} !important;
    }}

    h1, h2, h3, h4 {{
        font-family: 'Inter Tight', sans-serif;
        font-weight: 300;
        letter-spacing: -0.02em;
        color: {t["text"]};
    }}

    [data-testid="stVerticalBlockBorderWrapper"],
    [class*="st-key-home_teacher_card"],
    [class*="st-key-home_student_card"],
    [class*="st-key-teacher_subj_row_"],
    [class*="st-key-student_subj_row_"],
    [class*="st-key-attn_row_"],
    [class*="st-key-live_ci_"],
    [class*="st-key-review_row_"],
    [class*="st-key-rec_row_"],
    [class*="st-key-short_row_"],
    [class*="st-key-ci_sess_row_"] {{
        border: 1px solid {t["border"]} !important;
        border-radius: 14px !important;
        background-color: {t["surface"]} !important;
        padding: 1.35rem 1.4rem !important;
    }}

    [data-testid="stMetric"] {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]};
        border-radius: 14px;
        padding: 0.9rem 1.1rem;
    }}

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] p {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.82rem !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: {t["muted"]} !important;
    }}

    [data-testid="stMetricValue"] {{
        font-family: 'Inter Tight', sans-serif;
        font-weight: 300;
        font-size: 1.9rem;
        color: {t["text"]} !important;
    }}

    [data-testid="stForm"] {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]} !important;
        border-radius: 14px !important;
        padding: 1.35rem !important;
    }}

    .stButton > button,
    [data-testid="stFormSubmitButton"] button,
    [data-testid="stDownloadButton"] button {{
        border-radius: 9999px !important;
        font-weight: 500 !important;
        font-size: 0.96rem !important;
        padding: 0.55rem 1.3rem !important;
        min-height: 2.65rem !important;
        box-shadow: none !important;
        transition: background-color 150ms ease, border-color 150ms ease, opacity 150ms ease;
    }}

    .stButton > button[kind="primary"],
    [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"],
    [data-testid="stBaseButton-primary"],
    [data-testid="stBaseButton-primaryFormSubmit"] {{
        background-color: {t["accent"]} !important;
        color: {t["on_accent"]} !important;
        border: 1px solid {t["accent"]} !important;
    }}

    .stButton > button[kind="primary"] *,
    [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"] *,
    [data-testid="stBaseButton-primary"] *,
    [data-testid="stBaseButton-primaryFormSubmit"] * {{
        color: {t["on_accent"]} !important;
    }}

    .stButton > button[kind="primary"]:hover,
    [data-testid="stFormSubmitButton"] button[kind="primaryFormSubmit"]:hover,
    [data-testid="stBaseButton-primary"]:hover,
    [data-testid="stBaseButton-primaryFormSubmit"]:hover {{
        background-color: {t["hover_accent"]} !important;
        border-color: {t["hover_accent"]} !important;
        color: {t["on_accent"]} !important;
    }}

    .stButton > button[kind="secondary"],
    [data-testid="stFormSubmitButton"] button[kind="secondaryFormSubmit"],
    [data-testid="stBaseButton-secondary"],
    [data-testid="stBaseButton-secondaryFormSubmit"],
    [data-testid="stDownloadButton"] button {{
        background-color: transparent !important;
        color: {t["text"]} !important;
        border: 1px solid {t["border"]} !important;
    }}

    .stButton > button[kind="secondary"] *,
    [data-testid="stFormSubmitButton"] button[kind="secondaryFormSubmit"] *,
    [data-testid="stBaseButton-secondary"] *,
    [data-testid="stBaseButton-secondaryFormSubmit"] *,
    [data-testid="stDownloadButton"] button * {{
        color: {t["text"]} !important;
    }}

    .stButton > button[kind="secondary"]:hover,
    [data-testid="stFormSubmitButton"] button[kind="secondaryFormSubmit"]:hover,
    [data-testid="stBaseButton-secondary"]:hover,
    [data-testid="stBaseButton-secondaryFormSubmit"]:hover,
    [data-testid="stDownloadButton"] button:hover {{
        background-color: {t["raised"]} !important;
        border-color: {t["muted"]} !important;
    }}

    .stButton > button:disabled,
    [data-testid="stFormSubmitButton"] button:disabled {{
        opacity: 0.42 !important;
        cursor: not-allowed !important;
    }}

    .stButton > button[kind="tertiary"],
    [data-testid="stBaseButton-tertiary"] {{
        background-color: transparent !important;
        color: {t["muted"]} !important;
        border: none !important;
        padding: 0.2rem 0 !important;
        min-height: auto !important;
    }}

    .stButton > button[kind="tertiary"] *,
    [data-testid="stBaseButton-tertiary"] * {{
        color: {t["muted"]} !important;
    }}

    .stButton > button[kind="tertiary"]:hover,
    .stButton > button[kind="tertiary"]:hover *,
    [data-testid="stBaseButton-tertiary"]:hover,
    [data-testid="stBaseButton-tertiary"]:hover * {{
        color: {t["text"]} !important;
        background-color: transparent !important;
    }}

    input, textarea, [data-baseweb="input"] > div, [data-baseweb="select"] > div {{
        background-color: {t["bg"]} !important;
        border-color: {t["border"]} !important;
        color: {t["text"]} !important;
        border-radius: 10px !important;
    }}

    [data-baseweb="popover"], ul[role="listbox"] {{
        background-color: {t["surface"]} !important;
        color: {t["text"]} !important;
        border-color: {t["border"]} !important;
    }}

    [data-baseweb="input"] > div:focus-within,
    [data-baseweb="select"] > div:focus-within {{
        border-color: {t["accent"]} !important;
    }}

    hr {{
        border: none;
        border-top: 1px solid {t["border"]};
        margin: 1.25rem 0;
    }}

    .presently-eyebrow {{
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.82rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.12em;
        color: {t["muted"]};
        margin-bottom: 0.4rem;
    }}

    .presently-title {{
        font-family: 'Inter Tight', sans-serif;
        font-weight: 300;
        font-size: 2.35rem;
        line-height: 1.1;
        letter-spacing: -0.02em;
        color: {t["text"]};
        margin: 0 0 0.45rem 0;
    }}

    .presently-subtitle {{
        font-size: 1.05rem;
        color: {t["muted"]};
        margin: 0 0 1rem 0;
    }}

    .presently-info {{
        background-color: {t["info"]};
        border: 1px solid {t["border"]};
        border-radius: 9999px;
        padding: 0.4rem 0.95rem;
        display: inline-block;
        font-family: 'JetBrains Mono', monospace;
        font-size: 0.85rem;
        color: {t["text"]};
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def theme_toggle_button(key: str, use_container_width: bool = False) -> None:
    """Render a pill toggle switching between dark and light editorial themes."""
    label = "Light theme" if get_theme() == "dark" else "Dark theme"
    st.button(
        label,
        key=key,
        on_click=toggle_theme,
        use_container_width=use_container_width,
    )


def hide_sidebar(max_width: int = 760) -> None:
    """Hide the sidebar and center logged-out content cleanly."""
    st.markdown(
        f"""
        <style>
        [data-testid="stSidebar"],
        [data-testid="collapsedControl"] {{
            display: none !important;
        }}
        .block-container {{
            max-width: {int(max_width)}px;
            padding-top: 3.5rem;
            padding-bottom: 3rem;
        }}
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
    t = get_tokens()
    with st.sidebar:
        st.markdown(
            f"""
            <div style="
                font-family: 'Inter Tight', sans-serif;
                font-weight: 300;
                font-size: 1.5rem;
                letter-spacing: -0.02em;
                color: {t["text"]};
                margin-bottom: 1.5rem;
            ">Presently <span style="font-size: 0.75rem; color: {t["muted"]};
                vertical-align: super;">(c)</span></div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()
        return st.button("Log out", use_container_width=True, key=logout_key)
