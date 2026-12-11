import io

import segno
import streamlit as st

from src.utils import config


@st.dialog("Share class link", width="medium")
def share_subject_dialog(subject_name: str, join_code: str) -> None:
    """Display the join URL, join code, and QR code for a subject."""
    join_url = f"{config.APP_DOMAIN}/?join-code={join_code}"
    qr = segno.make(join_url)
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=8, border=2)

    st.markdown(f"**{subject_name}**")
    st.caption("Share this link or QR code with students so they can join directly.")
    st.code(join_url, language="text", wrap_lines=True)

    col1, col2 = st.columns([1.4, 1], vertical_alignment="center", gap="medium")
    with col1:
        st.caption("Join code")
        st.code(join_code, language="text")
    with col2:
        st.image(buf.getvalue(), caption="Scan to join", width=200)
