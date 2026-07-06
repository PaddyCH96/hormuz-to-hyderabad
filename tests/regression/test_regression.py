from datetime import datetime

import pandas as pd
import pytest


class TestPhase1Regression:
    """Phase 1 protections: no IndexError on empty data, graceful degradation."""

    def test_empty_dataframe_guard(self):
        df = pd.DataFrame()
        assert df.empty
        # Should not raise IndexError
        if not df.empty:
            df.iloc[-1]

    def test_fii_date_parsing(self):
        dates = pd.to_datetime(["25-Mar-2026"], format="%d-%b-%Y", errors="coerce")
        assert dates[0] == datetime(2026, 3, 25)

    def test_fii_date_parsing_coerce(self):
        dates = pd.to_datetime(["not-a-date", "25-Mar-2026"], format="%d-%b-%Y", errors="coerce")
        assert pd.isna(dates[0])
        assert dates[1] == datetime(2026, 3, 25)

    def test_validate_environment_raises_on_missing(self, monkeypatch):
        from config.settings import validate_environment
        monkeypatch.setenv("FRED_API_KEY", "")
        with pytest.raises(SystemExit):
            validate_environment()

    def test_validate_environment_returns_key(self):
        from config.settings import FRED_API_KEY, validate_environment
        key = validate_environment()
        assert key == FRED_API_KEY

    def test_oil_analysis_no_pre_war_data(self):
        from app.services.analysis_service import AnalysisService
        svc = AnalysisService()
        df = pd.DataFrame({"date": pd.to_datetime(["2026-03-01"]), "brent_usd": [75.0]})
        result = svc.compute_war_impact(df)
        assert result is None  # No data before WAR_START

    def test_oil_analysis_no_post_war_data(self):
        from app.services.analysis_service import AnalysisService
        svc = AnalysisService()
        df = pd.DataFrame({"date": pd.to_datetime(["2026-01-01"]), "brent_usd": [70.0]})
        result = svc.compute_war_impact(df)
        assert result is None

    def test_safe_read_csv_missing(self):
        from utils.validation import safe_read_csv
        df = safe_read_csv("/nonexistent/path/file.csv", "test")
        assert df.empty


class TestPhase2Regression:
    """Phase 2: architecture separation, service contracts."""

    def test_market_service_returns_snapshot(self, mocker, sample_usd_inr_path, sample_cpi_path, sample_fii_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", sample_cpi_path)
        mocker.patch("app.services.market_service.FII_CSV", sample_fii_path)

        from app.services.market_service import MarketService
        svc = MarketService()
        snap = svc.get_latest_snapshot()
        assert snap.usd_inr is not None
        assert snap.as_of_date is not None

    def test_analysis_service_war_impact(self, sample_brent_df):
        from app.services.analysis_service import AnalysisService
        svc = AnalysisService()
        result = svc.compute_war_impact(sample_brent_df)
        assert result is not None
        assert result.pre_war_price == 71.32
        assert result.post_war_price == 77.24

    def test_csv_repository_returns_tuple(self, sample_brent_path):
        from app.repositories.csv_repository import CsvRepository
        repo = CsvRepository(sample_brent_path, "brent")
        df, warnings = repo.load_all()
        assert isinstance(df, pd.DataFrame)
        assert isinstance(warnings, list)

    def test_config_imports(self):
        from config.constants import WAR_START
        from config.paths import DATA_DIR
        assert WAR_START == datetime(2026, 2, 28)
        assert DATA_DIR is not None


class TestPhase3Regression:
    """Phase 3: analytics engine integrity."""

    def test_trend_classification_contract(self):
        from app.models import TrendDirection
        from app.services.analytics_service import AnalyticsService
        assert AnalyticsService._classify_trend(0.0, 3.0) == TrendDirection.STABLE
        assert AnalyticsService._classify_trend(5.0, 3.0) == TrendDirection.RISING
        assert AnalyticsService._classify_trend(-5.0, 3.0) == TrendDirection.FALLING

    def test_risk_scoring_deterministic(self, analytics_service):
        r1 = analytics_service.get_crisis_assessment()
        r2 = analytics_service.get_crisis_assessment()
        assert r1.risk.overall_score == r2.risk.overall_score

    def test_data_freshness_threshold(self):
        from app.services.analytics_service import STALE_DAYS
        assert STALE_DAYS == 90

    def test_analytics_service_public_api(self):
        from app.services.analytics_service import AnalyticsService
        svc = AnalyticsService()
        assert hasattr(svc, "get_crisis_assessment")
        assert callable(svc.get_crisis_assessment)

    def test_crisis_assessment_full_structure(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert result.risk.overall_score is not None
        assert result.data_freshness is not None
        assert result.executive_summary is not None

    def test_no_regression_in_known_outputs(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert 0 < result.risk.overall_score <= 100
        assert isinstance(result.risk.level.value, str)


class TestPhase5Regression:
    """Phase 5: sector heatmap engine integrity."""

    def test_sector_impact_engine_importable(self):
        from app.services.sector_impact_engine import SECTOR_PROFILES, SectorImpactEngine
        assert SectorImpactEngine is not None
        assert len(SECTOR_PROFILES) == 18

    def test_economic_intelligence_service_importable(self):
        from app.services.economic_intelligence import EconomicIntelligenceService
        assert EconomicIntelligenceService is not None

    def test_sector_models_importable(self):
        from app.models.sector import (
            ExposureLevel,
            SectorHeatmap,
            SectorImpact,
        )
        assert SectorImpact is not None
        assert SectorHeatmap is not None
        assert ExposureLevel is not None

    def test_sector_heatmap_page_importable(self):
        from app.pages.sector_heatmap import render_sector_heatmap
        assert callable(render_sector_heatmap)

    def test_sector_scoring_deterministic(self):
        from app.models.analytics import RiskAssessment, RiskLevel
        from app.services.sector_impact_engine import SECTOR_PROFILES, SectorImpactEngine
        engine = SectorImpactEngine()
        risk = RiskAssessment(57, 60, 40, 30, 50, 40, RiskLevel.HIGH)
        r1 = engine.compute_sector("Aviation", SECTOR_PROFILES["Aviation"], risk, 2, 4)
        r2 = engine.compute_sector("Aviation", SECTOR_PROFILES["Aviation"], risk, 2, 4)
        assert r1.overall_score == r2.overall_score
        assert r1.direction == r2.direction

    def test_economic_dependencies_defined(self):
        from app.services.sector_impact_engine import ECONOMIC_DEPENDENCIES
        assert len(ECONOMIC_DEPENDENCIES) >= 8
        for dep in ECONOMIC_DEPENDENCIES:
            assert dep.strength > 0
            assert len(dep.description) > 5


class TestPhase6Regression:
    """Phase 6: scenario intelligence engine integrity."""

    def test_scenario_engine_importable(self):
        from app.services.scenario_engine import ScenarioEngine
        engine = ScenarioEngine()
        assert engine is not None
        assert hasattr(engine, "run_scenario")

    def test_scenario_models_importable(self):
        from app.models.scenario import (
            BUILTIN_SCENARIOS,
            ScenarioInput,
            ScenarioResult,
        )
        assert len(BUILTIN_SCENARIOS) == 6
        assert ScenarioInput is not None
        assert ScenarioResult is not None

    def test_scenario_page_importable(self):
        from app.pages.scenario_simulator import render_scenario_simulator
        assert callable(render_scenario_simulator)

    def test_scenario_components_importable(self):
        from app.components.scenario_components import (
            render_forecast_table,
            render_recommendation_cards,
            render_sector_comparison,
        )
        assert callable(render_forecast_table)
        assert callable(render_recommendation_cards)
        assert callable(render_sector_comparison)

    def test_scenario_engine_deterministic(self):
        from app.models.scenario import BUILTIN_SCENARIOS
        from app.services.scenario_engine import ScenarioEngine
        engine = ScenarioEngine()
        inputs = BUILTIN_SCENARIOS["Baseline"].inputs
        r1 = engine.run_scenario(inputs)
        r2 = engine.run_scenario(inputs)
        assert r1.forecasts[0].macro_risk_score == r2.forecasts[0].macro_risk_score

    def test_scenario_engine_runs_all_builtins(self):
        from app.services.scenario_engine import ScenarioEngine
        engine = ScenarioEngine()
        for name in engine.list_builtin_scenarios():
            sd = engine.get_builtin_scenario(name)
            result = engine.run_scenario(sd.inputs, name=sd.name)
            assert result.economic_stability in ("Stable", "Strained", "Unstable", "Critical")
