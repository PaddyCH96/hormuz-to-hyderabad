#!/usr/bin/env python3
"""
Hormuz to Hyderabad — Streamlit Dashboard
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import streamlit as st

from app.pages import (
    render_crisis_overview,
    render_india_macro,
    render_oil_price_shock,
    render_scenario_simulator,
    render_sector_heatmap,
)

PAGE_MAP = {
    "Crisis Overview": render_crisis_overview,
    "Oil Price Shock": render_oil_price_shock,
    "India Macro Scorecard": render_india_macro,
    "Sector Heatmap": render_sector_heatmap,
    "30-Day Scenario Model": render_scenario_simulator,
}


def main():
    st.sidebar.title("Hormuz → Hyderabad")
    page = st.sidebar.radio(
        "Page",
        options=[
            "Crisis Overview",
            "Oil Price Shock",
            "India Macro Scorecard",
            "Sector Heatmap",
            "30-Day Scenario Model",
            "Ask the Analyst",
        ],
    )

    render_fn = PAGE_MAP.get(page)
    if render_fn:
        render_fn()
    else:
        st.info(f"The **{page}** page is not implemented yet.")


if __name__ == "__main__":
    main()
