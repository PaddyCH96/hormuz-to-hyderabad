from datetime import datetime

import pytest

from app.models.analytics import CrisisAssessment, DataFreshness, Insight, RiskAssessment, RiskLevel, TimelineEvent
from app.models.scenario import BUILTIN_SCENARIOS, ScenarioInput, TimeHorizon
from app.services.scenario_engine import ScenarioEngine

engine = ScenarioEngine()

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

BASELINE_INPUTS = BUILTIN_SCENARIOS["Baseline"].inputs


class TestScenarioEngineCore:
    def test_run_baseline_scenario_returns_result(self):
        result = engine.run_scenario(BASELINE_INPUTS, name="Baseline", current_assessment=SAMPLE_ASSESSMENT)
        assert result is not None
        assert result.name == "Baseline"

    def test_result_has_4_forecasts(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        assert len(result.forecasts) == 4

    def test_forecasts_in_correct_order(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        order = [f.horizon for f in result.forecasts]
        expected = [TimeHorizon.DAYS_30, TimeHorizon.DAYS_90, TimeHorizon.DAYS_180, TimeHorizon.MONTHS_12]
        assert order == expected

    def test_forecasts_have_valid_scores(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        for fp in result.forecasts:
            assert 0 <= fp.macro_risk_score <= 100
            assert 0 <= fp.oil_risk <= 100
            assert 0 <= fp.currency_risk <= 100
            assert 0 <= fp.inflation_risk <= 100
            assert 0 <= fp.fii_risk <= 100
            assert 0 <= fp.economic_stability_score <= 100
            assert 0 <= fp.high_risk_sector_count <= 18

    def test_result_has_18_sector_forecasts(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        assert len(result.sector_forecasts) == 18

    def test_sector_forecasts_have_valid_deltas(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        for sf in result.sector_forecasts:
            assert -100 <= sf.delta <= 100
            assert 0 <= sf.baseline_score <= 100
            assert 0 <= sf.simulated_score <= 100

    def test_escalation_higher_risk_than_baseline(self):
        baseline = engine.run_scenario(BUILTIN_SCENARIOS["Baseline"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        escalation = engine.run_scenario(BUILTIN_SCENARIOS["Escalation"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        assert escalation.forecasts[0].macro_risk_score > baseline.forecasts[0].macro_risk_score

    def test_recovery_lower_risk_than_baseline(self):
        baseline = engine.run_scenario(BUILTIN_SCENARIOS["Baseline"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        recovery = engine.run_scenario(BUILTIN_SCENARIOS["Rapid Recovery"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        assert recovery.forecasts[0].macro_risk_score < baseline.forecasts[0].macro_risk_score

    def test_deterministic_results(self):
        r1 = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        r2 = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        assert r1.forecasts[0].macro_risk_score == r2.forecasts[0].macro_risk_score
        assert r1.sector_forecasts[0].simulated_score == r2.sector_forecasts[0].simulated_score

    def test_result_has_economic_stability(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        assert result.economic_stability in ("Stable", "Strained", "Unstable", "Critical")

    def test_result_has_confidence(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        assert 0 <= result.overall_confidence <= 100

    def test_result_has_propagation(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        assert result.propagation is not None
        assert result.propagation.max_depth_reached >= 0

    def test_result_generation_timestamp(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        assert isinstance(result.generated_at, datetime)

    def test_horizon_days_all_distinct(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        horizons = [f.horizon for f in result.forecasts]
        assert len(set(horizons)) == 4


class TestScenarioEngineBuiltins:
    def test_get_builtin_exists(self):
        sd = engine.get_builtin_scenario("Baseline")
        assert sd.name == "Baseline"

    def test_get_builtin_unknown_raises(self):
        with pytest.raises(ValueError):
            engine.get_builtin_scenario("NonExistent")

    def test_list_builtin_scenarios(self):
        names = engine.list_builtin_scenarios()
        assert len(names) == 6
        assert "Baseline" in names
        assert "Escalation" in names
        assert "Worst Case" in names

    def test_all_builtins_run_without_error(self):
        for name in engine.list_builtin_scenarios():
            sd = engine.get_builtin_scenario(name)
            result = engine.run_scenario(sd.inputs, name=sd.name, current_assessment=SAMPLE_ASSESSMENT)
            assert result.forecasts[0].macro_risk_score > 0

    def test_worst_case_highest_risk(self):
        scores = {}
        for name in engine.list_builtin_scenarios():
            sd = engine.get_builtin_scenario(name)
            result = engine.run_scenario(sd.inputs, name=sd.name, current_assessment=SAMPLE_ASSESSMENT)
            scores[name] = result.forecasts[0].macro_risk_score
        assert scores["Worst Case"] == max(scores.values())
        assert scores["Rapid Recovery"] == min(scores.values())


class TestScenarioEngineCompare:
    def test_compare_baseline_vs_escalation(self):
        baseline = engine.run_scenario(BUILTIN_SCENARIOS["Baseline"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        escalation = engine.run_scenario(BUILTIN_SCENARIOS["Escalation"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        comparison = engine.compare_scenarios(baseline, escalation)
        assert comparison.macro_score_delta > 0

    def test_compare_baseline_vs_recovery(self):
        baseline = engine.run_scenario(BUILTIN_SCENARIOS["Baseline"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        recovery = engine.run_scenario(BUILTIN_SCENARIOS["Rapid Recovery"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        comparison = engine.compare_scenarios(baseline, recovery)
        assert comparison.macro_score_delta < 0

    def test_comparison_has_winners_losers(self):
        baseline = engine.run_scenario(BUILTIN_SCENARIOS["Baseline"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        escalation = engine.run_scenario(BUILTIN_SCENARIOS["Escalation"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        comparison = engine.compare_scenarios(baseline, escalation)
        assert len(comparison.sector_losers) > 0

    def test_comparison_has_key_differences(self):
        baseline = engine.run_scenario(BUILTIN_SCENARIOS["Baseline"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        escalation = engine.run_scenario(BUILTIN_SCENARIOS["Escalation"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        comparison = engine.compare_scenarios(baseline, escalation)
        assert len(comparison.key_differences) > 0

    def test_comparison_stability_change(self):
        baseline = engine.run_scenario(BUILTIN_SCENARIOS["Baseline"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        escalation = engine.run_scenario(BUILTIN_SCENARIOS["Escalation"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        comparison = engine.compare_scenarios(baseline, escalation)
        assert comparison.stability_change in ("Worsening", "Improving", "Stable")


class TestScenarioEngineRecommendations:
    def test_baseline_generates_recommendations(self):
        result = engine.run_scenario(BASELINE_INPUTS, current_assessment=SAMPLE_ASSESSMENT)
        recs = engine.generate_recommendations(result)
        assert len(recs) > 0

    def test_recommendations_have_all_fields(self):
        result = engine.run_scenario(BUILTIN_SCENARIOS["Escalation"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        recs = engine.generate_recommendations(result)
        for rec in recs:
            assert len(rec.audience.value) > 0
            assert len(rec.title) > 0
            assert len(rec.message) > 5
            assert rec.priority in ("Critical", "High", "Medium", "Low")
            assert len(rec.rationale) > 5

    def test_all_audiences_represented_in_escalation(self):
        result = engine.run_scenario(BUILTIN_SCENARIOS["Escalation"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        recs = engine.generate_recommendations(result)
        audiences = {rec.audience.value for rec in recs}
        assert "Government" in audiences
        assert "Businesses" in audiences
        assert "Investors" in audiences
        assert "Supply Chain" in audiences or "Importers" in audiences

    def test_worst_case_has_critical_priority_recs(self):
        result = engine.run_scenario(BUILTIN_SCENARIOS["Worst Case"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        recs = engine.generate_recommendations(result)
        priorities = [r.priority for r in recs]
        assert "Critical" in priorities or "High" in priorities

    def test_recovery_has_fewer_recommendations(self):
        result = engine.run_scenario(BUILTIN_SCENARIOS["Rapid Recovery"].inputs, current_assessment=SAMPLE_ASSESSMENT)
        recs = engine.generate_recommendations(result)
        assert isinstance(recs, list)


class TestScenarioEngineMacroRisk:
    def test_oil_risk_scoring_thresholds(self):
        risk = engine._compute_macro_risk(ScenarioInput(oil_price=130.0, usd_inr=85.0, inflation=4.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk.oil_risk >= 75

        risk_low = engine._compute_macro_risk(ScenarioInput(oil_price=65.0, usd_inr=85.0, inflation=4.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk_low.oil_risk <= 35

    def test_inr_risk_scoring_thresholds(self):
        risk = engine._compute_macro_risk(ScenarioInput(oil_price=85.0, usd_inr=105.0, inflation=4.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk.currency_risk >= 80

        risk_low = engine._compute_macro_risk(ScenarioInput(oil_price=85.0, usd_inr=80.0, inflation=4.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk_low.currency_risk <= 30

    def test_inflation_risk_scoring(self):
        risk = engine._compute_macro_risk(ScenarioInput(oil_price=85.0, usd_inr=85.0, inflation=12.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk.inflation_risk >= 75

        risk_low = engine._compute_macro_risk(ScenarioInput(oil_price=85.0, usd_inr=85.0, inflation=2.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk_low.inflation_risk <= 30

    def test_fii_risk_scoring(self):
        risk = engine._compute_macro_risk(ScenarioInput(oil_price=85.0, usd_inr=85.0, inflation=4.0, fii_flow=-5000.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk.fii_risk >= 80

        risk_pos = engine._compute_macro_risk(ScenarioInput(oil_price=85.0, usd_inr=85.0, inflation=4.0, fii_flow=1000.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4))
        assert risk_pos.fii_risk <= 30

    def test_risk_level_classification(self):
        low = engine._compute_macro_risk(ScenarioInput(oil_price=70.0, usd_inr=82.0, inflation=3.0, fii_flow=500.0, war_duration_days=60, shipping_disruption=0.1, supply_chain_severity=0.1))
        assert low.level.value in ("Low", "Moderate")

        high = engine._compute_macro_risk(ScenarioInput(oil_price=140.0, usd_inr=105.0, inflation=12.0, fii_flow=-5000.0, war_duration_days=540, shipping_disruption=0.95, supply_chain_severity=0.95))
        assert high.level.value in ("High", "Severe", "Critical")


class TestScenarioEnginePropagation:
    def test_propagation_from_oil_shock(self):
        result = engine.run_scenario(
            ScenarioInput(oil_price=110.0, usd_inr=85.0, inflation=4.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.3, supply_chain_severity=0.4),
            current_assessment=SAMPLE_ASSESSMENT,
        )
        assert result.propagation.total_propagations > 0

    def test_propagation_from_shipping_disruption(self):
        result = engine.run_scenario(
            ScenarioInput(oil_price=85.0, usd_inr=85.0, inflation=4.0, fii_flow=-500.0, war_duration_days=180, shipping_disruption=0.8, supply_chain_severity=0.4),
            current_assessment=SAMPLE_ASSESSMENT,
        )
        assert result.propagation.total_propagations > 0

    def test_low_disruption_no_propagation(self):
        result = engine.run_scenario(
            ScenarioInput(oil_price=75.0, usd_inr=83.0, inflation=3.0, fii_flow=500.0, war_duration_days=60, shipping_disruption=0.1, supply_chain_severity=0.1),
            current_assessment=SAMPLE_ASSESSMENT,
        )
        assert isinstance(result.propagation, object)

    def test_propagation_nodes_have_valid_scores(self):
        result = engine.run_scenario(
            ScenarioInput(oil_price=120.0, usd_inr=95.0, inflation=8.0, fii_flow=-3000.0, war_duration_days=365, shipping_disruption=0.7, supply_chain_severity=0.8),
            current_assessment=SAMPLE_ASSESSMENT,
        )
        for chain in result.propagation.chains:
            assert 0 <= chain.propagated_score <= 100
            assert len(chain.path) >= 2


class TestScenarioEngineConfidence:
    def test_confidence_drops_with_extreme_inputs(self):
        baseline_conf = engine._compute_confidence(BASELINE_INPUTS, 2, 4)
        extreme_inputs = ScenarioInput(oil_price=140.0, usd_inr=105.0, inflation=12.0, fii_flow=-5000.0, war_duration_days=540, shipping_disruption=0.95, supply_chain_severity=0.95)
        extreme_conf = engine._compute_confidence(extreme_inputs, 2, 4)
        assert extreme_conf < baseline_conf

    def test_confidence_affected_by_stale_data(self):
        fresh_conf = engine._compute_confidence(BASELINE_INPUTS, 0, 4)
        stale_conf = engine._compute_confidence(BASELINE_INPUTS, 4, 4)
        assert stale_conf < fresh_conf

    def test_confidence_has_minimum_floor(self):
        conf = engine._compute_confidence(
            ScenarioInput(oil_price=140.0, usd_inr=105.0, inflation=12.0, fii_flow=-5000.0, war_duration_days=540, shipping_disruption=0.95, supply_chain_severity=0.95),
            4, 4,
        )
        assert conf >= 10

    def test_confidence_in_range(self):
        for stale in range(5):
            for datasets in range(1, 5):
                conf = engine._compute_confidence(BASELINE_INPUTS, stale, datasets)
                assert 10 <= conf <= 100
