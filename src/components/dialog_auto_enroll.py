import streamlit as st

from src.services.errors import ServiceError
from src.services.subject_service import join_by_code, preview_join_code


def _clear_pending_join() -> None:
    st.session_state["pending_join_code"] = None
    st.query_params.pop("join-code", None)


@st.dialog("Join class", width="medium")
def auto_enroll_dialog(student_id: int, join_code: str) -> None:
    """Confirm enrollment when arriving from a ?join-code= link."""
    try:
        subj = preview_join_code(join_code)
    except ServiceError as exc:
        st.error(str(exc))
        if st.button("Close", use_container_width=True, key="auto_enroll_close_btn"):
            _clear_pending_join()
            st.rerun()
        return

    st.write(f"Join {subj['name']} ({subj['subject_code']})?")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("No thanks", use_container_width=True, key="auto_enroll_no_btn"):
            _clear_pending_join()
            st.rerun()
    with col2:
        if st.button(
            "Yes, join", type="primary", use_container_width=True, key="auto_enroll_yes_btn"
        ):
            try:
                join_by_code(student_id, join_code)
                st.toast(f"Joined {subj['name']}")
            except ServiceError as exc:
                st.toast(str(exc))
            _clear_pending_join()
            st.rerun()
