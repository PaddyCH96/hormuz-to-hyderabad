from unittest.mock import MagicMock, patch

from app.models.sector import ExpectedDirection, ExposureLevel, SectorHeatmap, SectorImpact


def _sample_heatmap() -> SectorHeatmap:
    sectors = [
        SectorImpact("Aviation", 78, ExposureLevel.CRITICAL, ExpectedDirection.BEARISH, 70,
                     oil_contribution=50.0, currency_contribution=-10.0),
        SectorImpact("IT", 25, ExposureLevel.LOW, ExpectedDirection.BULLISH, 90,
                     oil_contribution=-5.0, currency_contribution=20.0,
                     key_drivers=["Currency depreciation boosts exports"],
                     primary_risks=["Global demand slowdown"],
                     positive_opportunities=["Market share gains"],
                     short_term_outlook="Positive near term",
                     medium_term_outlook="Cautiously optimistic",
                     explanation="IT sector shows resilience."),
        SectorImpact("FMCG", 45, ExposureLevel.MODERATE, ExpectedDirection.NEUTRAL, 60),
        SectorImpact("Energy", 65, ExposureLevel.HIGH, ExpectedDirection.BEARISH, 50),
    ]
    return SectorHeatmap(
        sectors=sectors, as_of_date=None,
        macro_risk_score=57,
    )


class TestRenderHeatmapTable:
    def test_renders_rows_for_each_sector(self):
        import app.components.heatmap as hm
        with patch("app.components.heatmap.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock(), MagicMock(), MagicMock()]
            hm.render_heatmap_table(_sample_heatmap())
            assert mock_st.columns.call_count >= 1

    def test_legend_renders(self):
        import app.components.heatmap as hm
        with patch("app.components.heatmap.st") as mock_st:
            mock_st.columns.return_value = [MagicMock() for _ in range(5)]
            hm.render_heatmap_legend()
            assert mock_st.columns.call_count >= 1


class TestRenderHeatmapGrid:
    def test_renders_tiles(self):
        import app.components.heatmap as hm
        with patch("app.components.heatmap.st") as mock_st:
            mock_st.columns.return_value = [MagicMock(), MagicMock(), MagicMock(), MagicMock()]
            hm.render_heatmap_grid(_sample_heatmap())
            assert mock_st.columns.call_count >= 1


class TestRenderSectorDetail:
    def test_renders_detail_for_sector(self):
        import app.components.heatmap as hm
        heatmap = _sample_heatmap()
        with patch("app.components.heatmap.st") as mock_st:
            mock_st.columns.return_value = [MagicMock() for _ in range(4)]
            hm.render_sector_detail(heatmap.sectors[1])
            assert mock_st.columns.call_count >= 1
            assert mock_st.markdown.call_count >= 1


class TestScoreColor:
    def test_critical_score_color(self):
        from app.components.heatmap import _score_color
        assert _score_color(80) == "#ff1744"
        assert _score_color(70) == "#ff1744"

    def test_high_score_color(self):
        from app.components.heatmap import _score_color
        assert _score_color(60) == "#ff9100"
        assert _score_color(50) == "#ff9100"

    def test_moderate_score_color(self):
        from app.components.heatmap import _score_color
        assert _score_color(40) == "#ffa726"
        assert _score_color(30) == "#ffa726"

    def test_low_score_color(self):
        from app.components.heatmap import _score_color
        assert _score_color(20) == "#66bb6a"


class TestExposureColor:
    def test_exposure_colors(self):
        from app.components.heatmap import _exposure_color
        assert _exposure_color("Critical") == "#ff1744"
        assert _exposure_color("High") == "#ff9100"
        assert _exposure_color("Moderate") == "#ffa726"
        assert _exposure_color("Low") == "#66bb6a"
