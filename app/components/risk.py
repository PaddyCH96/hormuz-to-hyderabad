import streamlit as st

from app.models import RiskAssessment


def render_risk_gauge(risk: RiskAssessment):
    score = risk.overall_score
    level = risk.level.value

    color = "#66bb6a"
    if score >= 80:
        color = "#ff1744"
    elif score >= 60:
        color = "#ff9100"
    elif score >= 40:
        color = "#ffa726"
    elif score >= 20:
        color = "#ffee58"

    st.markdown(
        f"""
        <div style="text-align:center; padding:1rem;">
            <div style="
                width:120px; height:120px;
                border-radius:50%;
                border: 8px solid {color};
                display:flex; flex-direction:column;
                align-items:center; justify-content:center;
                margin:0 auto;
            ">
                <span style="font-size:2rem; font-weight:bold; color:{color};">{score}</span>
                <span style="font-size:0.7rem; color:#888;">/ 100</span>
            </div>
            <p style="margin-top:0.5rem; font-weight:bold; color:{color};">{level}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("**Risk Breakdown**")
    risks = [
        ("Oil Price Volatility", risk.oil_risk, "30%"),
        ("Currency Pressure", risk.currency_risk, "25%"),
        ("Inflation Risk", risk.inflation_risk, "20%"),
        ("Capital Flow Risk", risk.fii_risk, "15%"),
        ("Data Quality", risk.data_quality_risk, "10%"),
    ]
    for label, value, weight in risks:
        bar_color = "#ff1744" if value >= 60 else "#ffa726" if value >= 30 else "#66bb6a"
        st.markdown(
            f"""
            <div style="margin:0.25rem 0;">
                <div style="display:flex; justify-content:space-between; font-size:0.8rem;">
                    <span>{label}</span>
                    <span>{value}/100 <span style="color:#888;">({weight})</span></span>
                </div>
                <div style="
                    width:100%; height:6px;
                    background:#eee; border-radius:3px;
                ">
                    <div style="
                        width:{value}%; height:6px;
                        background:{bar_color}; border-radius:3px;
                    "></div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("**Score Calculation**")
    st.caption(
        "Weighted composite: Oil (30%) + Currency (25%) + Inflation (20%) + "
        "FII (15%) + Data Quality (10%). Higher scores indicate greater risk."
    )
