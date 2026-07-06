import streamlit as st

from app.models import Insight


def render_insight_cards(insights: list[Insight]):
    if not insights:
        st.info("No insights available.")
        return

    for insight in insights:
        severity_color = {
            "high": "#ff4b4b",
            "medium": "#ffa726",
            "low": "#66bb6a",
        }.get(insight.severity, "#888")

        with st.container():
            st.markdown(
                f"""
                <div style="
                    padding: 0.75rem 1rem;
                    margin-bottom: 0.5rem;
                    border-left: 4px solid {severity_color};
                    border-radius: 4px;
                    background: rgba(128,128,128,0.05);
                ">
                    <span style="font-size:1.1rem;">{insight.icon}</span>
                    <strong style="margin-left:0.3rem;">{insight.category}</strong>
                    <p style="margin:0.25rem 0 0 0; font-size:0.9rem;">{insight.message}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
