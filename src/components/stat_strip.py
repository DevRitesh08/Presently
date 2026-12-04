import streamlit as st


def stat_strip(items: list[tuple[str, str | int]]) -> None:
    """Render a horizontal strip of bordered metric tiles."""
    if not items:
        return
    cols = st.columns(len(items))
    for col, (label, value) in zip(cols, items):
        with col:
            st.metric(label=label, value=value)
