import streamlit as st

from src.screens.home import home_screen
from src.screens.student import student_screen
from src.screens.teacher import teacher_screen
from src.utils.session import init_session
from src.utils.styles import apply_theme


def _handle_deep_links() -> None:
    join_code = st.query_params.get("join-code")
    if join_code:
        st.session_state["pending_join_code"] = str(join_code).strip().upper()
        del st.query_params["join-code"]
        if st.session_state["role"] != "student":
            st.session_state["role"] = "student"
            st.rerun()

    checkin = st.query_params.get("checkin")
    if checkin:
        st.session_state["pending_checkin"] = str(checkin).strip()
        del st.query_params["checkin"]
        if st.session_state["role"] != "student":
            st.session_state["role"] = "student"
            st.rerun()


def main() -> None:
    """Configure the page, apply the theme, and route by active role."""
    st.set_page_config(
        page_title="Presently",
        page_icon="◐",
        layout="centered",
        initial_sidebar_state="auto",
    )

    apply_theme()
    init_session()
    _handle_deep_links()

    match st.session_state["role"]:
        case "teacher":
            teacher_screen()
        case "student":
            student_screen()
        case _:
            home_screen()


if __name__ == "__main__":
    main()
