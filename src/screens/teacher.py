import streamlit as st

from src.components.dialog_create_subject import create_subject_dialog
from src.components.dialog_share_subject import share_subject_dialog
from src.components.sidebar_nav import sidebar_nav
from src.components.stat_strip import stat_strip
from src.components.subject_row import subject_row
from src.services.auth_service import login_teacher, register_teacher
from src.services.enrollment_service import count_subject_faces
from src.services.errors import ServiceError
from src.services.subject_service import list_subject_records, list_teacher_subjects
from src.utils.session import login, logout
from src.utils.styles import hide_sidebar, page_header


def _render_auth() -> None:
    hide_sidebar()
    if "teacher_auth_mode" not in st.session_state:
        st.session_state["teacher_auth_mode"] = "login"

    if st.button("← Back to home", type="tertiary", key="teacher_back_home_btn"):
        logout()
        st.rerun()

    if st.session_state["teacher_auth_mode"] == "login":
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


def _subjects_page(teacher_id: int) -> None:
    page_header("01 / SUBJECTS", "Subjects", "Manage your classes and share join codes.")
    subjects = list_teacher_subjects(teacher_id)
    face_counts = {s["subject_id"]: count_subject_faces(s["subject_id"]) for s in subjects}
    total_students = sum(s["student_count"] for s in subjects)
    total_classes = sum(s["class_count"] for s in subjects)
    total_faces = sum(fc[0] for fc in face_counts.values())
    stat_strip(
        [
            ("Subjects", len(subjects)),
            ("Students", total_students),
            ("Faces enrolled", total_faces),
            ("Classes held", total_classes),
        ]
    )
    st.divider()

    if st.button("New subject", type="primary", key="new_subject_btn"):
        create_subject_dialog(teacher_id)

    if not subjects:
        st.caption("No subjects yet. Create one to get started.")
        return

    for subj in subjects:
        sid = subj["subject_id"]
        enrolled_faces, total_in_class = face_counts[sid]

        def _share_action(s=subj, subject_id=sid) -> None:
            if st.button("Share", key=f"share_subj_{subject_id}", use_container_width=True):
                share_subject_dialog(s["name"], s["join_code"])

        subject_row(
            name=subj["name"],
            code=subj["subject_code"],
            stats=[
                f"JOIN {subj['join_code']}",
                f"STUDENTS {subj['student_count']} · CLASSES {subj['class_count']}",
                f"FACES {enrolled_faces} / {total_in_class}",
            ],
            render_actions=_share_action,
            key=f"teacher_subj_row_{sid}",
        )


def _records_page(teacher_id: int) -> None:
    page_header("05 / RECORDS", "Records", "Attendance summary by date and subject.")
    st.divider()
    rows = list_subject_records(teacher_id)
    if not rows:
        st.caption("No attendance taken yet.")
        return
    table = [
        {
            "Date": row["attendance_date"],
            "Subject": row["subject_name"],
            "Present / Total": f"{row['present']} / {row['total']}",
        }
        for row in rows
    ]
    st.dataframe(table, use_container_width=True, hide_index=True)


def teacher_screen() -> None:
    """Render teacher auth when logged out, or the teacher dashboard when signed in."""
    user = st.session_state.get("user")
    if not user:
        _render_auth()
        return

    page = sidebar_nav(["Subjects", "Records"], "teacher_page", user["name"])
    if page == "Subjects":
        _subjects_page(user["teacher_id"])
    else:
        _records_page(user["teacher_id"])
