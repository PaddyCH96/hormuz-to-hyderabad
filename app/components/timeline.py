import streamlit as st

from app.models import TimelineEvent


def render_timeline(events: list[TimelineEvent]):
    if not events:
        st.info("No timeline events available.")
        return

    for event in events:
        icon_map = {
            "geopolitical": "🌍",
            "oil": "🛢️",
            "currency": "💱",
            "fii": "🏦",
        }
        icon = icon_map.get(event.event_type, "📌")

        with st.container():
            cols = st.columns([1, 5])
            with cols[0]:
                st.markdown(f"**{event.date.strftime('%b %d')}**")
            with cols[1]:
                st.markdown(f"{icon} **{event.title}**  ")
                st.caption(event.description)
