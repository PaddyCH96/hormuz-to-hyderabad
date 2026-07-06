import streamlit as st

from app.components.scenario_components import (
    render_comparison_view,
    render_forecast_detail,
    render_forecast_table,
    render_propagation_view,
    render_recommendation_cards,
    render_scenario_definition_card,
    render_sector_comparison,
)
from app.models.scenario import BUILTIN_SCENARIOS, ScenarioInput
from app.services.analytics_service import AnalyticsService
from app.services.scenario_engine import ScenarioEngine

_engine = ScenarioEngine()


def render_scenario_simulator():
    st.title("Scenario Simulator")
    st.caption("Simulate geopolitical and macroeconomic scenarios and forecast their impact")

    _analytics = AnalyticsService()
    current_assessment = _analytics.get_crisis_assessment()

    risk = current_assessment.risk
    c = st.columns(4)
    c[0].metric("Current Macro Risk", f"{risk.overall_score}/100")
    c[1].metric("Oil Risk", f"{risk.oil_risk}/100")
    c[2].metric("Currency Risk", f"{risk.currency_risk}/100")
    c[3].metric("Inflation Risk", f"{risk.inflation_risk}/100")

    st.divider()

    scenario_tab, custom_tab, compare_tab = st.tabs(["Built-in Scenarios", "Custom Scenario", "Compare Scenarios"])

    with scenario_tab:
        _render_builtin_scenarios(current_assessment)

    with custom_tab:
        _render_custom_scenario(current_assessment)

    with compare_tab:
        _render_comparison_tab(current_assessment)


def _render_builtin_scenarios(current_assessment):
    st.subheader("Predefined Scenarios")
    st.caption("Select a predefined scenario to see its projected impact")

    cols = st.columns(3)
    scenario_names = list(BUILTIN_SCENARIOS.keys())
    for i, name in enumerate(scenario_names):
        with cols[i % 3]:
            sd = BUILTIN_SCENARIOS[name]
            with st.container():
                st.markdown(f"**{sd.name}**")
                st.caption(sd.description[:80] + "...")
                st.markdown(f"Confidence: {sd.confidence}%")
                if st.button(f"Run {sd.name}", key=f"builtin_{name}", use_container_width=True):
                    st.session_state["scenario_name"] = sd.name
                    st.session_state["scenario_inputs"] = sd.inputs
                    st.session_state["run_scenario"] = True

    if st.session_state.get("run_scenario") and st.session_state.get("scenario_name") in scenario_names:
        st.divider()
        name = st.session_state["scenario_name"]
        sd = BUILTIN_SCENARIOS[name]
        with st.expander(f"About {name}", expanded=False):
            render_scenario_definition_card(sd)
        result = _engine.run_scenario(sd.inputs, name=sd.name, description=sd.description, current_assessment=current_assessment)
        _display_scenario_results(result)


def _render_custom_scenario(current_assessment):
    st.subheader("Build Your Own Scenario")
    st.caption("Adjust parameters to create a custom scenario")

    with st.form("custom_scenario_form"):
        c1, c2 = st.columns(2)

        with c1:
            oil = st.slider("Brent Oil Price ($/bbl)", 50, 160, 85, help="Projected crude oil price")
            usd_inr = st.slider("USD/INR Rate", 75.0, 110.0, 85.5, 0.5, help="Projected exchange rate")
            inflation = st.slider("Inflation Rate (%)", 1.0, 15.0, 4.5, 0.5, help="Projected CPI inflation")
            fii = st.slider("FII Net Flow (₹Cr/day)", -6000, 2000, -500, 100, help="Projected daily FII flow")

        with c2:
            war_duration = st.slider("Expected War Duration (days)", 30, 720, 180, 30, help="Estimated remaining conflict duration")
            shipping = st.slider("Shipping Disruption", 0.0, 1.0, 0.3, 0.05, help="0 = Normal, 1 = Complete blockade")
            supply_chain = st.slider("Supply Chain Severity", 0.0, 1.0, 0.4, 0.05, help="0 = Normal, 1 = Complete breakdown")

        st.caption("Forecasts are based on deterministic heuristic models using the existing dependency graph and sector sensitivity profiles.")

        submitted = st.form_submit_button("Run Simulation", type="primary", use_container_width=True)

        if submitted:
            inputs = ScenarioInput(
                oil_price=oil,
                usd_inr=usd_inr,
                inflation=inflation,
                fii_flow=fii,
                war_duration_days=war_duration,
                shipping_disruption=shipping,
                supply_chain_severity=supply_chain,
            )
            result = _engine.run_scenario(inputs, name="Custom Scenario", description="User-configured scenario", current_assessment=current_assessment)
            _display_scenario_results(result)


def _render_comparison_tab(current_assessment):
    st.subheader("Compare Two Scenarios")
    st.caption("Select two built-in scenarios or compare a custom scenario against baseline")

    scenario_names = list(BUILTIN_SCENARIOS.keys())

    col_a, col_b = st.columns(2)
    with col_a:
        scenario_a_name = st.selectbox("Scenario A (Baseline)", scenario_names, index=0, key="compare_a")
    with col_b:
        scenario_b_name = st.selectbox("Scenario B (Alternative)", scenario_names, index=1, key="compare_b")

    if st.button("Compare", type="primary", use_container_width=True):
        sd_a = BUILTIN_SCENARIOS[scenario_a_name]
        sd_b = BUILTIN_SCENARIOS[scenario_b_name]
        result_a = _engine.run_scenario(sd_a.inputs, name=sd_a.name, description=sd_a.description, current_assessment=current_assessment)
        result_b = _engine.run_scenario(sd_b.inputs, name=sd_b.name, description=sd_b.description, current_assessment=current_assessment)
        comparison = _engine.compare_scenarios(result_a, result_b)
        render_comparison_view(comparison)

        st.divider()
        st.markdown("### Scenario A Details")
        _display_scenario_results(result_a)
        st.divider()
        st.markdown("### Scenario B Details")
        _display_scenario_results(result_b)


def _display_scenario_results(result):
    st.divider()

    confidence_color = "🟢" if result.overall_confidence >= 60 else "🟡" if result.overall_confidence >= 35 else "🔴"
    st.markdown(f"## {result.name}")
    st.caption(result.description)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Economic Stability", result.economic_stability)
    c2.metric("Risk Score", f"{result.forecasts[0].macro_risk_score}/100")
    c3.metric(f"Confidence {confidence_color}", f"{result.overall_confidence}%")
    c4.metric("Propagation Chains", result.propagation.total_propagations)

    render_forecast_table(result.forecasts)

    with st.expander("Detailed Forecast Breakdown", expanded=False):
        render_forecast_detail(result.forecasts)

    st.divider()
    render_sector_comparison(result)

    st.divider()
    render_propagation_view(result)

    st.divider()
    recommendations = _engine.generate_recommendations(result)
    render_recommendation_cards(recommendations)
