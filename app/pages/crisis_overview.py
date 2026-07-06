import streamlit as st

from app.components import render_insight_cards, render_risk_gauge, render_timeline
from app.services.analytics_service import AnalyticsService
from utils.logging import setup_logger

logger = setup_logger("page.crisis_overview")


def render_crisis_overview():
    st.header("Crisis Overview")

    svc = AnalyticsService()
    assessment = svc.get_crisis_assessment()

    if assessment.snapshot_date is None:
        st.error("No data available. Run the data collection script first.")
        return

    st.subheader("Executive Summary")
    st.markdown(assessment.executive_summary)
    st.divider()

    st.subheader("Current Situation")
    cols = st.columns(4)
    _render_situation_card(cols[0], "Brent Crude",
        f"${assessment.oil_shock_pct:.2f}/bbl" if assessment.oil_shock_pct is not None else "N/A", "🛢️")
    _render_situation_card(cols[1], "USD/INR", _inr_value(), "💱")
    _render_situation_card(cols[2], "CPI",
        f"{assessment.cpi_latest:.1f}" if assessment.cpi_latest is not None else "N/A", "📊")
    _render_situation_card(cols[3], "FII Flow",
        f"₹{assessment.fii_latest:.0f}Cr" if assessment.fii_latest is not None else "N/A", "🏦")

    _render_data_freshness(assessment.data_freshness)
    st.divider()

    st.subheader("Key Indicators")
    kcols = st.columns(5)
    stale_count = sum(1 for f in assessment.data_freshness if f.is_stale)
    total_fresh = len(assessment.data_freshness)
    confidence = "Low" if stale_count > total_fresh / 2 else "Medium" if stale_count > 0 else "High"

    _render_kpi(kcols[0], "Oil Shock %",
        f"{assessment.oil_shock_pct:+.1f}%" if assessment.oil_shock_pct is not None else "N/A")
    _render_kpi(kcols[1], "INR Change %",
        f"{assessment.inr_change_pct:+.1f}%" if assessment.inr_change_pct is not None else "N/A")
    _render_kpi(kcols[2], "Inflation Trend", assessment.inflation_direction)
    _render_kpi(kcols[3], "Market Risk", assessment.risk.level.value)
    _render_kpi(kcols[4], "Data Confidence", confidence)
    st.divider()

    st.subheader("Risk Assessment")
    risk_cols = st.columns([1, 2])
    with risk_cols[0]:
        render_risk_gauge(assessment.risk)
    with risk_cols[1]:
        if assessment.insights:
            render_insight_cards(assessment.insights)
    st.divider()

    st.subheader("Event Timeline")
    render_timeline(assessment.timeline)


def _render_situation_card(col, label, value, icon):
    with col:
        st.markdown(
            f"""
            <div style="
                padding: 1rem;
                border: 1px solid rgba(128,128,128,0.2);
                border-radius: 8px;
                text-align: center;
                background: rgba(128,128,128,0.03);
            ">
                <div style="font-size: 1.5rem;">{icon}</div>
                <div style="font-size: 0.8rem; color: #888; margin-top: 0.25rem;">{label}</div>
                <div style="font-size: 1.2rem; font-weight: bold; margin-top: 0.25rem;">{value}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_kpi(col, label, value):
    with col:
        st.markdown(
            f"""
            <div style="
                padding: 0.75rem;
                border: 1px solid rgba(128,128,128,0.15);
                border-radius: 6px;
                text-align: center;
            ">
                <div style="font-size: 0.7rem; color: #888; text-transform: uppercase;
                    letter-spacing: 0.05em;">{label}</div>
                <div style="font-size: 1rem; font-weight: bold; margin-top: 0.25rem;">{value}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def _render_data_freshness(freshness):
    with st.expander("Data Freshness", expanded=False):
        for f in freshness:
            icon = "🔴 Stale" if f.is_stale else "🟢 Current"
            detail = f"(last: {f.last_date.strftime('%Y-%m-%d') if f.last_date else 'N/A'})"
            if f.days_since_update is not None:
                detail += f" {f.days_since_update} days ago"
            st.markdown(f"- **{f.dataset}**: {icon} {detail}")


def _inr_value() -> str:
    from app.services.market_service import MarketService
    snap = MarketService().get_latest_snapshot()
    return f"₹{snap.usd_inr:.2f}" if snap.usd_inr is not None else "N/A"
