import streamlit as st

from src.services.auth_service import login_student, register_student
from src.services.errors import ServiceError
from src.utils.session import login, logout
from src.utils.styles import hide_sidebar, page_header, sidebar_shell


def _render_auth() -> None:
    hide_sidebar()
    if "student_auth_mode" not in st.session_state:
        st.session_state["student_auth_mode"] = "login"

    if st.button("← Back to home", type="tertiary", key="student_back_home_btn"):
        logout()
        st.rerun()

    pending_code = st.session_state.get("pending_join_code")
    if pending_code:
        st.info(f"Sign in or register to join class {pending_code}.")

    is_login = st.session_state["student_auth_mode"] == "login"
    if is_login:
        page_header("STUDENT LOGIN", "Sign in", "Use your roll number and password.")
        with st.form("student_login_form"):
            roll_no = st.text_input("Roll number", placeholder="CS2026-01")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign in", type="primary", use_container_width=True)
        if submitted:
            try:
                user = login_student(roll_no, password)
                login("student", user)
                st.toast("Signed in")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

        if st.button("New student? Create an account", type="tertiary", key="student_to_register"):
            st.session_state["student_auth_mode"] = "register"
            st.rerun()
    else:
        page_header("CREATE ACCOUNT", "Student registration", "Register with your roll number.")
        with st.form("student_register_form"):
            roll_no = st.text_input("Roll number", placeholder="CS2026-01")
            name = st.text_input("Full name", placeholder="Rohan Verma")
            password = st.text_input("Password", type="password")
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button(
                "Create account", type="primary", use_container_width=True
            )
        if submitted:
            try:
                user = register_student(roll_no, name, password, confirm)
                login("student", user)
                st.toast("Account created")
                st.rerun()
            except ServiceError as exc:
                st.error(str(exc))

        if st.button("Already registered? Sign in", type="tertiary", key="student_to_login"):
            st.session_state["student_auth_mode"] = "login"
            st.rerun()


def student_screen() -> None:
    """Render student auth when logged out, or the student workspace when signed in."""
    user = st.session_state.get("user")
    if not user:
        _render_auth()
        return

    if sidebar_shell("student_logout_btn"):
        logout()
        st.rerun()
    page_header(
        "01 / MY CLASSES",
        f"Welcome, {user['name']}",
        "Class enrollment and attendance history are coming next.",
    )
    pending_code = st.session_state.get("pending_join_code")
    if pending_code:
        st.info(f"You were invited to join: {pending_code}")
    st.caption("Dashboard coming soon.")
