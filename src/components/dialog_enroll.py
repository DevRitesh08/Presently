import streamlit as st

from src.services.errors import ServiceError
from src.services.subject_service import join_by_code


@st.dialog("Join a class", width="medium")
def enroll_dialog(student_id: int) -> None:
    """Prompt for a join code and enroll the student."""
    with st.form("enroll_code_form"):
        code = st.text_input("Join code", placeholder="ABC234")
        submitted = st.form_submit_button("Join class", type="primary", use_container_width=True)

    if submitted:
        try:
            subj = join_by_code(student_id, code)
            st.toast(f"Joined {subj['name']}")
            st.rerun()
        except ServiceError as exc:
            st.error(str(exc))
