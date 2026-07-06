import streamlit as st

from app.components.heatmap import (
    render_heatmap_grid,
    render_heatmap_legend,
    render_heatmap_table,
    render_sector_detail,
)
from app.models.sector import SectorHeatmap
from app.services.analytics_service import AnalyticsService
from app.services.economic_intelligence import EconomicIntelligenceService

_econ = EconomicIntelligenceService()


def render_sector_heatmap():
    st.title("Sector Heatmap")
    st.caption("Impact of the Hormuz Strait crisis on Indian economic sectors")

    analytics = AnalyticsService()
    assessment = analytics.get_crisis_assessment()
    heatmap: SectorHeatmap = _econ.get_sector_heatmap(assessment)

    st.metric("Macro Risk Score", f"{heatmap.macro_risk_score}/100")
    overview_cols = st.columns(4)
    overview_cols[0].metric("Total Sectors", heatmap.total_sectors)
    overview_cols[1].metric("High / Critical Risk", heatmap.high_risk_count)
    overview_cols[2].metric("Moderate Risk", heatmap.moderate_risk_count)
    overview_cols[3].metric("Low Risk", heatmap.low_risk_count)

    if heatmap.data_quality_warnings:
        stale = ', '.join(heatmap.data_quality_warnings)
        st.warning(f"Data quality warnings: {stale}. Sector confidence may be reduced.")

    st.divider()

    view_mode = st.radio("View", ["Grid", "Table"], horizontal=True, label_visibility="collapsed")
    if view_mode == "Grid":
        render_heatmap_grid(heatmap)
    else:
        render_heatmap_table(heatmap)

    render_heatmap_legend()

    st.divider()
    st.subheader("Drill Down — Select a Sector")

    sector_names = [s.sector_name for s in heatmap.sectors]
    selected = st.selectbox("Choose a sector to explore", sector_names, label_visibility="collapsed")

    for sector in heatmap.sectors:
        if sector.sector_name == selected:
            render_sector_detail(sector)
            break

    if heatmap.as_of_date:
        st.caption(f"Analysis as of {heatmap.as_of_date.strftime('%Y-%m-%d %H:%M')}")
