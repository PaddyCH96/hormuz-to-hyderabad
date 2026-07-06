

class TestMetricsComponent:
    def test_render_metric_row_imports(self):
        from app.components.metrics import render_metric_row
        assert callable(render_metric_row)

    def test_render_metric_row_with_snapshot(self, mocker):
        from app.components.metrics import render_metric_row
        from app.models import MacroSnapshot
        col1, col2, col3 = mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock()
        snap = MacroSnapshot(usd_inr=85.62, cpi=157.55, fii_net_flow=-1805.37,
                             as_of_date=None)
        render_metric_row(col1, col2, col3, snap)
        col1.metric.assert_called_once()
        col2.metric.assert_called_once()
        col3.metric.assert_called_once()

    def test_render_metric_row_with_nones(self, mocker):
        from app.components.metrics import render_metric_row
        from app.models import MacroSnapshot
        col1, col2, col3 = mocker.MagicMock(), mocker.MagicMock(), mocker.MagicMock()
        snap = MacroSnapshot(usd_inr=None, cpi=None, fii_net_flow=None, as_of_date=None)
        render_metric_row(col1, col2, col3, snap)
        col1.metric.assert_called_once_with("USD/INR", "N/A")


class TestChartsComponent:
    def test_render_line_chart_imports(self):
        from app.components.charts import render_line_chart
        assert callable(render_line_chart)

    def test_render_line_chart_with_data(self, mocker):
        import pandas as pd

        from app.components.charts import render_line_chart
        mock_st = mocker.patch("app.components.charts.st")
        df = pd.DataFrame({
            "date": pd.to_datetime(["2026-01-01", "2026-02-01"]),
            "value": [100.0, 110.0],
        })
        render_line_chart(df, "date", "value", "title")
        assert mock_st.plotly_chart.called

    def test_render_line_chart_empty(self, mocker):
        import pandas as pd

        from app.components.charts import render_line_chart
        mock_st = mocker.patch("app.components.charts.st")
        render_line_chart(pd.DataFrame(), "date", "value", "title")
        assert mock_st.info.called


class TestTimelineComponent:
    def test_render_timeline_imports(self):
        from app.components.timeline import render_timeline
        assert callable(render_timeline)

    def test_render_timeline_with_events(self, mocker):
        from datetime import datetime

        from app.components.timeline import render_timeline
        from app.models import TimelineEvent
        mock_st = mocker.patch("app.components.timeline.st")
        events = [
            TimelineEvent(datetime(2026, 2, 28), "Event 1", "Desc 1", "geopolitical"),
            TimelineEvent(datetime(2026, 3, 2), "Event 2", "Desc 2", "oil"),
        ]
        render_timeline(events)
        assert mock_st.markdown.called

    def test_render_timeline_empty(self, mocker):
        from app.components.timeline import render_timeline
        mock_st = mocker.patch("app.components.timeline.st")
        render_timeline([])
        assert mock_st.info.called


class TestInsightsComponent:
    def test_render_insight_cards_imports(self):
        from app.components.insights import render_insight_cards
        assert callable(render_insight_cards)

    def test_render_insight_cards_with_data(self, mocker):
        from app.components.insights import render_insight_cards
        from app.models import Insight
        mock_st = mocker.patch("app.components.insights.st")
        insights = [
            Insight(category="Oil", message="Test message", severity="high", icon="🔴"),
        ]
        render_insight_cards(insights)
        assert mock_st.markdown.called

    def test_render_insight_cards_empty(self, mocker):
        from app.components.insights import render_insight_cards
        mock_st = mocker.patch("app.components.insights.st")
        render_insight_cards([])
        assert mock_st.info.called


class TestRiskComponent:
    def test_render_risk_gauge_imports(self):
        from app.components.risk import render_risk_gauge
        assert callable(render_risk_gauge)

    def test_render_risk_gauge_with_data(self, mocker):
        from app.components.risk import render_risk_gauge
        from app.models import RiskAssessment, RiskLevel
        mock_st = mocker.patch("app.components.risk.st")
        risk = RiskAssessment(57, 40, 60, 30, 50, 40, RiskLevel.HIGH)
        render_risk_gauge(risk)
        assert mock_st.markdown.called or mock_st.plotly_chart.called

    def test_render_risk_gauge_low(self, mocker):
        from app.components.risk import render_risk_gauge
        from app.models import RiskAssessment, RiskLevel
        mock_st = mocker.patch("app.components.risk.st")
        risk = RiskAssessment(10, 0, 0, 0, 0, 0, RiskLevel.LOW)
        render_risk_gauge(risk)
        assert mock_st.markdown.called or mock_st.plotly_chart.called
