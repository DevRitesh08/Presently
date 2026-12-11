import streamlit as st

from src.services.consent_service import delete_face_data


def _clear_enroll_state() -> None:
    for key in ("enroll_vecs", "enroll_thumbs", "enroll_cam_step", "reenroll_mode"):
        st.session_state.pop(key, None)


@st.dialog("Delete face data", width="medium")
def delete_face_dialog(student_id: int) -> None:
    """Confirm removal of the student's stored face template and consent record."""
    st.write(
        "This deletes your saved face template and withdraws consent. "
        "Your past attendance records will remain."
    )
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Cancel", use_container_width=True, key="delete_face_cancel_btn"):
            st.rerun()
    with col2:
        if st.button(
            "Yes, delete",
            type="primary",
            use_container_width=True,
            key="delete_face_confirm_btn",
        ):
            delete_face_data(student_id)
            _clear_enroll_state()
            user = st.session_state.get("user")
            if isinstance(user, dict):
                user["consent_at"] = None
            st.toast("Face data deleted")
            st.rerun()
