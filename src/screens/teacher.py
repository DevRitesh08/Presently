import streamlit as st

from src.services.auth_service import login_teacher, register_teacher
from src.services.errors import ServiceError
from src.utils.session import login, logout
from src.utils.styles import hide_sidebar, page_header, sidebar_shell


def _render_auth() -> None:
    hide_sidebar()
    if "teacher_auth_mode" not in st.session_state:
        st.session_state["teacher_auth_mode"] = "login"

    if st.button("← Back to home", type="tertiary", key="teacher_back_home_btn"):
        logout()
        st.rerun()

    is_login = st.session_state["teacher_auth_mode"] == "login"
    if is_login:
        page_header("TEACHER LOGIN", "Sign in", "Use your username and password.")
        with st.form("teacher_login_form"):
            username = st.text_input("Username", placeholder="prof_rao")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if submitted:
            try:
                user = login_teacher(username, password)
                login("teacher", user)
                st.toast("Signed in")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

        if st.button("New teacher? Create an account", type="tertiary", key="teacher_to_register"):
            st.session_state["teacher_auth_mode"] = "register"
            st.rerun()
    else:
        page_header("CREATE ACCOUNT", "Teacher registration", "Set up your faculty account.")
        with st.form("teacher_register_form"):
            username = st.text_input("Username", placeholder="prof_rao")
            name = st.text_input("Full name", placeholder="Dr. Asha Rao")
            password = st.text_input("Password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button(
                "Create account", type="primary", use_container_width=True
            )
        if submitted:
            try:
                user = register_teacher(username, name, password, confirm)
                login("teacher", user)
                st.toast("Account created")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

        if st.button("Already registered? Sign in", type="tertiary", key="teacher_to_login"):
            st.session_state["teacher_auth_mode"] = "login"
            st.rerun()


def teacher_screen() -> None:
    """Render teacher auth when logged out, or the teacher workspace when signed in."""
    user = st.session_state.get("user")
    if not user:
        _render_auth()
        return

    if sidebar_shell("teacher_logout_btn"):
        logout()
        st.rerun()
    page_header(
        "01 / SUBJECTS",
        f"Welcome, {user['name']}",
        "Subject management and attendance logs are coming next.",
    )
    st.caption("Dashboard coming soon.")
