"""
Economic Intelligence Service — Orchestrator for sector impact analysis.

Composes the SectorImpactEngine with macro context from AnalyticsService.
Future phases (Scenario Simulator, Ask the Analyst) should consume this service.
"""

from datetime import datetime

import streamlit as st

from app.models.analytics import CrisisAssessment
from app.models.sector import SectorHeatmap, SectorImpact
from app.services.sector_impact_engine import SECTOR_PROFILES, SectorImpactEngine

engine = SectorImpactEngine()


class EconomicIntelligenceService:
    @st.cache_data(ttl=300, show_spinner="Analyzing sector impacts…")
    def get_sector_heatmap(_self, assessment: CrisisAssessment) -> SectorHeatmap:  # noqa: N805
        return _self._compute_sector_heatmap(assessment)

    def _compute_sector_heatmap(self, assessment: CrisisAssessment) -> SectorHeatmap:
        risk = assessment.risk
        stale_count = sum(1 for f in assessment.data_freshness if f.is_stale)
        total_datasets = len(assessment.data_freshness) or 1

        sectors: list[SectorImpact] = []
        for name, profile in SECTOR_PROFILES.items():
            sector = engine.compute_sector(name, profile, risk, stale_count, total_datasets)
            sectors.append(sector)

        sectors.sort(key=lambda s: s.overall_score, reverse=True)
        stale_sources = [f.dataset for f in assessment.data_freshness if f.is_stale]

        return SectorHeatmap(
            sectors=sectors,
            as_of_date=assessment.snapshot_date or datetime.today(),
            macro_risk_score=risk.overall_score,
            data_quality_warnings=stale_sources,
        )
