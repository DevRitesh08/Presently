import streamlit as st

from src.components.visuals import render_visual
from src.utils.session import login
from src.utils.styles import eyebrow, get_tokens, hide_sidebar, theme_toggle_button


def home_screen() -> None:
    """Render the logged-out landing view with Teacher and Student portal cards."""
    hide_sidebar(max_width=760)
    t = get_tokens()

    top_left, top_right = st.columns([4, 1.3], vertical_alignment="center")
    with top_left:
        eyebrow("CLASSROOM ATTENDANCE")
    with top_right:
        theme_toggle_button(key="home_theme_btn", use_container_width=True)

    st.markdown(
        f"""
        <h1 style="
            font-family: 'Inter Tight', sans-serif;
            font-weight: 300;
            font-size: 3.1rem;
            line-height: 1.05;
            letter-spacing: -0.03em;
            color: {t["text"]};
            margin: 0.25rem 0 0.6rem 0;
        ">Presently</h1>
        <p style="
            color: {t["muted"]};
            font-size: 1.05rem;
            margin: 0 0 1.5rem 0;
        ">Fast classroom attendance without paper roll call or proxy sign-ins.</p>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    col_teacher, col_student = st.columns(2, gap="medium")

    with col_teacher:
        with st.container(border=True, key="home_teacher_card"):
            render_visual("teacher")
            eyebrow("FACULTY")
            st.markdown(
                '<h3 style="margin: 0 0 0.35rem 0; font-weight: 400;">Teacher portal</h3>',
                unsafe_allow_html=True,
            )
            st.caption("Create subjects, scan group photos, open QR sessions, and review logs.")
            st.button(
                "Continue as Teacher",
                type="primary",
                use_container_width=True,
                key="home_teacher_btn",
                on_click=login,
                args=("teacher",),
            )

    with col_student:
        with st.container(border=True, key="home_student_card"):
            render_visual("student")
            eyebrow("LEARNER")
            st.markdown(
                '<h3 style="margin: 0 0 0.35rem 0; font-weight: 400;">Student portal</h3>',
                unsafe_allow_html=True,
            )
            st.caption("Join classes by code, enroll your face profile, and check in live.")
            st.button(
                "Continue as Student",
                type="primary",
                use_container_width=True,
                key="home_student_btn",
                on_click=login,
                args=("student",),
            )
