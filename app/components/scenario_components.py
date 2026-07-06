import streamlit as st

from app.models.scenario import (
    ForecastPoint,
    Recommendation,
    ScenarioComparison,
    ScenarioResult,
)


def render_forecast_table(forecasts: list[ForecastPoint]):
    st.markdown("### Forecast Summary")
    cols = st.columns([1, 1, 1, 1])
    headers = ["Horizon", "Risk Score", "Stability", "High-Risk Sectors"]
    for i, h in enumerate(headers):
        cols[i].markdown(f"**{h}**")

    for fp in forecasts:
        marker = "🔵" if fp.is_observed else "🟡"
        cols = st.columns([1, 1, 1, 1])
        cols[0].markdown(f"{marker} {fp.horizon.value}")
        risk_color = _risk_color(fp.macro_risk_score)
        cols[1].markdown(
            f'<span style="color:{risk_color};font-weight:bold;">{fp.macro_risk_score}/100</span>',
            unsafe_allow_html=True,
        )
        cols[2].markdown(f"{_stability_label(fp.economic_stability_score)} ({fp.economic_stability_score})")
        cols[3].markdown(f"{fp.high_risk_sector_count} sectors")

    st.caption("🔵 Observed data  |  🟡 Projected (simulated)")


def render_forecast_detail(forecasts: list[ForecastPoint]):
    st.markdown("#### Component Breakdown")
    for fp in forecasts:
        with st.expander(f"{fp.horizon.value} — Risk: {fp.macro_risk_score}/100", expanded=False):
            c = st.columns(5)
            c[0].metric("Oil Risk", f"{fp.oil_risk}/100")
            c[1].metric("Currency Risk", f"{fp.currency_risk}/100")
            c[2].metric("Inflation Risk", f"{fp.inflation_risk}/100")
            c[3].metric("FII Risk", f"{fp.fii_risk}/100")
            c[4].metric("Sector Avg", f"{fp.avg_sector_exposure}")


def render_sector_comparison(result: ScenarioResult):
    worsening = [s for s in result.sector_forecasts if s.delta > 5]
    improving = [s for s in result.sector_forecasts if s.delta < -5]
    stable = [s for s in result.sector_forecasts if -5 <= s.delta <= 5]

    st.markdown("### Sector Impact Comparison")
    c1, c2, c3 = st.columns(3)
    c1.markdown(f"**Worsening** ({len(worsening)})")
    if worsening:
        for s in sorted(worsening, key=lambda x: x.delta, reverse=True)[:5]:
            delta_str = f"+{s.delta}" if s.delta > 0 else str(s.delta)
            change = " 🔄" if s.direction_change else ""
            c1.markdown(f"- {s.sector_name}: **{s.baseline_score}→{s.simulated_score}** ({delta_str}){change}")
    else:
        c1.caption("No sectors worsen significantly")

    c2.markdown(f"**Improving** ({len(improving)})")
    if improving:
        for s in sorted(improving, key=lambda x: x.delta)[:5]:
            change = " 🔄" if s.direction_change else ""
            c2.markdown(f"- {s.sector_name}: **{s.baseline_score}→{s.simulated_score}** ({s.delta}){change}")
    else:
        c2.caption("No sectors improve significantly")

    c3.markdown(f"**Stable** ({len(stable)})")
    c3.caption(f"{len(stable)} sectors show minimal change ({' / '.join(s.sector_name for s in stable[:5])}{'...' if len(stable) > 5 else ''})")


def render_recommendation_cards(recommendations: list[Recommendation]):
    st.markdown("### Recommendations")
    if not recommendations:
        st.info("No specific recommendations generated for this scenario.")
        return

    priority_order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
    sorted_recs = sorted(recommendations, key=lambda r: priority_order.get(r.priority, 99))

    for rec in sorted_recs:
        with st.container():
            border_color = _priority_color(rec.priority)
            sector_tag = f" | Focus: {rec.sector_focus}" if rec.sector_focus else ""
            st.markdown(
                f"""
                <div style="
                    border-left: 4px solid {border_color};
                    padding: 0.75rem 1rem;
                    margin: 0.5rem 0;
                    background: rgba(128,128,128,0.03);
                    border-radius: 4px;
                ">
                    <div style="display:flex;justify-content:space-between;">
                        <strong>[{rec.audience.value}] {rec.title}</strong>
                        <span style="color:{border_color};font-weight:bold;">{rec.priority}</span>
                    </div>
                    <div style="margin-top:0.3rem;">{rec.message}</div>
                    <div style="margin-top:0.2rem;font-size:0.75rem;color:#888;">{rec.rationale}{sector_tag}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_comparison_view(comparison: ScenarioComparison):
    st.markdown("### Scenario Comparison")

    cols = st.columns(3)
    cols[0].metric("Baseline Risk", f"{comparison.baseline.forecasts[0].macro_risk_score}/100")
    cols[1].metric("Alternative Risk", f"{comparison.alternative.forecasts[0].macro_risk_score}/100")
    delta_str = f"+{comparison.macro_score_delta}" if comparison.macro_score_delta > 0 else str(comparison.macro_score_delta)
    cols[2].metric("Delta", delta_str, delta=comparison.macro_score_delta)

    st.markdown(f"**Stability Change:** {comparison.stability_change}")
    st.markdown(f"**Confidence Delta:** {comparison.confidence_delta:+d}")

    if comparison.sector_winners or comparison.sector_losers:
        wc, lc = st.columns(2)
        if comparison.sector_winners:
            wc.markdown(f"**Sector Winners:** {', '.join(comparison.sector_winners[:8])}")
        if comparison.sector_losers:
            lc.markdown(f"**Sector Losers:** {', '.join(comparison.sector_losers[:8])}")

    if comparison.key_differences:
        st.markdown("**Key Differences:**")
        for diff in comparison.key_differences:
            st.markdown(f"- {diff}")


def render_propagation_view(result: ScenarioResult):
    st.markdown("### Impact Propagation Chains")
    st.caption("Cascading effects through the economic dependency graph")

    chains = result.propagation.chains
    if not chains:
        st.info("No propagation chains generated for this scenario.")
        return

    st.metric("Total Propagations", result.propagation.total_propagations)
    st.metric("Max Propagation Depth", result.propagation.max_depth_reached)

    for chain in chains[:10]:
        path_str = " → ".join(chain.path)
        severity_color = _risk_color(int(chain.propagated_score))
        st.markdown(
            f'<span style="color:{severity_color};">■</span> '
            f'<strong>{chain.source} → {chain.target}</strong>: '
            f'Score {chain.propagated_score:.0f}/100 (strength: {chain.strength})',
            unsafe_allow_html=True,
        )
        st.caption(f"  Path: {path_str}")
        st.caption(f"  {chain.description}")

    if len(chains) > 10:
        st.caption(f"... and {len(chains) - 10} more propagation chains")


def render_scenario_definition_card(scenario_def):
    st.markdown(f"### {scenario_def.name}")
    st.markdown(scenario_def.description)
    st.markdown(f"**Confidence:** {scenario_def.confidence}%")
    st.markdown(f"**Rationale:** {scenario_def.rationale}")
    st.markdown("**Assumptions:**")
    for a in scenario_def.assumptions:
        st.markdown(f"- {a}")


def _risk_color(score: int) -> str:
    if score >= 70:
        return "#ff1744"
    if score >= 50:
        return "#ff9100"
    if score >= 30:
        return "#ffa726"
    return "#66bb6a"


def _priority_color(priority: str) -> str:
    return {"Critical": "#d32f2f", "High": "#ff9100", "Medium": "#ffa726", "Low": "#66bb6a"}.get(priority, "#888")


def _stability_label(score: int) -> str:
    if score >= 75:
        return "Critical"
    if score >= 55:
        return "Unstable"
    if score >= 35:
        return "Strained"
    return "Stable"
