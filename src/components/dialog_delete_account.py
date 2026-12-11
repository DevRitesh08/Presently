import streamlit as st

from src.services.errors import ServiceError
from src.services.privacy_service import delete_account
from src.utils.session import logout


@st.dialog("Delete my account", width="medium")
def delete_account_dialog(student_id: int) -> None:
    """Confirm password before permanently deleting a student account."""
    st.write(
        "This permanently deletes your account, enrollments, face template, and attendance logs. "
        "This action cannot be undone."
    )
    with st.form("delete_account_form"):
        password = st.text_input("Enter your password to confirm", type="password")
        submitted = st.form_submit_button(
            "Delete account permanently", type="primary", use_container_width=True
        )

    if submitted:
        try:
            delete_account(student_id, password)
            logout()
            st.toast("Your account has been deleted")
            st.rerun()
        except ServiceError as exc:
            st.error(str(exc))
