import streamlit as st

from config.paths import BRENT_CHART
from utils.logging import setup_logger

logger = setup_logger("page.oil_price_shock")


def render_oil_price_shock():
    st.header("Oil Price Shock")
    st.markdown(
        "Interactive Brent crude chart (Jan 2024 → today). "
        "The red vertical line marks the **Feb 28 2026** war-start date."
    )
    if BRENT_CHART.is_file():
        html_chart = BRENT_CHART.read_text(encoding="utf-8")
        st.components.v1.html(html_chart, height=600, scrolling=True)
    else:
        st.warning("Chart not found — run the oil analysis script first.")
        logger.warning(f"Chart not found at {BRENT_CHART}")
