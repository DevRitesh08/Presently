import streamlit as st

_SESSION_DEFAULTS = {
    "role": None,
    "user": None,
    "pending_join_code": None,
    "pending_checkin": None,
    "theme": "dark",
}


def init_session() -> None:
    """Ensure required Presently session keys exist with safe defaults."""
    for key, default in _SESSION_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = default


def get_theme() -> str:
    """Return the active UI theme ('dark' or 'light')."""
    val = st.session_state.get("theme", "dark")
    return "light" if val == "light" else "dark"


def toggle_theme() -> None:
    """Flip between 'dark' and 'light' UI themes in session state."""
    st.session_state["theme"] = "light" if get_theme() == "dark" else "dark"


def login(role: str, user: dict | None = None) -> None:
    """Store the active role and optional user dict in session state."""
    st.session_state["role"] = role
    st.session_state["user"] = user


def logout() -> None:
    """Clear the active role, user, and navigation state from session state."""
    st.session_state["role"] = None
    st.session_state["user"] = None
    for key in (
        "teacher_auth_mode",
        "student_auth_mode",
        "teacher_page",
        "student_page",
        "confirm_leave_subject_id",
        "enroll_vecs",
        "enroll_thumbs",
        "enroll_cam_step",
        "reenroll_mode",
        "attn_run",
        "attn_input_step",
        "checkin_state",
        "checkin_step",
        "checkin_result",
        "eval_result",
    ):
        st.session_state.pop(key, None)
