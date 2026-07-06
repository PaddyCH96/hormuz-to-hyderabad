from app.models.scenario import (
    BUILTIN_SCENARIOS,
    ForecastPoint,
    ImpactPropagationNode,
    ImpactPropagationResult,
    PropagationLevel,
    Recommendation,
    RecommendationAudience,
    ScenarioComparison,
    ScenarioInput,
    ScenarioResult,
    SectorForecast,
    TimeHorizon,
)


class TestScenarioInput:
    def test_default_values(self):
        si = ScenarioInput()
        assert si.oil_price == 85.0
        assert si.usd_inr == 85.5
        assert si.inflation == 4.5
        assert si.fii_flow == -500.0
        assert si.war_duration_days == 180

    def test_to_dict(self):
        si = ScenarioInput(oil_price=100.0, usd_inr=90.0)
        d = si.to_dict()
        assert d["oil_price"] == 100.0
        assert d["usd_inr"] == 90.0
        assert "war_duration_days" in d


class TestScenarioDefinition:
    def test_builtin_scenarios_defined(self):
        assert len(BUILTIN_SCENARIOS) == 6

    def test_each_scenario_has_required_fields(self):
        for name, sd in BUILTIN_SCENARIOS.items():
            assert len(sd.name) > 0
            assert len(sd.description) > 10
            assert len(sd.assumptions) >= 3
            assert 0 <= sd.confidence <= 100
            assert len(sd.rationale) > 10

    def test_baseline_scenario_high_confidence(self):
        assert BUILTIN_SCENARIOS["Baseline"].confidence >= 80

    def test_worst_case_low_confidence(self):
        assert BUILTIN_SCENARIOS["Worst Case"].confidence <= 40

    def test_each_scenario_has_unique_inputs(self):
        inputs_set = set()
        for name, sd in BUILTIN_SCENARIOS.items():
            key = (sd.inputs.oil_price, sd.inputs.usd_inr, sd.inputs.inflation)
            assert key not in inputs_set, f"Duplicate inputs for {name}"
            inputs_set.add(key)


class TestForecastPoint:
    def test_observed_by_default_only_first(self):
        fp = ForecastPoint(
            horizon=TimeHorizon.DAYS_30,
            projection_date="2026-08-05",
            macro_risk_score=50,
            oil_risk=40,
            currency_risk=30,
            inflation_risk=20,
            fii_risk=10,
            economic_stability_score=60,
            avg_sector_exposure=0.5,
            high_risk_sector_count=5,
            is_observed=False,
        )
        assert not fp.is_observed

    def test_observed_flag(self):
        fp = ForecastPoint(
            horizon=TimeHorizon.DAYS_30,
            projection_date="2026-08-05",
            macro_risk_score=50,
            oil_risk=40,
            currency_risk=30,
            inflation_risk=20,
            fii_risk=10,
            economic_stability_score=60,
            avg_sector_exposure=0.5,
            high_risk_sector_count=5,
            is_observed=True,
        )
        assert fp.is_observed

    def test_all_horizons_have_names(self):
        for h in TimeHorizon:
            assert len(h.value) > 0


class TestImpactPropagation:
    def test_propagation_node(self):
        node = ImpactPropagationNode(
            source="Oil & Gas",
            target="Aviation",
            propagated_score=75.0,
            path=["Oil & Gas", "Aviation"],
            depth=1,
            strength=0.9,
            description="ATF fuel costs",
        )
        assert node.source == "Oil & Gas"
        assert node.propagated_score == 75.0

    def test_propagation_result(self):
        nodes = [
            ImpactPropagationNode("A", "B", 50.0, ["A", "B"], 1, 0.5, "desc"),
        ]
        result = ImpactPropagationResult(chains=nodes, max_depth_reached=1, total_propagations=1)
        assert result.total_propagations == 1
        assert result.max_depth_reached == 1


class TestSectorForecast:
    def test_basic_properties(self):
        sf = SectorForecast(
            sector_name="Aviation",
            baseline_score=60,
            simulated_score=75,
            delta=15,
            direction_change=False,
            risk_level_change=True,
        )
        assert sf.delta == 15
        assert sf.risk_level_change
        assert not sf.direction_change


class TestScenarioComparison:
    def test_comparison_holds_references(self):

        def _make_result(name):
            return ScenarioResult(
                name=name,
                description="test",
                inputs=ScenarioInput(),
                generated_at="now",
                forecasts=[],
                sector_forecasts=[],
                propagation=ImpactPropagationResult([], 0, 0),
                economic_stability="Stable",
                overall_confidence=80,
            )

        a = _make_result("A")
        b = _make_result("B")
        comp = ScenarioComparison(
            baseline=a,
            alternative=b,
            macro_score_delta=10,
            stability_change="Worsening",
            sector_winners=["IT"],
            sector_losers=["Aviation"],
            confidence_delta=-5,
            key_differences=["Risk is higher"],
        )
        assert comp.macro_score_delta == 10
        assert comp.stability_change == "Worsening"
        assert len(comp.sector_winners) == 1
        assert len(comp.sector_losers) == 1


class TestRecommendation:
    def test_all_audiences(self):
        assert len(list(RecommendationAudience)) == 7

    def test_to_dict(self):
        rec = Recommendation(
            audience=RecommendationAudience.GOVERNMENT,
            title="Test Rec",
            message="Do something",
            priority="High",
            rationale="Because reasons",
            sector_focus="Energy",
        )
        d = rec.to_dict()
        assert d["audience"] == "Government"
        assert d["title"] == "Test Rec"
        assert d["priority"] == "High"

    def test_default_sector_focus(self):
        rec = Recommendation(
            audience=RecommendationAudience.INVESTORS,
            title="Test",
            message="Msg",
            priority="Low",
            rationale="Why",
        )
        assert rec.sector_focus == ""


class TestPropagationLevel:
    def test_all_levels(self):
        assert PropagationLevel.DIRECT.value == "direct"
        assert PropagationLevel.INDIRECT.value == "indirect"
        assert PropagationLevel.FULL.value == "full"
