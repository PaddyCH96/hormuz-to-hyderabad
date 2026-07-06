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


class TestEconomicIntelligenceService:
    def test_returns_sector_heatmap(self):
        result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
        assert result is not None
        assert result.total_sectors == 18
        assert len(result.sectors) == 18

    def test_sectors_sorted_by_score_descending(self):
        result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
        scores = [s.overall_score for s in result.sectors]
        assert scores == sorted(scores, reverse=True)

    def test_macro_risk_score_preserved(self):
        result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
        assert result.macro_risk_score == 57

    def test_data_quality_warnings_propagated(self):
        result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
        assert len(result.data_quality_warnings) == 4

    def test_risk_counts_sum_to_total(self):
        result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
        total = result.high_risk_count + result.moderate_risk_count + result.low_risk_count
        assert total == result.total_sectors

    def test_as_of_date_from_assessment(self):
        result = svc._compute_sector_heatmap(SAMPLE_ASSESSMENT)
        assert result.as_of_date == datetime(2026, 7, 6)

    def test_heatmap_without_stale_data(self):
        fresh = CrisisAssessment(
            snapshot_date=datetime(2026, 7, 6),
            oil_shock_pct=8.3,
            inr_change_pct=2.93,
            inr_direction="Rising",
            cpi_latest=157.55,
            inflation_direction="Falling",
            fii_latest=-1805.37,
            risk=SAMPLE_ASSESSMENT.risk,
            insights=SAMPLE_ASSESSMENT.insights,
            timeline=SAMPLE_ASSESSMENT.timeline,
            executive_summary="Test",
            data_freshness=[
                DataFreshness("Brent", datetime(2026, 7, 1), 5, False),
                DataFreshness("USD/INR", datetime(2026, 7, 1), 5, False),
            ],
        )
        result = svc._compute_sector_heatmap(fresh)
        assert len(result.data_quality_warnings) == 0
        assert all(s.confidence >= 70 for s in result.sectors)

    def test_empty_data_freshness_does_not_crash(self):
        no_data = CrisisAssessment(
            snapshot_date=datetime(2026, 7, 6),
            oil_shock_pct=None,
            inr_change_pct=None,
            inr_direction="Stable",
            cpi_latest=None,
            inflation_direction="Stable",
            fii_latest=None,
            risk=SAMPLE_ASSESSMENT.risk,
            insights=[],
            timeline=[],
            executive_summary="",
            data_freshness=[],
        )
        result = svc._compute_sector_heatmap(no_data)
        assert result.total_sectors == 18
