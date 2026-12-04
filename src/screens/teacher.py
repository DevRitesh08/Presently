import streamlit as st

from src.utils.session import logout
from src.utils.styles import page_header, sidebar_shell


def teacher_screen() -> None:
    """Render the placeholder teacher dashboard."""
    if sidebar_shell("teacher_logout_btn"):
        logout()
        st.rerun()
    page_header("01 / SUBJECTS", "Teacher workspace", "Subject setup and attendance logs are coming soon.")
    st.caption("Coming soon.")
