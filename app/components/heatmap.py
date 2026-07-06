import streamlit as st

from app.models.sector import SectorHeatmap


def render_heatmap_table(heatmap: SectorHeatmap):
    cols = st.columns([2, 1, 1, 1, 1])
    cols[0].markdown("**Sector**")
    cols[1].markdown("**Score**")
    cols[2].markdown("**Exposure**")
    cols[3].markdown("**Direction**")
    cols[4].markdown("**Confidence**")

    for sector in heatmap.sectors:
        score_color = _score_color(sector.overall_score)
        d = sector.direction.value
        direction_icon = "📈" if d == "Bullish" else "📉" if d == "Bearish" else "➡️"
        exposure_color = _exposure_color(sector.exposure.value)

        cols = st.columns([2, 1, 1, 1, 1])
        cols[0].markdown(f"**{sector.sector_name}**")
        cols[1].markdown(
            f'<span style="color:{score_color};font-weight:bold;">{sector.overall_score}</span>',
            unsafe_allow_html=True,
        )
        cols[2].markdown(
            f'<span style="color:{exposure_color};">{sector.exposure.value}</span>',
            unsafe_allow_html=True,
        )
        cols[3].markdown(f"{direction_icon} {sector.direction.value}")
        cols[4].markdown(f"{sector.confidence}%")


def render_heatmap_grid(heatmap: SectorHeatmap):
    num_rows = (len(heatmap.sectors) + 3) // 4
    for row_idx in range(num_rows):
        row_sectors = heatmap.sectors[row_idx * 4 : (row_idx + 1) * 4]
        cols = st.columns(4)
        for col_idx, sector in enumerate(row_sectors):
            with cols[col_idx]:
                _render_sector_tile(sector)


def _render_sector_tile(sector):
    score_color = _score_color(sector.overall_score)
    exposure_color = _exposure_color(sector.exposure.value)
    d = sector.direction.value
    direction_icon = "📈" if d == "Bullish" else "📉" if d == "Bearish" else "➡️"

    st.markdown(
        f"""
        <div style="
            border: 1px solid #333; border-radius: 8px;
            padding: 0.75rem; margin: 0.25rem 0;
            background: rgba(128,128,128,0.03);
        ">
            <div style="font-size:0.85rem; font-weight:bold; margin-bottom:0.3rem;">{sector.sector_name}</div>
            <div style="font-size:1.5rem; font-weight:bold; color:{score_color};">{sector.overall_score}</div>
            <div style="font-size:0.75rem; color:{exposure_color};">{sector.exposure.value}</div>
            <div style="font-size:0.75rem;">{direction_icon} {sector.direction.value}</div>
            <div style="font-size:0.7rem; color:#888;">Confidence: {sector.confidence}%</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_heatmap_legend():
    st.markdown("**Legend**")
    legend_cols = st.columns(5)
    legend_cols[0].markdown(f'<span style="color:{_score_color(80)};">■ Critical (≥70)</span>', unsafe_allow_html=True)
    legend_cols[1].markdown(f'<span style="color:{_score_color(55)};">■ High (50-69)</span>', unsafe_allow_html=True)
    c = _score_color(35)
    legend_cols[2].markdown(f'<span style="color:{c};">■ Moderate (30-49)</span>', unsafe_allow_html=True)
    legend_cols[3].markdown(f'<span style="color:{_score_color(15)};">■ Low (<30)</span>', unsafe_allow_html=True)
    legend_cols[4].markdown("📈 Bullish | 📉 Bearish | ➡️ Neutral")


def render_sector_detail(sector):
    score_color = _score_color(sector.overall_score)

    st.markdown(f"## {sector.sector_name}")
    score_html = (
        f"<span style='color:{score_color};font-size:1.2rem;'>"
        f"{sector.overall_score}/100</span>"
    )
    st.markdown(f"**Overall Risk Score:** {score_html}", unsafe_allow_html=True)

    detail_cols = st.columns(4)
    detail_cols[0].metric("Exposure", sector.exposure.value)
    detail_cols[1].metric("Direction", sector.direction.value)
    detail_cols[2].metric("Confidence", f"{sector.confidence}%")
    detail_cols[3].metric("Score vs Macro", f"{sector.overall_score - sector.sector_specific_contribution:.0f}")

    with st.expander("**Score Breakdown**", expanded=True):
        st.markdown(f"- Oil contribution: {sector.oil_contribution:.1f}")
        st.markdown(f"- Currency contribution: {sector.currency_contribution:.1f}")
        st.markdown(f"- Inflation contribution: {sector.inflation_contribution:.1f}")
        st.markdown(f"- FII contribution: {sector.fii_contribution:.1f}")
        st.markdown(f"- Sector-specific: {sector.sector_specific_contribution:.1f}")
        st.caption("Final score = Macro baseline (40%) × components + sector-specific (60%)")

    with st.expander("**Key Drivers**", expanded=True):
        for d in sector.key_drivers:
            st.markdown(f"- {d}")

    with st.expander("**Primary Risks**"):
        for r in sector.primary_risks:
            st.markdown(f"- {r}")

    with st.expander("**Positive Opportunities**"):
        for o in sector.positive_opportunities:
            st.markdown(f"- {o}")

    with st.expander("**Short-term & Medium-term Outlook**"):
        st.markdown(f"**Short-term:** {sector.short_term_outlook}")
        st.markdown(f"**Medium-term:** {sector.medium_term_outlook}")

    st.markdown("---")
    st.markdown("**Explanation**")
    st.caption(sector.explanation)


def _score_color(score: int) -> str:
    if score >= 70:
        return "#ff1744"
    if score >= 50:
        return "#ff9100"
    if score >= 30:
        return "#ffa726"
    return "#66bb6a"


def _exposure_color(exposure: str) -> str:
    return {"Critical": "#ff1744", "High": "#ff9100", "Moderate": "#ffa726", "Low": "#66bb6a"}.get(exposure, "#888")
