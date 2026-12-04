import io

import segno
import streamlit as st

from src.utils import config


@st.dialog("Share class link")
def share_subject_dialog(subject_name: str, join_code: str) -> None:
    """Display the join URL, join code, and QR code for a subject."""
    join_url = f"{config.APP_DOMAIN}/?join-code={join_code}"
    qr = segno.make(join_url)
    buf = io.BytesIO()
    qr.save(buf, kind="png", scale=8, border=2)

    st.caption(subject_name)
    col1, col2 = st.columns([3, 2], vertical_alignment="center")
    with col1:
        st.caption("Join link")
        st.code(join_url, language="text")
        st.caption("Join code")
        st.code(join_code, language="text")
    with col2:
        st.image(buf.getvalue(), caption="Scan to join", use_container_width=True)
