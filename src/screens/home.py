import streamlit as st

from src.utils.session import login
from src.utils.styles import TOKENS, eyebrow, hide_sidebar


def home_screen() -> None:
    """Render the logged-out landing view with role selection."""
    hide_sidebar()

    eyebrow("CLASSROOM ATTENDANCE")
    st.markdown(
        f"""
        <h1 style="
            font-family: 'Inter Tight', sans-serif;
            font-weight: 300;
            font-size: 3.25rem;
            line-height: 1.05;
            letter-spacing: -0.03em;
            color: {TOKENS["text"]};
            margin: 0.25rem 0 0.6rem 0;
        ">Presently</h1>
        <p style="
            color: {TOKENS["muted"]};
            font-size: 1rem;
            margin: 0 0 1.75rem 0;
        ">Fast classroom attendance without paper roll call or proxy sign-ins.</p>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    choice = st.segmented_control(
        "Continue as",
        options=["Teacher", "Student"],
        default="Teacher",
        key="home_role_select",
    )

    st.write("")
    if st.button(
        "Continue",
        type="primary",
        use_container_width=True,
        disabled=choice is None,
        key="home_continue_btn",
    ):
        login(choice.lower())
        st.rerun()
