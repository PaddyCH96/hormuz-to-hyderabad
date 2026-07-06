"""End-to-end integration tests for the sector heatmap pipeline."""

from datetime import datetime

from app.models.analytics import CrisisAssessment, DataFreshness, Insight, RiskAssessment, RiskLevel, TimelineEvent
from app.services.economic_intelligence import EconomicIntelligenceService

svc = EconomicIntelligenceService()

SAMPLE_ASSESSMENT = CrisisAssessment(
    snapshot_date=datetime(2026, 7, 6),
    oil_shock_pct=8.3,
    inr_change_pct=2.93,
    inr_direction="Rising",
    cpi_latest=157.55,
    inflation_direction="Falling",
    fii_latest=-1805.37,
    risk=RiskAssessment(
        overall_score=57,
        oil_risk=60,
        currency_risk=40,
        inflation_risk=20,
        fii_risk=50,
        data_quality_risk=40,
        level=RiskLevel.HIGH,
    ),
    insights=[Insight("Oil", "Oil prices rising", "high", "🔴")],
    timeline=[TimelineEvent(datetime(2026, 2, 28), "Conflict", "War started", "geopolitical")],
    executive_summary="Test summary",
    data_freshness=[
        DataFreshness("Brent", datetime(2026, 4, 1), 96, True),
        DataFreshness("USD/INR", datetime(2026, 4, 1), 96, True),
        DataFreshness("CPI", datetime(2025, 3, 1), 492, True),
        DataFreshness("FII", datetime(2026, 3, 25), 103, True),
    ],
)


def test_sector_pipeline_returns_valid_heatmap():
    result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
    assert result is not None
    assert len(result.sectors) == 18


def test_sector_scores_are_within_range():
    result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
    for sector in result.sectors:
        assert 0 <= sector.overall_score <= 100


def test_high_oil_sensitivity_sectors_score_higher():
    result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
    sectors_map = {s.sector_name: s for s in result.sectors}
    aviation = sectors_map["Aviation"]
    it = sectors_map["Information Technology"]
    assert aviation.overall_score > it.overall_score


def test_sector_explanations_reference_correct_sector():
    result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
    for sector in result.sectors:
        assert sector.sector_name in sector.explanation


def test_pipeline_handles_low_macro_risk():
    low_risk = CrisisAssessment(
        snapshot_date=datetime(2026, 7, 6),
        oil_shock_pct=0.5,
        inr_change_pct=0.2,
        inr_direction="Stable",
        cpi_latest=155.0,
        inflation_direction="Stable",
        fii_latest=500.0,
        risk=RiskAssessment(
            overall_score=15,
            oil_risk=20,
            currency_risk=20,
            inflation_risk=20,
            fii_risk=20,
            data_quality_risk=0,
            level=RiskLevel.LOW,
        ),
        insights=[],
        timeline=[],
        executive_summary="Low risk",
        data_freshness=[
            DataFreshness("Brent", datetime(2026, 7, 1), 5, False),
            DataFreshness("USD/INR", datetime(2026, 7, 1), 5, False),
        ],
    )
    result = svc._compute_sector_heatmap(low_risk)
    for sector in result.sectors:
        assert 0 <= sector.overall_score <= 100


def test_pipeline_handles_high_macro_risk():
    high_risk = CrisisAssessment(
        snapshot_date=datetime(2026, 7, 6),
        oil_shock_pct=25.0,
        inr_change_pct=8.0,
        inr_direction="Rising",
        cpi_latest=170.0,
        inflation_direction="Rising",
        fii_latest=-5000.0,
        risk=RiskAssessment(
            overall_score=85,
            oil_risk=80,
            currency_risk=80,
            inflation_risk=70,
            fii_risk=80,
            data_quality_risk=80,
            level=RiskLevel.SEVERE,
        ),
        insights=[],
        timeline=[],
        executive_summary="High risk",
        data_freshness=[
            DataFreshness("Brent", datetime(2026, 7, 1), 5, False),
        ],
    )
    result = svc._compute_sector_heatmap(high_risk)
    for sector in result.sectors:
        assert 0 <= sector.overall_score <= 100
    assert result.macro_risk_score >= 80
