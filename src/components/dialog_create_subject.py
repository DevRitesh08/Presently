import streamlit as st

from src.services.errors import ServiceError
from src.services.subject_service import create_subject


@st.dialog("New subject", width="medium")
def create_subject_dialog(teacher_id: int) -> None:
    """Create a subject with an auto-generated join code."""
    with st.form("create_subject_form"):
        subject_code = st.text_input("Subject code", placeholder="CS101")
        name = st.text_input("Subject name", placeholder="Introduction to Computer Science")
        submitted = st.form_submit_button(
            "Create subject", type="primary", use_container_width=True
        )

    if submitted:
        try:
            subj = create_subject(teacher_id, subject_code, name)
            st.toast(f"Created {subj['name']} ({subj['join_code']})")
            st.rerun()
        except ServiceError as exc:
            st.error(str(exc))
