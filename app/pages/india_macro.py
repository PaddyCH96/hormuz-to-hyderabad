import streamlit as st

from app.components import render_line_chart, render_metric_row
from app.services import MarketService
from utils.logging import setup_logger

logger = setup_logger("page.india_macro")


def render_india_macro():
    st.header("India Macro Scorecard")

    service = MarketService()
    data = service.load_macro_data()

    for w in data["warnings"]:
        logger.warning(w)

    if data["usd_inr"].empty and data["cpi"].empty and data["fii"].empty:
        st.error("No macro data available. Run the data collection script first.")
        return

    snapshot = service.get_latest_snapshot()
    col1, col2, col3 = st.columns(3)
    render_metric_row(col1, col2, col3, snapshot)

    st.subheader("Recent trends")
    render_line_chart(data["usd_inr"], "date", "usd_inr", "USD/INR")
    render_line_chart(data["cpi"], "date", "cpi", "India CPI")
