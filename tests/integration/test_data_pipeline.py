
import pandas as pd


class TestCsvToServicePipeline:
    def test_repository_to_market_service(self, mocker, sample_usd_inr_path, sample_cpi_path, sample_fii_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", sample_cpi_path)
        mocker.patch("app.services.market_service.FII_CSV", sample_fii_path)

        from app.services.market_service import MarketService
        svc = MarketService()
        data = svc.load_macro_data()

        assert not data["usd_inr"].empty
        assert not data["cpi"].empty
        assert not data["fii"].empty
        assert "date" in data["usd_inr"].columns
        assert "date" in data["cpi"].columns
        assert "date" in data["fii"].columns
        assert pd.api.types.is_datetime64_any_dtype(data["usd_inr"]["date"])
        assert pd.api.types.is_datetime64_any_dtype(data["cpi"]["date"])

    def test_repository_to_analysis_service(self, mocker, sample_brent_path):
        mocker.patch("app.services.analysis_service.BRENT_CSV", sample_brent_path)

        from app.services.analysis_service import AnalysisService
        svc = AnalysisService()
        df = svc.load_brent_data()

        assert not df.empty
        assert df["date"].is_monotonic_increasing
        result = svc.compute_war_impact(df)
        assert result is not None
        assert result.pre_war_price != result.post_war_price

    def test_full_pipeline(self, mocker, sample_brent_path, sample_usd_inr_path, sample_cpi_path, sample_fii_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", sample_cpi_path)
        mocker.patch("app.services.market_service.FII_CSV", sample_fii_path)
        mocker.patch("app.services.analysis_service.BRENT_CSV", sample_brent_path)

        from app.services.analytics_service import AnalyticsService
        svc = AnalyticsService()
        assessment = svc.get_crisis_assessment()

        assert assessment.risk.overall_score > 0
        assert len(assessment.insights) >= 1
        assert len(assessment.timeline) >= 1
        assert len(assessment.data_freshness) >= 1
        assert len(assessment.executive_summary) > 0

    def test_pipeline_with_empty_data(self, mocker, empty_csv_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", empty_csv_path)
        mocker.patch("app.services.market_service.CPI_CSV", empty_csv_path)
        mocker.patch("app.services.market_service.FII_CSV", empty_csv_path)
        mocker.patch("app.services.analysis_service.BRENT_CSV", empty_csv_path)

        from app.services.analytics_service import AnalyticsService
        svc = AnalyticsService()
        assessment = svc.get_crisis_assessment()

        assert assessment.risk.overall_score >= 0
        assert len(assessment.executive_summary) > 0

    def test_pipeline_with_partial_data(self, mocker, sample_brent_path, sample_usd_inr_path, empty_csv_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", empty_csv_path)
        mocker.patch("app.services.market_service.FII_CSV", empty_csv_path)
        mocker.patch("app.services.analysis_service.BRENT_CSV", sample_brent_path)

        from app.services.analytics_service import AnalyticsService
        svc = AnalyticsService()
        assessment = svc.get_crisis_assessment()

        assert assessment.risk.overall_score >= 0
        assert len(assessment.data_freshness) >= 1

    def test_war_impact_calculation_through_pipeline(self, mocker, sample_brent_path, sample_usd_inr_path, sample_cpi_path, sample_fii_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", sample_cpi_path)
        mocker.patch("app.services.market_service.FII_CSV", sample_fii_path)
        mocker.patch("app.services.analysis_service.BRENT_CSV", sample_brent_path)

        from app.services.analysis_service import AnalysisService
        svc = AnalysisService()
        df = svc.load_brent_data()
        impact = svc.compute_war_impact(df)

        assert impact is not None
        assert impact.pre_war_price != impact.post_war_price
        assert impact.pct_change != 0


class TestAnalyticsDeterminism:
    def test_identical_inputs_produce_identical_output(self, analytics_service):
        result1 = analytics_service.get_crisis_assessment()
        result2 = analytics_service.get_crisis_assessment()

        assert result1.risk.overall_score == result2.risk.overall_score
        assert result1.oil_shock_pct == result2.oil_shock_pct
        assert result1.inr_change_pct == result2.inr_change_pct
        assert len(result1.insights) == len(result2.insights)
        assert len(result1.timeline) == len(result2.timeline)

    def test_risk_score_range(self, analytics_service):
        result = analytics_service.get_crisis_assessment()
        assert 0 <= result.risk.overall_score <= 100
        assert 0 <= result.risk.oil_risk <= 100
        assert 0 <= result.risk.currency_risk <= 100
        assert 0 <= result.risk.inflation_risk <= 100
        assert 0 <= result.risk.fii_risk <= 100
        assert 0 <= result.risk.data_quality_risk <= 100
