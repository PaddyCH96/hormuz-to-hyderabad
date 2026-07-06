from datetime import datetime

import pandas as pd
import pytest

from app.models import (
    CrisisAssessment,
    DataFreshness,
    Insight,
    RiskAssessment,
    RiskLevel,
    TimelineEvent,
    TrendDirection,
    TrendResult,
)
from app.services.analytics_service import AnalyticsService, _safe_float


class TestSafeFloat:
    def test_none(self):
        assert _safe_float(None) is None

    def test_float(self):
        assert _safe_float(42.5) == 42.5

    def test_int(self):
        assert _safe_float(42) == 42.0

    def test_string_number(self):
        assert _safe_float("42.5") == 42.5

    def test_invalid(self):
        assert _safe_float("abc") is None


class TestClassifyTrend:
    @pytest.mark.parametrize("pct,threshold,expected", [
        (0.0, 3.0, TrendDirection.STABLE),
        (1.0, 3.0, TrendDirection.STABLE),
        (2.9, 3.0, TrendDirection.STABLE),
        (3.0, 3.0, TrendDirection.RISING),
        (3.1, 3.0, TrendDirection.RISING),
        (5.0, 3.0, TrendDirection.RISING),
        (-3.1, 3.0, TrendDirection.FALLING),
        (-5.0, 3.0, TrendDirection.FALLING),
        (-2.9, 3.0, TrendDirection.STABLE),
        (10.0, 1.0, TrendDirection.RISING),
        (-10.0, 1.0, TrendDirection.FALLING),
    ])
    def test_classify_trend(self, pct, threshold, expected):
        result = AnalyticsService._classify_trend(pct, threshold)
        assert result == expected


class TestComputeOilTrend:
    def test_returns_trend_result(self, analytics_service, sample_brent_df):
        result = analytics_service._compute_oil_trend(sample_brent_df)
        assert isinstance(result, TrendResult)
        assert result.days_covered > 0

    def test_rising_trend(self, analytics_service, sample_brent_df):
        result = analytics_service._compute_oil_trend(sample_brent_df)
        assert result.direction == TrendDirection.RISING
        assert result.pct_change > 0

    def test_empty_dataframe(self, analytics_service):
        result = analytics_service._compute_oil_trend(pd.DataFrame())
        assert result.direction == TrendDirection.STABLE
        assert result.value is None

    def test_single_row(self, analytics_service):
        df = pd.DataFrame({"date": pd.to_datetime(["2026-03-01"]), "brent_usd": [75.0]})
        result = analytics_service._compute_oil_trend(df)
        assert result.direction == TrendDirection.STABLE

    def test_falling_trend(self, analytics_service):
        df = pd.DataFrame({
            "date": pd.to_datetime(["2026-01-01", "2026-01-15", "2026-02-01"]),
            "brent_usd": [80.0, 75.0, 70.0],
        })
        result = analytics_service._compute_oil_trend(df)
        assert result.direction == TrendDirection.FALLING


class TestComputeInrTrend:
    def test_returns_trend_result(self, analytics_service, sample_usd_inr_df):
        result = analytics_service._compute_inr_trend(sample_usd_inr_df)
        assert isinstance(result, TrendResult)

    def test_rising_inr(self, analytics_service, sample_usd_inr_df):
        result = analytics_service._compute_inr_trend(sample_usd_inr_df)
        assert result.direction == TrendDirection.RISING

    def test_empty_dataframe(self, analytics_service):
        result = analytics_service._compute_inr_trend(pd.DataFrame())
        assert result.direction == TrendDirection.STABLE

    def test_falling_trend(self, analytics_service):
        df = pd.DataFrame({
            "date": pd.to_datetime(["2026-01-01", "2026-02-01", "2026-03-01"]),
            "usd_inr": [85.0, 84.0, 83.0],
        })
        result = analytics_service._compute_inr_trend(df)
        assert result.direction == TrendDirection.FALLING


class TestComputeInflationTrend:
    def test_returns_trend_result(self, analytics_service, sample_cpi_df):
        result = analytics_service._compute_inflation_trend(sample_cpi_df)
        assert isinstance(result, TrendResult)

    def test_rising_inflation(self, analytics_service, sample_cpi_df):
        result = analytics_service._compute_inflation_trend(sample_cpi_df)
        assert result.direction == TrendDirection.RISING

    def test_empty_dataframe(self, analytics_service):
        result = analytics_service._compute_inflation_trend(pd.DataFrame())
        assert result.direction == TrendDirection.STABLE

    def test_uses_last_6_points(self, analytics_service):
        df = pd.DataFrame({
            "date": pd.to_datetime([f"2024-0{i}-01" for i in range(1, 10)]),
            "cpi": [150.0 + i for i in range(9)],
        })
        result = analytics_service._compute_inflation_trend(df)
        assert result.value is not None

    def test_falling_inflation(self, analytics_service):
        df = pd.DataFrame({
            "date": pd.to_datetime(["2024-10-01", "2024-11-01", "2024-12-01",
                                     "2025-01-01", "2025-02-01", "2025-03-01"]),
            "cpi": [160.0, 158.0, 156.0, 154.0, 152.0, 150.0],
        })
        result = analytics_service._compute_inflation_trend(df)
        assert result.direction == TrendDirection.FALLING


class TestComputeFiiTrend:
    def test_returns_trend_result(self, analytics_service, sample_fii_df):
        result = analytics_service._compute_fii_trend(sample_fii_df)
        assert isinstance(result, TrendResult)

    def test_empty_dataframe(self, analytics_service):
        result = analytics_service._compute_fii_trend(pd.DataFrame())
        assert result.direction == TrendDirection.STABLE
        assert result.value is None

    def test_single_row_returns_stable(self, analytics_service):
        df = pd.DataFrame({"netValue": [500.0]})
        result = analytics_service._compute_fii_trend(df)
        assert result.direction == TrendDirection.STABLE

    def test_two_rows_volatile(self, analytics_service):
        df = pd.DataFrame({"netValue": [500.0, 1000.0]})
        result = analytics_service._compute_fii_trend(df)
        assert result.direction == TrendDirection.VOLATILE
        assert result.value == 1000.0

    def test_negative_netflow(self, analytics_service):
        df = pd.DataFrame({"netValue": [-500.0, -1805.37]})
        result = analytics_service._compute_fii_trend(df)
        assert result.value < 0


class TestComputeDataFreshness:
    def test_returns_list(self, analytics_service, sample_brent_df, macro_data):
        result = analytics_service._compute_data_freshness(macro_data, sample_brent_df)
        assert isinstance(result, list)
        assert len(result) == 4

    def test_contains_all_datasets(self, analytics_service, sample_brent_df, macro_data):
        result = analytics_service._compute_data_freshness(macro_data, sample_brent_df)
        names = [f.dataset for f in result]
        assert "Brent Crude" in names
        assert "USD/INR" in names
        assert "CPI" in names
        assert "FII" in names

    def test_stale_threshold(self, analytics_service, sample_brent_df, macro_data):
        result = analytics_service._compute_data_freshness(macro_data, sample_brent_df)
        for f in result:
            assert f.days_since_update is not None
            assert isinstance(f.is_stale, bool)

    def test_empty_brent(self, analytics_service, macro_data):
        result = analytics_service._compute_data_freshness(macro_data, pd.DataFrame())
        names = [f.dataset for f in result]
        assert "Brent Crude" not in names


class TestComputeRiskAssessment:
    def test_returns_risk_assessment(self, analytics_service):
        oil = TrendResult(77.24, 8.30, TrendDirection.RISING, 30)
        inr = TrendResult(85.62, 2.93, TrendDirection.RISING, 60)
        cpi = TrendResult(157.55, 0.35, TrendDirection.RISING, 150)
        fii = TrendResult(-1805.37, None, TrendDirection.VOLATILE, 1)
        freshness = [
            DataFreshness("Brent", datetime(2026, 3, 23), 5, False),
            DataFreshness("USD/INR", datetime(2026, 3, 23), 5, False),
            DataFreshness("CPI", datetime(2025, 3, 1), 400, True),
            DataFreshness("FII", datetime(2026, 3, 24), 4, False),
        ]

        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, freshness)
        assert isinstance(result, RiskAssessment)
        assert 0 <= result.overall_score <= 100
        assert isinstance(result.level, RiskLevel)

    def test_score_components_present(self, analytics_service):
        oil = TrendResult(77.24, 8.30, TrendDirection.RISING, 30)
        inr = TrendResult(85.62, 2.93, TrendDirection.RISING, 60)
        cpi = TrendResult(157.55, 0.35, TrendDirection.RISING, 150)
        fii = TrendResult(-1805.37, None, TrendDirection.VOLATILE, 1)
        freshness = []

        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, freshness)
        assert result.oil_risk >= 0
        assert result.currency_risk >= 0
        assert result.inflation_risk >= 0
        assert result.fii_risk >= 0
        assert result.data_quality_risk >= 0

    def test_all_none_returns_low(self, analytics_service):
        oil = TrendResult(None, None, TrendDirection.STABLE, 0)
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        freshness = []

        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, freshness)
        assert result.overall_score == 4  # fii default (30) * 0.15 = 4.5, truncated

    @pytest.mark.parametrize("oil_pct,expected_score", [
        (25.0, 80),
        (15.0, 60),
        (8.0, 40),
        (3.0, 20),
        (0.0, 20),
    ])
    def test_oil_score_thresholds(self, analytics_service, oil_pct, expected_score):
        oil = TrendResult(None, oil_pct, TrendDirection.RISING, 30)
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, [])
        assert result.oil_risk == expected_score

    @pytest.mark.parametrize("inr_pct,expected_score", [
        (6.0, 80),
        (4.0, 60),
        (2.0, 40),
        (0.5, 20),
        (0.0, 20),
    ])
    def test_inr_score_thresholds(self, analytics_service, inr_pct, expected_score):
        oil = TrendResult(None, None, TrendDirection.STABLE, 0)
        inr = TrendResult(None, inr_pct, TrendDirection.RISING, 30)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, [])
        assert result.currency_risk == expected_score

    @pytest.mark.parametrize("cpi_pct,expected_score", [
        (6.0, 70),
        (3.0, 50),
        (1.0, 30),
        (0.0, 30),
    ])
    def test_cpi_score_thresholds(self, analytics_service, cpi_pct, expected_score):
        oil = TrendResult(None, None, TrendDirection.STABLE, 0)
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, cpi_pct, TrendDirection.RISING, 150)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, [])
        assert result.inflation_risk == expected_score

    @pytest.mark.parametrize("fii_value,expected_score", [
        (-3000.0, 80),
        (-1500.0, 60),
        (-500.0, 50),
        (500.0, 20),
        (None, 30),
    ])
    def test_fii_score_thresholds(self, analytics_service, fii_value, expected_score):
        oil = TrendResult(None, None, TrendDirection.STABLE, 0)
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(fii_value, None, TrendDirection.VOLATILE, 1)
        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, [])
        assert result.fii_risk == expected_score

    def test_data_quality_score(self, analytics_service):
        oil = TrendResult(None, None, TrendDirection.STABLE, 0)
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        freshness = [
            DataFreshness("A", datetime(2026, 1, 1), 100, True),
            DataFreshness("B", datetime(2026, 1, 1), 100, True),
            DataFreshness("C", datetime(2026, 3, 24), 5, False),
        ]
        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, freshness)
        assert result.data_quality_risk == 40  # 2 stale * 20

    def test_data_quality_capped(self, analytics_service):
        oil = TrendResult(None, None, TrendDirection.STABLE, 0)
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        freshness = [DataFreshness(f"DS{i}", datetime(2026, 1, 1), 100, True) for i in range(10)]
        result = analytics_service._compute_risk_assessment(oil, inr, cpi, fii, freshness)
        assert result.data_quality_risk == 80  # capped


class TestGenerateInsights:
    def test_returns_list_of_insights(self, analytics_service):
        oil = type("Oil", (), {"pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24})()
        inr = TrendResult(85.62, 2.93, TrendDirection.RISING, 60)
        cpi = TrendResult(157.55, 0.35, TrendDirection.RISING, 150)
        fii = TrendResult(-1805.37, None, TrendDirection.VOLATILE, 1)
        freshness = [
            DataFreshness("CPI", datetime(2025, 3, 1), 400, True),
        ]
        result = analytics_service._generate_insights(oil, inr, cpi, fii, freshness)
        assert isinstance(result, list)
        assert all(isinstance(i, Insight) for i in result)

    def test_all_categories_present(self, analytics_service):
        oil = type("Oil", (), {"pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24})()
        inr = TrendResult(85.62, 2.93, TrendDirection.RISING, 60)
        cpi = TrendResult(157.55, 0.35, TrendDirection.RISING, 150)
        fii = TrendResult(-1805.37, None, TrendDirection.VOLATILE, 1)
        freshness = [DataFreshness("CPI", datetime(2025, 3, 1), 400, True)]
        result = analytics_service._generate_insights(oil, inr, cpi, fii, freshness)
        categories = {i.category for i in result}
        assert "Oil" in categories
        assert "Currency" in categories
        assert "Inflation" in categories
        assert "FII" in categories
        assert "Data Quality" in categories

    def test_no_oil_data(self, analytics_service):
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        freshness = []
        result = analytics_service._generate_insights(None, inr, cpi, fii, freshness)
        categories = {i.category for i in result}
        assert "Oil" not in categories

    def test_no_stale_data(self, analytics_service):
        oil = type("Oil", (), {"pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24})()
        inr = TrendResult(85.62, 2.93, TrendDirection.RISING, 60)
        cpi = TrendResult(157.55, 0.35, TrendDirection.RISING, 150)
        fii = TrendResult(-1805.37, None, TrendDirection.VOLATILE, 1)
        freshness = []
        result = analytics_service._generate_insights(oil, inr, cpi, fii, freshness)
        categories = {i.category for i in result}
        assert "Data Quality" not in categories

    def test_oil_high_severity(self, analytics_service):
        oil = type("Oil", (), {"pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24})()
        inr = TrendResult(None, None, TrendDirection.STABLE, 0)
        cpi = TrendResult(None, None, TrendDirection.STABLE, 0)
        fii = TrendResult(None, None, TrendDirection.VOLATILE, 1)
        result = analytics_service._generate_insights(oil, inr, cpi, fii, [])
        oil_insights = [i for i in result if i.category == "Oil"]
        assert len(oil_insights) == 1
        assert oil_insights[0].icon == "🔴"


class TestGenerateTimeline:
    def test_returns_list(self, analytics_service, sample_brent_df, macro_data):
        oil = type("Oil", (), {
            "pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24,
            "post_war_date": datetime(2026, 3, 2),
        })()
        result = analytics_service._generate_timeline(sample_brent_df, macro_data, oil)
        assert isinstance(result, list)
        assert all(isinstance(e, TimelineEvent) for e in result)

    def test_geopolitical_event_present(self, analytics_service, sample_brent_df, macro_data):
        oil = type("Oil", (), {
            "pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24,
            "post_war_date": datetime(2026, 3, 2),
        })()
        result = analytics_service._generate_timeline(sample_brent_df, macro_data, oil)
        types = {e.event_type for e in result}
        assert "geopolitical" in types

    def test_oil_event_present(self, analytics_service, sample_brent_df, macro_data):
        oil = type("Oil", (), {
            "pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24,
            "post_war_date": datetime(2026, 3, 2),
        })()
        result = analytics_service._generate_timeline(sample_brent_df, macro_data, oil)
        types = {e.event_type for e in result}
        assert "oil" in types

    def test_currency_events_present(self, analytics_service, sample_brent_df, macro_data):
        oil = type("Oil", (), {
            "pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24,
            "post_war_date": datetime(2026, 3, 2),
        })()
        result = analytics_service._generate_timeline(sample_brent_df, macro_data, oil)
        types = {e.event_type for e in result}
        assert "currency" in types

    def test_fii_event_present(self, analytics_service, sample_brent_df, macro_data):
        oil = type("Oil", (), {
            "pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24,
            "post_war_date": datetime(2026, 3, 2),
        })()
        result = analytics_service._generate_timeline(sample_brent_df, macro_data, oil)
        types = {e.event_type for e in result}
        assert "fii" in types

    def test_chronological_order(self, analytics_service, sample_brent_df, macro_data):
        oil = type("Oil", (), {
            "pct_change": 8.30, "pre_war_price": 71.32, "post_war_price": 77.24,
            "post_war_date": datetime(2026, 3, 2),
        })()
        result = analytics_service._generate_timeline(sample_brent_df, macro_data, oil)
        dates = [e.date for e in result]
        assert dates == sorted(dates)

    def test_no_oil_data(self, analytics_service, sample_brent_df, macro_data):
        result = analytics_service._generate_timeline(sample_brent_df, macro_data, None)
        types = {e.event_type for e in result}
        assert "oil" not in types


class TestGenerateExecutiveSummary:
    def test_returns_string(self, analytics_service):
        risk = RiskAssessment(57, 40, 60, 30, 50, 40, RiskLevel.HIGH)
        snapshot = type("Snapshot", (), {
            "usd_inr": 85.62, "cpi": 157.55, "fii_net_flow": -1805.37,
            "as_of_date": datetime(2026, 3, 24),
        })()
        oil = type("Oil", (), {"post_war_price": 77.24, "pct_change": 8.30})()
        freshness = []

        result = analytics_service._generate_executive_summary(snapshot, oil, risk, [], freshness)
        assert isinstance(result, str)
        assert len(result) > 0
        assert "77" in result
        assert "High" in result

    def test_no_oil_data(self, analytics_service):
        risk = RiskAssessment(20, 0, 0, 0, 0, 0, RiskLevel.LOW)
        snapshot = type("Snapshot", (), {
            "usd_inr": None, "cpi": None, "fii_net_flow": None,
            "as_of_date": None,
        })()
        freshness = []

        result = analytics_service._generate_executive_summary(snapshot, None, risk, [], freshness)
        assert "unavailable" in result
        assert risk.level.value in result

    def test_stale_warning_included(self, analytics_service):
        risk = RiskAssessment(40, 20, 20, 20, 20, 40, RiskLevel.MODERATE)
        snapshot = type("Snapshot", (), {
            "usd_inr": 85.0, "cpi": None, "fii_net_flow": None,
            "as_of_date": datetime(2026, 3, 24),
        })()
        freshness = [DataFreshness("CPI", datetime(2025, 3, 1), 400, True)]
        result = analytics_service._generate_executive_summary(snapshot, None, risk, [], freshness)
        assert "stale" in result.lower() or "outdated" in result.lower()


class TestGetCrisisAssessment:
    def test_returns_crisis_assessment(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert isinstance(result, CrisisAssessment)

    def test_has_all_fields(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert result.oil_shock_pct is not None
        assert result.inr_change_pct is not None
        assert result.cpi_latest is not None
        assert result.fii_latest is not None
        assert isinstance(result.risk, RiskAssessment)
        assert isinstance(result.insights, list)
        assert isinstance(result.timeline, list)
        assert isinstance(result.executive_summary, str)
        assert isinstance(result.data_freshness, list)

    def test_risk_score_in_range(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert 0 <= result.risk.overall_score <= 100

    def test_deterministic_output(self, analytics_service):
        result1 = analytics_service.get_crisis_assessment()
        result2 = analytics_service.get_crisis_assessment()
        assert result1.risk.overall_score == result2.risk.overall_score
        assert len(result1.insights) == len(result2.insights)
        assert len(result1.timeline) == len(result2.timeline)

    def test_insights_generated(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert len(result.insights) >= 1

    def test_timeline_events_generated(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert len(result.timeline) >= 1

    def test_data_freshness_tracked(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert len(result.data_freshness) >= 1
