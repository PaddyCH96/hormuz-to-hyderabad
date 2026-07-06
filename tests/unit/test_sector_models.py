from app.models.sector import (
    DependencyType,
    EconomicDependency,
    ExpectedDirection,
    ExposureLevel,
    SectorHeatmap,
    SectorImpact,
    SectorSensitivity,
)


class TestSectorSensitivity:
    def test_default_construction(self):
        s = SectorSensitivity()
        assert s.oil_sensitivity == 0.0
        assert s.import_exposure == 0.0
        assert s.export_orientation == 0.0
        assert s.domestic_demand_exposure == 0.0

    def test_adjust_score_positive_direction(self):
        s = SectorSensitivity(oil_direction=1)
        result = s.adjust_score(80.0, 0.5, s.oil_direction)
        assert result == 40.0

    def test_adjust_score_negative_direction(self):
        s = SectorSensitivity(oil_direction=-1)
        result = s.adjust_score(80.0, 0.5, s.oil_direction)
        assert result == -40.0

    def test_adjust_score_zero_sensitivity(self):
        s = SectorSensitivity(oil_direction=1)
        result = s.adjust_score(80.0, 0.0, s.oil_direction)
        assert result == 0.0


class TestExposureLevel:
    def test_low_enum(self):
        assert ExposureLevel.LOW.value == "Low"

    def test_moderate_enum(self):
        assert ExposureLevel.MODERATE.value == "Moderate"

    def test_high_enum(self):
        assert ExposureLevel.HIGH.value == "High"

    def test_critical_enum(self):
        assert ExposureLevel.CRITICAL.value == "Critical"


class TestExpectedDirection:
    def test_bullish(self):
        assert ExpectedDirection.BULLISH.value == "Bullish"

    def test_neutral(self):
        assert ExpectedDirection.NEUTRAL.value == "Neutral"

    def test_bearish(self):
        assert ExpectedDirection.BEARISH.value == "Bearish"


class TestEconomicDependency:
    def test_direct_dependency(self):
        d = EconomicDependency("Oil", "Aviation", DependencyType.DIRECT, 0.9, "Fuel costs")
        assert d.source == "Oil"
        assert d.target == "Aviation"
        assert d.strength == 0.9
        assert d.dependency_type == DependencyType.DIRECT

    def test_indirect_dependency(self):
        d = EconomicDependency("A", "B", DependencyType.INDIRECT, 0.5, "indirect")
        assert d.lag_days == 0

    def test_custom_lag(self):
        d = EconomicDependency("A", "B", DependencyType.DIRECT, 0.5, "test", lag_days=30)
        assert d.lag_days == 30


class TestSectorImpact:
    def test_minimal_construction(self):
        si = SectorImpact(
            sector_name="Test",
            overall_score=45,
            exposure=ExposureLevel.MODERATE,
            direction=ExpectedDirection.NEUTRAL,
            confidence=70,
        )
        assert si.sector_name == "Test"
        assert si.overall_score == 45

    def test_to_dict_contains_expected_keys(self):
        si = SectorImpact(
            sector_name="Test",
            overall_score=45,
            exposure=ExposureLevel.MODERATE,
            direction=ExpectedDirection.NEUTRAL,
            confidence=70,
        )
        d = si.to_dict()
        assert d["sector_name"] == "Test"
        assert d["overall_score"] == 45
        assert d["exposure"] == "Moderate"
        assert d["direction"] == "Neutral"
        assert d["confidence"] == 70

    def test_to_dict_with_contributions(self):
        si = SectorImpact(
            sector_name="Test",
            overall_score=50,
            exposure=ExposureLevel.HIGH,
            direction=ExpectedDirection.BEARISH,
            confidence=50,
            oil_contribution=30.0,
            currency_contribution=-10.0,
            key_drivers=["Oil prices"],
            primary_risks=["Inflation"],
            positive_opportunities=["Export growth"],
        )
        d = si.to_dict()
        assert d["oil_contribution"] == 30.0
        assert d["currency_contribution"] == -10.0
        assert d["key_drivers"] == ["Oil prices"]
        assert d["primary_risks"] == ["Inflation"]
        assert d["positive_opportunities"] == ["Export growth"]


class TestSectorHeatmap:
    def test_empty_construction(self):
        h = SectorHeatmap(sectors=[], as_of_date=None)
        assert h.total_sectors == 0
        assert h.high_risk_count == 0
        assert h.macro_risk_score == 0

    def test_post_init_counts_sectors_correctly(self):
        sectors = [
            SectorImpact("A", 80, ExposureLevel.CRITICAL, ExpectedDirection.BEARISH, 80),
            SectorImpact("B", 60, ExposureLevel.HIGH, ExpectedDirection.BEARISH, 70),
            SectorImpact("C", 40, ExposureLevel.MODERATE, ExpectedDirection.NEUTRAL, 60),
            SectorImpact("D", 20, ExposureLevel.LOW, ExpectedDirection.NEUTRAL, 50),
        ]
        h = SectorHeatmap(sectors=sectors, as_of_date=None)
        assert h.total_sectors == 4
        assert h.high_risk_count == 2
        assert h.moderate_risk_count == 1
        assert h.low_risk_count == 1

    def test_data_quality_warnings(self):
        h = SectorHeatmap(
            sectors=[],
            as_of_date=None,
            data_quality_warnings=["CPI data stale", "FII data stale"],
        )
        assert len(h.data_quality_warnings) == 2
