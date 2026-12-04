import streamlit as st

from src.utils.session import logout
from src.utils.styles import page_header, sidebar_shell


def student_screen() -> None:
    """Render the placeholder student dashboard."""
    if sidebar_shell("student_logout_btn"):
        logout()
        st.rerun()
    page_header(
        "01 / MY CLASSES",
        "Student workspace",
        "Class enrollment and attendance history are coming soon.",
    )
    pending_code = st.session_state.get("pending_join_code")
    if pending_code:
        st.info(f"You were invited to join: {pending_code}")
    st.caption("Coming soon.")
