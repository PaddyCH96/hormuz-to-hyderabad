from app.models.analytics import RiskAssessment, RiskLevel
from app.models.sector import ExpectedDirection, ExposureLevel
from app.services.sector_impact_engine import ECONOMIC_DEPENDENCIES, SECTOR_PROFILES, SectorImpactEngine

engine = SectorImpactEngine()

# Sample risk assessment matching typical 57/100 scenario
SAMPLE_RISK = RiskAssessment(
    overall_score=57,
    oil_risk=60,
    currency_risk=40,
    inflation_risk=30,
    fii_risk=50,
    data_quality_risk=40,
    level=RiskLevel.HIGH,
)


class TestSectorImpactEngine:
    def test_all_sectors_produce_valid_scores(self):
        for name, profile in SECTOR_PROFILES.items():
            result = engine.compute_sector(name, profile, SAMPLE_RISK, stale_count=2, total_datasets=4)
            assert 0 <= result.overall_score <= 100, f"{name}: score {result.overall_score} out of range"
            assert isinstance(result.exposure, ExposureLevel)
            assert isinstance(result.direction, ExpectedDirection)
            assert 0 <= result.confidence <= 100, f"{name}: confidence {result.confidence} out of range"

    def test_every_sector_has_explanation(self):
        for name, profile in SECTOR_PROFILES.items():
            result = engine.compute_sector(name, profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
            assert len(result.explanation) > 10, f"{name}: missing explanation"
            assert name in result.explanation

    def test_every_sector_has_short_term_outlook(self):
        for name, profile in SECTOR_PROFILES.items():
            result = engine.compute_sector(name, profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
            assert len(result.short_term_outlook) > 10, f"{name}: missing short-term outlook"

    def test_every_sector_has_medium_term_outlook(self):
        for name, profile in SECTOR_PROFILES.items():
            result = engine.compute_sector(name, profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
            assert len(result.medium_term_outlook) > 10, f"{name}: missing medium-term outlook"

    def test_confidence_drops_with_more_stale_data(self):
        high = engine._compute_confidence(0, 4)
        medium = engine._compute_confidence(2, 4)
        low = engine._compute_confidence(3, 4)
        assert high > medium > low

    def test_confidence_zero_when_no_datasets(self):
        assert engine._compute_confidence(0, 0) == 0

    def test_energy_sector_high_oil_sensitivity(self):
        profile = SECTOR_PROFILES["Energy"]
        result = engine.compute_sector("Energy", profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
        assert "Oil price" in " ".join(result.key_drivers)

    def test_aviation_hurt_by_oil(self):
        profile = SECTOR_PROFILES["Aviation"]
        result = engine.compute_sector("Aviation", profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
        assert result.direction in (ExpectedDirection.BEARISH, ExpectedDirection.NEUTRAL)

    def test_it_benefits_from_currency_depreciation(self):
        profile = SECTOR_PROFILES["Information Technology"]
        result = engine.compute_sector("IT", profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
        assert "export" in " ".join(result.key_drivers).lower()

    def test_scores_deterministic(self):
        profile = SECTOR_PROFILES["Oil & Gas"]
        r1 = engine.compute_sector("O&G", profile, SAMPLE_RISK, stale_count=1, total_datasets=4)
        r2 = engine.compute_sector("O&G", profile, SAMPLE_RISK, stale_count=1, total_datasets=4)
        assert r1.overall_score == r2.overall_score
        assert r1.direction == r2.direction
        assert r1.exposure == r2.exposure

    def test_different_risk_inputs_produce_different_scores(self):
        profile = SECTOR_PROFILES["Oil & Gas"]
        low_risk = RiskAssessment(10, 10, 10, 10, 10, 10, RiskLevel.LOW)
        high_risk = RiskAssessment(90, 80, 80, 80, 80, 80, RiskLevel.CRITICAL)
        r_low = engine.compute_sector("O&G", profile, low_risk, stale_count=0, total_datasets=4)
        r_high = engine.compute_sector("O&G", profile, high_risk, stale_count=0, total_datasets=4)
        assert r_high.overall_score > r_low.overall_score

    def test_classify_exposure_thresholds(self):
        assert engine._classify_exposure(80) == ExposureLevel.CRITICAL
        assert engine._classify_exposure(60) == ExposureLevel.HIGH
        assert engine._classify_exposure(40) == ExposureLevel.MODERATE
        assert engine._classify_exposure(20) == ExposureLevel.LOW

    def test_compute_sector_specific_score_range(self):
        for name, profile in SECTOR_PROFILES.items():
            score = engine._compute_sector_specific_score(profile)
            assert 0.0 <= score <= 1.0, f"{name}: sector score {score} out of range"

    def test_all_sectors_generate_key_drivers(self):
        for name, profile in SECTOR_PROFILES.items():
            result = engine.compute_sector(name, profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
            assert len(result.key_drivers) >= 1, f"{name}: no key drivers"

    def test_all_sectors_generate_risks(self):
        for name, profile in SECTOR_PROFILES.items():
            result = engine.compute_sector(name, profile, SAMPLE_RISK, stale_count=0, total_datasets=4)
            assert len(result.primary_risks) >= 1, f"{name}: no risks"


class TestSectorProfiles:
    def test_all_18_sectors_defined(self):
        assert len(SECTOR_PROFILES) == 18, f"Expected 18 sectors, got {len(SECTOR_PROFILES)}"

    def test_every_profile_has_import_export_defined(self):
        for name, p in SECTOR_PROFILES.items():
            assert 0.0 <= p.import_exposure <= 1.0, f"{name}: import_exposure out of range"
            assert 0.0 <= p.export_orientation <= 1.0, f"{name}: export_orientation out of range"
            assert 0.0 <= p.domestic_demand_exposure <= 1.0, f"{name}: domestic_demand_exposure out of range"

    def test_oil_sensitive_sectors(self):
        assert SECTOR_PROFILES["Energy"].oil_sensitivity == 1.0
        assert SECTOR_PROFILES["Oil & Gas"].oil_sensitivity == 1.0
        assert SECTOR_PROFILES["Aviation"].oil_sensitivity == 1.0

    def test_export_oriented_sectors(self):
        assert SECTOR_PROFILES["Information Technology"].export_orientation >= 0.5
        assert SECTOR_PROFILES["Pharmaceuticals"].export_orientation >= 0.5

    def test_domestic_focused_sectors(self):
        assert SECTOR_PROFILES["Retail"].domestic_demand_exposure >= 0.8
        assert SECTOR_PROFILES["FMCG"].domestic_demand_exposure >= 0.8
        assert SECTOR_PROFILES["Healthcare"].domestic_demand_exposure >= 0.8


class TestEconomicDependencies:
    def test_dependencies_exist(self):
        assert len(ECONOMIC_DEPENDENCIES) > 0

    def test_oil_to_aviation_dependency(self):
        deps = [d for d in ECONOMIC_DEPENDENCIES if d.source == "Oil & Gas" and d.target == "Aviation"]
        assert len(deps) == 1
        assert deps[0].strength >= 0.8

    def test_all_dependencies_have_descriptions(self):
        for d in ECONOMIC_DEPENDENCIES:
            assert len(d.description) > 5, f"Missing description for {d.source} → {d.target}"
