import streamlit as st

from src.components.chip import chip
from src.components.dialog_auto_enroll import auto_enroll_dialog
from src.components.dialog_enroll import enroll_dialog
from src.components.sidebar_nav import sidebar_nav
from src.components.stat_strip import stat_strip
from src.components.subject_row import subject_row
from src.services.auth_service import login_student, register_student
from src.services.errors import ServiceError
from src.services.subject_service import leave_subject, list_student_subjects
from src.utils.session import login, logout
from src.utils.styles import hide_sidebar, page_header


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

    if st.session_state["student_auth_mode"] == "login":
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


def _classes_page(student_id: int) -> None:
    page_header("01 / MY CLASSES", "My classes", "Your enrolled subjects and attendance.")
    subjects = list_student_subjects(student_id)
    total_classes = sum(s["total"] for s in subjects)
    total_attended = sum(s["attended"] for s in subjects)
    overall = round(100 * total_attended / total_classes) if total_classes > 0 else 0
    stat_strip([("Classes", len(subjects)), ("Overall attendance", f"{overall}%")])
    st.divider()

    if st.button("Join a class", type="primary", key="student_join_class_btn"):
        enroll_dialog(student_id)

    if not subjects:
        st.caption("You are not enrolled in any classes yet.")
        return

    confirm_id = st.session_state.get("confirm_leave_subject_id")
    for subj in subjects:
        sid = subj["subject_id"]
        badges = []
        if subj["total"] > 0 and subj["percent"] < 75:
            badges.append(chip("Low attendance", tone="danger"))

        def _actions(subject_id=sid, subject_name=subj["name"]) -> None:
            if confirm_id == subject_id:
                c1, c2 = st.columns(2)
                with c1:
                    if st.button("Confirm", key=f"leave_yes_{subject_id}", use_container_width=True):
                        leave_subject(student_id, subject_id)
                        st.session_state.pop("confirm_leave_subject_id", None)
                        st.toast(f"Left {subject_name}")
                        st.rerun()
                with c2:
                    if st.button("Cancel", key=f"leave_no_{subject_id}", use_container_width=True):
                        st.session_state.pop("confirm_leave_subject_id", None)
                        st.rerun()
            else:
                if st.button("Unenroll", key=f"leave_ask_{subject_id}", use_container_width=True):
                    st.session_state["confirm_leave_subject_id"] = subject_id
                    st.rerun()

        subject_row(
            name=subj["name"],
            code=subj["subject_code"],
            stats=[f"{subj['attended']} / {subj['total']} ({subj['percent']}%)"],
            progress=subj["percent"] / 100,
            badges_html=badges,
            render_actions=_actions,
            key=f"student_subj_row_{sid}",
        )


def student_screen() -> None:
    """Render student auth when logged out, or the student dashboard when signed in."""
    user = st.session_state.get("user")
    if not user:
        _render_auth()
        return

    sidebar_nav(["My classes"], "student_page", user["name"])

    pending_code = st.session_state.get("pending_join_code")
    if pending_code:
        auto_enroll_dialog(user["student_id"], pending_code)

    _classes_page(user["student_id"])
