#!/usr/bin/env python3
"""
Hormuz to Hyderabad — Streamlit Dashboard
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import streamlit as st

from app.components.analyst_panel import render_analyst_panel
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
        options=list(PAGE_MAP.keys()),
    )

    # Set page context for the Analyst panel
    st.session_state["current_page"] = page

    # Clear stale scenario context when leaving the Scenario Simulator
    if page != "30-Day Scenario Model":
        st.session_state.pop("scenario_name", None)

    # Render global analyst chat panel in sidebar
    render_analyst_panel()

    render_fn = PAGE_MAP.get(page)
    if render_fn:
        render_fn()
    else:
        st.info(f"The **{page}** page is not implemented yet.")


if __name__ == "__main__":
    main()
