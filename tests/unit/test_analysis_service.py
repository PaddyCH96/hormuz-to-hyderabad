from datetime import datetime

import pandas as pd

from app.models import OilShockMetrics
from app.services.analysis_service import AnalysisService


class TestAnalysisService:
    def test_load_brent_data_returns_sorted_df(self, mocker, sample_brent_path):
        mocker.patch("app.services.analysis_service.BRENT_CSV", sample_brent_path)
        svc = AnalysisService()
        df = svc.load_brent_data()
        assert isinstance(df, pd.DataFrame)
        assert len(df) > 0
        assert df["date"].is_monotonic_increasing

    def test_load_brent_data_has_required_columns(self, mocker, sample_brent_path):
        mocker.patch("app.services.analysis_service.BRENT_CSV", sample_brent_path)
        svc = AnalysisService()
        df = svc.load_brent_data()
        assert "date" in df.columns
        assert "brent_usd" in df.columns

    def test_load_brent_data_empty_csv(self, mocker, empty_csv_path):
        mocker.patch("app.services.analysis_service.BRENT_CSV", empty_csv_path)
        svc = AnalysisService()
        df = svc.load_brent_data()
        assert df.empty

    def test_compute_war_impact_returns_metrics(self, sample_brent_df):
        svc = AnalysisService()
        result = svc.compute_war_impact(sample_brent_df)
        assert isinstance(result, OilShockMetrics)
        assert result.pct_change > 0
        assert result.pre_war_price < result.post_war_price

    def test_compute_war_impact_correct_values(self, sample_brent_df):
        svc = AnalysisService()
        result = svc.compute_war_impact(sample_brent_df)
        assert result.pre_war_price == 71.32
        assert result.post_war_price == 77.24
        assert result.pre_war_date == datetime(2026, 2, 24)
        assert result.post_war_date == datetime(2026, 3, 2)

    def test_compute_war_impact_no_pre_war_data(self):
        svc = AnalysisService()
        df = pd.DataFrame({"date": pd.to_datetime(["2026-03-01", "2026-03-02"]), "brent_usd": [75.0, 76.0]})
        result = svc.compute_war_impact(df)
        assert result is None

    def test_compute_war_impact_no_post_war_data(self):
        svc = AnalysisService()
        df = pd.DataFrame({"date": pd.to_datetime(["2026-01-01", "2026-02-01"]), "brent_usd": [70.0, 71.0]})
        result = svc.compute_war_impact(df)
        assert result is None

    def test_compute_war_impact_empty_df(self):
        svc = AnalysisService()
        result = svc.compute_war_impact(pd.DataFrame())
        assert result is None

    def test_generate_chart_creates_html(self, mocker, sample_brent_df):
        mocker.patch("app.services.analysis_service.VISUALS_DIR")
        mocker.patch("app.services.analysis_service.BRENT_CHART", "/tmp/test_chart.html")
        mock_write = mocker.patch("plotly.graph_objects.Figure.write_html")
        svc = AnalysisService()
        svc.generate_chart(sample_brent_df)
        mock_write.assert_called_once()
