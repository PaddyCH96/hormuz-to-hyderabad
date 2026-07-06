"""
Scenario Intelligence Engine — Predictive simulation and forecast service.

Consumes AnalyticsService for current state, SectorImpactEngine for sector
scoring. All outputs are deterministic. No machine learning. No duplicated
calculations from existing services.

Future AI components (RAG, Ask the Analyst) should consume this engine
instead of implementing their own forecasting logic.
"""

from datetime import datetime, timedelta

from app.models.analytics import CrisisAssessment, RiskAssessment, RiskLevel
from app.models.scenario import (
    BUILTIN_SCENARIOS,
    ForecastPoint,
    ImpactPropagationNode,
    ImpactPropagationResult,
    Recommendation,
    RecommendationAudience,
    ScenarioComparison,
    ScenarioDefinition,
    ScenarioInput,
    ScenarioResult,
    SectorForecast,
    TimeHorizon,
)
from app.services.analytics_service import AnalyticsService
from app.services.sector_impact_engine import ECONOMIC_DEPENDENCIES, SECTOR_PROFILES, SectorImpactEngine

STALE_DAYS = 90


class ScenarioEngine:
    def __init__(self):
        self._analytics = AnalyticsService()
        self._sector_engine = SectorImpactEngine()

    def run_scenario(
        self,
        inputs: ScenarioInput,
        name: str = "Custom",
        description: str = "User-defined scenario",
        current_assessment: CrisisAssessment | None = None,
    ) -> ScenarioResult:
        if current_assessment is None:
            current_assessment = self._analytics.get_crisis_assessment()

        base_risk = current_assessment.risk
        stale_count = sum(1 for f in current_assessment.data_freshness if f.is_stale)
        total_datasets = len(current_assessment.data_freshness) or 1

        forecasts = self._compute_forecasts(inputs, base_risk, stale_count, total_datasets)
        sector_forecasts = self._compute_sector_forecasts(inputs, base_risk, stale_count, total_datasets)
        propagation = self._propagate_impacts(inputs)
        stability = self._compute_economic_stability(forecasts, sector_forecasts)
        confidence = self._compute_confidence(inputs, stale_count, total_datasets)

        return ScenarioResult(
            name=name,
            description=description,
            inputs=inputs,
            generated_at=datetime.now(),
            forecasts=forecasts,
            sector_forecasts=sector_forecasts,
            propagation=propagation,
            economic_stability=stability,
            overall_confidence=confidence,
        )

    def get_builtin_scenario(self, name: str) -> ScenarioDefinition:
        if name not in BUILTIN_SCENARIOS:
            msg = f"Unknown scenario: {name}. Available: {list(BUILTIN_SCENARIOS.keys())}"
            raise ValueError(msg)
        return BUILTIN_SCENARIOS[name]

    def list_builtin_scenarios(self) -> list[str]:
        return list(BUILTIN_SCENARIOS.keys())

    def compare_scenarios(
        self,
        baseline: ScenarioResult,
        alternative: ScenarioResult,
    ) -> ScenarioComparison:
        macro_delta = alternative.forecasts[0].macro_risk_score - baseline.forecasts[0].macro_risk_score

        stability_order = {"Stable": 0, "Strained": 1, "Unstable": 2, "Critical": 3}
        base_stab = stability_order.get(baseline.economic_stability, 0)
        alt_stab = stability_order.get(alternative.economic_stability, 0)
        stab_delta = alt_stab - base_stab

        stability_change = "Worsening" if stab_delta > 0 else "Improving" if stab_delta < 0 else "Stable"

        winners = []
        losers = []
        for sf_a in alternative.sector_forecasts:
            sf_b = next((s for s in baseline.sector_forecasts if s.sector_name == sf_a.sector_name), None)
            if sf_b is None:
                continue
            if sf_a.delta < sf_b.delta:
                winners.append(sf_a.sector_name)
            elif sf_a.delta > sf_b.delta:
                losers.append(sf_a.sector_name)

        confidence_delta = alternative.overall_confidence - baseline.overall_confidence

        differences = self._generate_key_differences(baseline, alternative)

        return ScenarioComparison(
            baseline=baseline,
            alternative=alternative,
            macro_score_delta=macro_delta,
            stability_change=stability_change,
            sector_winners=winners,
            sector_losers=losers,
            confidence_delta=confidence_delta,
            key_differences=differences,
        )

    def generate_recommendations(
        self,
        result: ScenarioResult,
    ) -> list[Recommendation]:
        recs: list[Recommendation] = []
        oil = result.inputs.oil_price
        inr = result.inputs.usd_inr
        inflation_val = result.inputs.inflation
        fii = result.inputs.fii_flow
        disruption = result.inputs.shipping_disruption
        supply_chain = result.inputs.supply_chain_severity

        govt_recs = self._generate_govt_recommendations(oil, inflation_val, fii, disruption, supply_chain)
        recs.extend(govt_recs)

        biz_recs = self._generate_business_recommendations(oil, inr, inflation_val, disruption, supply_chain)
        recs.extend(biz_recs)

        investor_recs = self._generate_investor_recommendations(result)
        recs.extend(investor_recs)

        sc_recs = self._generate_supply_chain_recommendations(disruption, supply_chain, result)
        recs.extend(sc_recs)

        import_recs = self._generate_importer_recommendations(inr, oil, supply_chain)
        recs.extend(import_recs)

        export_recs = self._generate_exporter_recommendations(inr, result)
        recs.extend(export_recs)

        return recs

    def _compute_macro_risk(self, inputs: ScenarioInput, stale_count: int = 0) -> RiskAssessment:
        oil_score = 0
        if inputs.oil_price > 120:
            oil_score = 90
        elif inputs.oil_price > 100:
            oil_score = 75
        elif inputs.oil_price > 85:
            oil_score = 55
        elif inputs.oil_price > 70:
            oil_score = 35
        else:
            oil_score = 15

        inr_score = 0
        if inputs.usd_inr > 100:
            inr_score = 90
        elif inputs.usd_inr > 90:
            inr_score = 70
        elif inputs.usd_inr > 85:
            inr_score = 50
        elif inputs.usd_inr > 82:
            inr_score = 30
        else:
            inr_score = 15

        cpi_score = 0
        if inputs.inflation > 10:
            cpi_score = 85
        elif inputs.inflation > 6:
            cpi_score = 65
        elif inputs.inflation > 4:
            cpi_score = 45
        else:
            cpi_score = 20

        fii_score = 30
        if inputs.fii_flow < -4000:
            fii_score = 90
        elif inputs.fii_flow < -2000:
            fii_score = 70
        elif inputs.fii_flow < -1000:
            fii_score = 55
        elif inputs.fii_flow < 0:
            fii_score = 40
        else:
            fii_score = 20

        overall = int(oil_score * 0.30 + inr_score * 0.25 + cpi_score * 0.20 + fii_score * 0.15)
        data_quality_risk = min(80, stale_count * 20)

        level = RiskLevel.LOW
        if overall >= 80:
            level = RiskLevel.CRITICAL
        elif overall >= 60:
            level = RiskLevel.SEVERE
        elif overall >= 40:
            level = RiskLevel.HIGH
        elif overall >= 20:
            level = RiskLevel.MODERATE

        return RiskAssessment(
            overall_score=overall,
            oil_risk=oil_score,
            currency_risk=inr_score,
            inflation_risk=cpi_score,
            fii_risk=fii_score,
            data_quality_risk=data_quality_risk,
            level=level,
        )

    def _compute_horizon_multipliers(self, inputs: ScenarioInput) -> dict[TimeHorizon, dict[str, float]]:
        is_worsening = (
            inputs.oil_price > 100
            or inputs.usd_inr > 90
            or inputs.inflation > 6
            or inputs.fii_flow < -2000
        )
        is_recovery = (
            inputs.oil_price < 80
            and inputs.usd_inr < 84
            and inputs.inflation < 4
            and inputs.fii_flow > 0
        )
        war_long = inputs.war_duration_days > 365

        return {
            TimeHorizon.DAYS_30: {
                "oil": 0.6 if is_recovery else (0.9 if is_worsening else 0.7),
                "currency": 0.5 if is_recovery else (0.85 if is_worsening else 0.65),
                "inflation": 0.3 if is_recovery else (0.6 if is_worsening else 0.45),
                "fii": 0.7 if is_recovery else (0.9 if is_worsening else 0.8),
                "stability": 0.8 if is_recovery else (0.85 if is_worsening else 0.75),
            },
            TimeHorizon.DAYS_90: {
                "oil": 0.4 if is_recovery else (0.95 if is_worsening else 0.8),
                "currency": 0.35 if is_recovery else (0.9 if is_worsening else 0.7),
                "inflation": 0.5 if is_recovery else (0.85 if is_worsening else 0.7),
                "fii": 0.5 if is_recovery else (0.85 if is_worsening else 0.7),
                "stability": 0.6 if is_recovery else (0.7 if is_worsening else 0.65),
            },
            TimeHorizon.DAYS_180: {
                "oil": 0.3 if is_recovery else (0.9 if war_long else 0.7),
                "currency": 0.25 if is_recovery else (0.85 if war_long else 0.65),
                "inflation": 0.6 if is_recovery else (0.9 if war_long else 0.8),
                "fii": 0.35 if is_recovery else (0.8 if war_long else 0.6),
                "stability": 0.5 if is_recovery else (0.5 if war_long else 0.55),
            },
            TimeHorizon.MONTHS_12: {
                "oil": 0.2 if is_recovery else (0.8 if war_long else 0.5),
                "currency": 0.15 if is_recovery else (0.75 if war_long else 0.45),
                "inflation": 0.7 if is_recovery else (0.95 if war_long else 0.85),
                "fii": 0.2 if is_recovery else (0.7 if war_long else 0.4),
                "stability": 0.4 if is_recovery else (0.35 if war_long else 0.5),
            },
        }

    def _compute_forecasts(
        self,
        inputs: ScenarioInput,
        base_risk: RiskAssessment,
        stale_count: int,
        total_datasets: int,
    ) -> list[ForecastPoint]:
        scenario_risk = self._compute_macro_risk(inputs, stale_count)
        multipliers = self._compute_horizon_multipliers(inputs)
        now = datetime.now()

        forecasts = []
        horizon_order = [TimeHorizon.DAYS_30, TimeHorizon.DAYS_90, TimeHorizon.DAYS_180, TimeHorizon.MONTHS_12]
        horizon_days = {TimeHorizon.DAYS_30: 30, TimeHorizon.DAYS_90: 90, TimeHorizon.DAYS_180: 180, TimeHorizon.MONTHS_12: 365}

        for i, horizon in enumerate(horizon_order):
            mods = multipliers[horizon]
            proj_date = now + timedelta(days=horizon_days[horizon])

            oil = int(scenario_risk.oil_risk * mods["oil"])
            currency = int(scenario_risk.currency_risk * mods["currency"])
            inflation = int(scenario_risk.inflation_risk * mods["inflation"])
            fii = int(scenario_risk.fii_risk * mods["fii"])
            macro = int(oil * 0.30 + currency * 0.25 + inflation * 0.20 + fii * 0.15)

            is_obs = i == 0

            stability_mul = mods["stability"]
            stability_score = int(max(0, min(100, 100 - (macro * stability_mul))))

            avg_exposure = min(100, macro * 0.6)
            high_sectors = sum(1 for p in SECTOR_PROFILES.values()
                               if (macro * 0.01 * p.oil_sensitivity * 40 + 60 * p.import_exposure) > 50)

            forecasts.append(ForecastPoint(
                horizon=horizon,
                projection_date=proj_date,
                macro_risk_score=macro,
                oil_risk=oil,
                currency_risk=currency,
                inflation_risk=inflation,
                fii_risk=fii,
                economic_stability_score=stability_score,
                avg_sector_exposure=round(avg_exposure, 1),
                high_risk_sector_count=high_sectors,
                is_observed=is_obs,
            ))

        return forecasts

    def _compute_sector_forecasts(
        self,
        inputs: ScenarioInput,
        base_risk: RiskAssessment,
        stale_count: int,
        total_datasets: int,
    ) -> list[SectorForecast]:
        scenario_risk = self._compute_macro_risk(inputs, stale_count)
        sector_forecasts: list[SectorForecast] = []

        for name, profile in SECTOR_PROFILES.items():
            baseline = self._sector_engine.compute_sector(name, profile, base_risk, stale_count, total_datasets)
            simulated = self._sector_engine.compute_sector(name, profile, scenario_risk, stale_count, total_datasets)

            delta = simulated.overall_score - baseline.overall_score
            direction_change = simulated.direction != baseline.direction
            risk_level_change = simulated.exposure != baseline.exposure

            sector_forecasts.append(SectorForecast(
                sector_name=name,
                baseline_score=baseline.overall_score,
                simulated_score=simulated.overall_score,
                delta=delta,
                direction_change=direction_change,
                risk_level_change=risk_level_change,
            ))

        return sector_forecasts

    def _propagate_impacts(self, inputs: ScenarioInput) -> ImpactPropagationResult:
        chains: list[ImpactPropagationNode] = []
        visited: set[tuple[str, str]] = set()

        root_sectors = []
        if inputs.oil_price > 90:
            root_sectors.extend(["Oil & Gas", "Energy"])
        if inputs.shipping_disruption > 0.3:
            if "Logistics & Shipping" not in root_sectors:
                root_sectors.append("Logistics & Shipping")
        if inputs.supply_chain_severity > 0.3:
            for s in ["Manufacturing", "Chemicals"]:
                if s not in root_sectors:
                    root_sectors.append(s)
        root_sectors = root_sectors[:5] or ["Oil & Gas", "Logistics & Shipping"]

        for root in root_sectors:
            self._propagate_from_root(root, inputs, chains, visited, depth=0, path=None)

        chains.sort(key=lambda c: c.propagated_score, reverse=True)
        max_depth = max((c.depth for c in chains), default=0)

        return ImpactPropagationResult(
            chains=chains,
            max_depth_reached=max_depth,
            total_propagations=len(chains),
        )

    def _propagate_from_root(
        self,
        current: str,
        inputs: ScenarioInput,
        chains: list[ImpactPropagationNode],
        visited: set[tuple[str, str]],
        depth: int,
        path: list[str] | None,
        max_depth: int = 5,
    ):
        if path is None:
            path = []
        if depth >= max_depth:
            return
        if current in path:
            return

        new_path = path + [current]

        for dep in ECONOMIC_DEPENDENCIES:
            if dep.source != current:
                continue
            edge = (dep.source, dep.target)
            if edge in visited:
                continue
            visited.add(edge)

            base_strength = dep.strength
            if dep.dependency_type.value == "indirect":
                base_strength *= 0.6
            if dep.dependency_type.value == "feedback":
                base_strength *= 0.3

            disruption_factor = max(inputs.shipping_disruption, inputs.supply_chain_severity)
            propagation = base_strength * 100 * disruption_factor
            propagation = max(0, min(100, propagation))

            chains.append(ImpactPropagationNode(
                source=dep.source,
                target=dep.target,
                propagated_score=round(propagation, 1),
                path=new_path + [dep.target],
                depth=depth + 1,
                strength=dep.strength,
                description=dep.description,
            ))

            self._propagate_from_root(dep.target, inputs, chains, visited, depth + 1, new_path, max_depth)

    def _compute_economic_stability(
        self,
        forecasts: list[ForecastPoint],
        sector_forecasts: list[SectorForecast],
    ) -> str:
        if not forecasts:
            return "Unknown"
        latest = forecasts[0]
        if latest.macro_risk_score >= 75:
            return "Critical"
        if latest.macro_risk_score >= 55:
            return "Unstable"
        if latest.macro_risk_score >= 35:
            return "Strained"

        if sector_forecasts:
            high_risk = sum(1 for s in sector_forecasts if s.simulated_score >= 50)
            if high_risk > len(sector_forecasts) * 0.5:
                return "Strained"
        return "Stable"

    def _compute_confidence(
        self,
        inputs: ScenarioInput,
        stale_count: int,
        total_datasets: int,
    ) -> int:
        base = 85
        data_penalty = (stale_count / max(total_datasets, 1)) * 30
        scenario_penalty = 0
        if inputs.war_duration_days > 365:
            scenario_penalty += 10
        if inputs.oil_price > 120 or inputs.oil_price < 60:
            scenario_penalty += 5
        if inputs.usd_inr > 95:
            scenario_penalty += 5
        if inputs.shipping_disruption > 0.8:
            scenario_penalty += 5
        if inputs.supply_chain_severity > 0.8:
            scenario_penalty += 5
        return max(10, int(base - data_penalty - scenario_penalty))

    def _generate_key_differences(
        self,
        baseline: ScenarioResult,
        alternative: ScenarioResult,
    ) -> list[str]:
        diffs = []
        b0 = baseline.forecasts[0] if baseline.forecasts else None
        a0 = alternative.forecasts[0] if alternative.forecasts else None
        if b0 and a0:
            if a0.macro_risk_score > b0.macro_risk_score + 10:
                diffs.append(f"Macro risk score is {a0.macro_risk_score - b0.macro_risk_score} points higher")
            elif a0.macro_risk_score < b0.macro_risk_score - 10:
                diffs.append(f"Macro risk score is {b0.macro_risk_score - a0.macro_risk_score} points lower")

            if a0.economic_stability_score < b0.economic_stability_score - 15:
                diffs.append("Economic stability deteriorates significantly")
            elif a0.economic_stability_score > b0.economic_stability_score + 15:
                diffs.append("Economic stability improves significantly")

        alt_horizon_map = {f.horizon: f for f in alternative.forecasts}
        base_horizon_map = {f.horizon: f for f in baseline.forecasts}
        for horizon in TimeHorizon:
            af = alt_horizon_map.get(horizon)
            bf = base_horizon_map.get(horizon)
            if af and bf and af.macro_risk_score != bf.macro_risk_score:
                diffs.append(
                    f"At {horizon.value}: risk diverges by {af.macro_risk_score - bf.macro_risk_score:+,d} points"
                )

        win_count = len([s for s in alternative.sector_forecasts if s.delta < 0])
        lose_count = len([s for s in alternative.sector_forecasts if s.delta > 0])
        if lose_count > win_count:
            diffs.append(f"{lose_count - win_count} more sectors worsen compared to baseline")
        elif win_count > lose_count:
            diffs.append(f"{win_count - lose_count} more sectors improve compared to baseline")

        return diffs[:8]

    def _generate_govt_recommendations(
        self,
        oil: float,
        inflation_val: float,
        fii: float,
        disruption: float,
        supply_chain: float,
    ) -> list[Recommendation]:
        recs = []
        if oil > 100:
            recs.append(Recommendation(
                audience=RecommendationAudience.GOVERNMENT,
                title="Release Strategic Petroleum Reserves",
                message=f"With Brent at ${oil:.0f}/bbl, coordinated SPR release can moderate price spikes and signal market intervention.",
                priority="High",
                rationale="India holds ~26MMT strategic reserves (~9 days cover). Partial release during $100+ oil provides 2-3% price moderation.",
                sector_focus="Energy, Oil & Gas",
            ))
            recs.append(Recommendation(
                audience=RecommendationAudience.GOVERNMENT,
                title="Implement Fuel Tax Reduction",
                message="Temporary excise duty cut on petrol/diesel reduces pass-through inflation pressure.",
                priority="Medium",
                rationale="Previous cuts (Nov 2021, May 2022) demonstrated 5-8% retail price reduction within 30 days of implementation.",
                sector_focus="FMCG, Logistics",
            ))
        if inflation_val > 6:
            recs.append(Recommendation(
                audience=RecommendationAudience.GOVERNMENT,
                title="Monetary Policy Tightening Signal",
                message=f"Inflation at {inflation_val:.1f}% warrants measured RBI rate response to anchor expectations.",
                priority="High",
                rationale="Real rates have been negative since Q4 2025. A 25-50bp repo rate increase signals commitment to 4% target.",
                sector_focus="Banking & Financial Services",
            ))
        if fii < -2000:
            recs.append(Recommendation(
                audience=RecommendationAudience.GOVERNMENT,
                title="Enhance Capital Flow Management",
                message="Consider FPI investment limit relaxations and accelerated reform signaling to stem outflows.",
                priority="Medium",
                rationale="Capital account management tools (FPI limits, bond market access) can reduce outflow velocity by 20-30%.",
                sector_focus="Banking & Financial Services",
            ))
        if disruption > 0.5 or supply_chain > 0.5:
            recs.append(Recommendation(
                audience=RecommendationAudience.GOVERNMENT,
                title="Activate National Supply Chain Task Force",
                message="Coordinate alternate trade routes, port prioritization, and essential goods corridor management.",
                priority="High",
                rationale="INSTC and Chabahar port provide 40% cost reduction vs Hormuz route. Task force can accelerate utilization by 60 days.",
                sector_focus="Logistics & Shipping, Manufacturing",
            ))
        return recs

    def _generate_business_recommendations(
        self,
        oil: float,
        inr: float,
        inflation_val: float,
        disruption: float,
        supply_chain: float,
    ) -> list[Recommendation]:
        recs = []
        if oil > 95:
            recs.append(Recommendation(
                audience=RecommendationAudience.BUSINESSES,
                title="Implement Fuel Cost Hedging",
                message=f"Oil at ${oil:.0f}/bbl increases input costs across manufacturing. Lock in forward contracts for 60-80% of projected fuel needs.",
                priority="High",
                rationale="Aviation, logistics, and manufacturing could see 8-15% margin compression without hedging at current levels.",
                sector_focus="Aviation, Logistics & Shipping, Manufacturing",
            ))
        if inr > 87:
            recs.append(Recommendation(
                audience=RecommendationAudience.BUSINESSES,
                title="Diversify Currency Exposure",
                message=f"INR at {inr:.1f} increases import costs. Accelerate local sourcing and invoice export contracts in stronger currencies.",
                priority="Medium",
                rationale="Import-dependent sectors face 3-7% cost increase per 5% INR depreciation. Local sourcing reduces exposure by 40-60%.",
                sector_focus="Manufacturing, Chemicals",
            ))
        if inflation_val > 5:
            recs.append(Recommendation(
                audience=RecommendationAudience.BUSINESSES,
                title="Review Pricing Strategy",
                message="Inflationary environment supports measured price increases. Review elasticity and adjust before margin compression.",
                priority="Medium",
                rationale="Companies with pricing power can pass through 60-80% of input cost increases within 2 quarters.",
                sector_focus="FMCG, Retail, Consumer Goods",
            ))
        if disruption > 0.4:
            recs.append(Recommendation(
                audience=RecommendationAudience.BUSINESSES,
                title="Build Buffer Inventory",
                message=f"Shipping disruption at {disruption:.0%} severity. Increase safety stock to 60-90 days for critical inputs.",
                priority="High",
                rationale="JIT inventory models fail during sustained disruptions. Each week of buffer inventory costs 0.5-1% of inventory value in carrying cost.",
                sector_focus="Manufacturing, Automotive, FMCG",
            ))
        return recs

    def _generate_investor_recommendations(self, result: ScenarioResult) -> list[Recommendation]:
        recs = []
        high_risk_sectors = [s for s in result.sector_forecasts if s.simulated_score >= 50]
        improving_sectors = [s for s in result.sector_forecasts if s.delta < -5]
        worsening_sectors = [s for s in result.sector_forecasts if s.delta > 5]

        if improving_sectors:
            names = ", ".join(s.sector_name for s in improving_sectors[:5])
            recs.append(Recommendation(
                audience=RecommendationAudience.INVESTORS,
                title="Defensive Rotation Opportunity",
                message=f"Sectors showing improvement: {names}. Consider increasing allocation to resilient sectors.",
                priority="Medium",
                rationale="Risk-adjusted returns favor sectors with improving or stable outlooks during prolonged crises. Historical 12-18 month outperformance of 8-15%.",
                sector_focus="",
            ))
        if worsening_sectors:
            names = ", ".join(s.sector_name for s in worsening_sectors[:5])
            recs.append(Recommendation(
                audience=RecommendationAudience.INVESTORS,
                title="Reduce Exposure to Vulnerable Sectors",
                message=f"Sectors with worsening outlook: {names}. Consider reducing allocation or hedging exposure.",
                priority="High",
                rationale="Sectors with 10+ point score increases face 15-25% potential downside over 90 days based on historical crisis analogs.",
                sector_focus="",
            ))
        if high_risk_sectors:
            names = ", ".join(s.sector_name for s in high_risk_sectors[:3])
            recs.append(Recommendation(
                audience=RecommendationAudience.INVESTORS,
                title="Hedging Strategy for High-Risk Sectors",
                message=f"{len(high_risk_sectors)} sectors score 50+. Consider protective puts or sector-neutral strategies for {names}.",
                priority="Medium",
                rationale="Options implied volatility typically rises 40-80% during geopolitical crises. Premium cost offsets 30-50% of downside protection.",
                sector_focus="",
            ))
        if result.overall_confidence < 40:
            recs.append(Recommendation(
                audience=RecommendationAudience.INVESTORS,
                title="Maintain Cash Reserves",
                message=f"Scenario confidence is low ({result.overall_confidence}%). Maintain elevated cash positions until scenario clarity improves.",
                priority="Medium",
                rationale="Low-confidence scenarios have 40% wider error margins. Cash provides optionality for deployment when direction clarifies.",
                sector_focus="",
            ))
        return recs

    def _generate_supply_chain_recommendations(
        self,
        disruption: float,
        supply_chain: float,
        result: ScenarioResult,
    ) -> list[Recommendation]:
        recs = []
        if disruption > 0.3:
            recs.append(Recommendation(
                audience=RecommendationAudience.SUPPLY_CHAIN,
                title="Activate Alternate Route Protocols",
                message=f"Shipping disruption at {disruption:.0%}. Activate pre-agreed alternate routing via INSTC, Chabahar, and air freight emergency corridors.",
                priority="High",
                rationale="Alternate routes add 7-14 days transit time but maintain 70-90% cargo flow. Every day of disruption costs ~$50M in Indian trade.",
                sector_focus="Logistics & Shipping",
            ))
        if supply_chain > 0.3:
            recs.append(Recommendation(
                audience=RecommendationAudience.SUPPLY_CHAIN,
                title="Multi-Source Critical Inputs",
                message=f"Supply chain severity at {supply_chain:.0%}. Accelerate supplier diversification for top 20% of components by value.",
                priority="High",
                rationale="Single-source dependencies create 60% of disruption risk. Each additional supplier reduces lead time variance by 25-35%.",
                sector_focus="Manufacturing, Automotive, Chemicals",
            ))
        if disruption > 0.5 and supply_chain > 0.5:
            recs.append(Recommendation(
                audience=RecommendationAudience.SUPPLY_CHAIN,
                title="Implement War Room Operations",
                message="Both disruption and severity at critical levels. Establish 24/7 supply chain command center with daily decision cycles.",
                priority="Critical",
                rationale="During Suez Canal blockage (2021), companies with war room operations recovered 3x faster than those without, limiting revenue loss to 5-8%.",
                sector_focus="",
            ))
        return recs

    def _generate_importer_recommendations(
        self,
        inr: float,
        oil: float,
        supply_chain: float,
    ) -> list[Recommendation]:
        recs = []
        if inr > 87:
            recs.append(Recommendation(
                audience=RecommendationAudience.IMPORTERS,
                title="Prepay Import Contracts in INR",
                message=f"INR weakness at {inr:.1f}/USD. Negotiate INR-denominated contracts or prepay to lock in current rates.",
                priority="High",
                rationale="Each 1% further INR depreciation adds ~₹0.7 trillion to India's import bill annually. Forward cover for 6 months costs 3-5% premium.",
                sector_focus="Oil & Gas, Chemicals, Manufacturing",
            ))
        if oil > 95 and supply_chain > 0.4:
            recs.append(Recommendation(
                audience=RecommendationAudience.IMPORTERS,
                title="Accelerate Critical Inventory Imports",
                message="Front-load essential imports before supply chains tighten further. Prioritize inputs with no domestic substitutes.",
                priority="High",
                rationale="Historical disruption patterns show 4-8 week window before full impact materializes. Early movers secure 15-25% cost advantage.",
                sector_focus="Chemicals, Manufacturing",
            ))
        return recs

    def _generate_exporter_recommendations(
        self,
        inr: float,
        result: ScenarioResult,
    ) -> list[Recommendation]:
        recs = []
        if inr > 85:
            recs.append(Recommendation(
                audience=RecommendationAudience.EXPORTERS,
                title="Leverage INR Depreciation for Pricing",
                message=f"INR at {inr:.1f} improves export competitiveness. Consider strategic pricing adjustments to gain market share.",
                priority="Medium",
                rationale="Each 5% INR depreciation improves export margins by 3-4%. IT and pharma sectors benefit most ($0.5B+ potential upside per % depreciation).",
                sector_focus="Information Technology, Pharmaceuticals",
            ))

        export_sectors = [s for s in result.sector_forecasts if s.sector_name in ("Information Technology", "Pharmaceuticals")]
        if export_sectors:
            best = max(export_sectors, key=lambda s: s.delta)
            if best.delta < 0:
                recs.append(Recommendation(
                    audience=RecommendationAudience.EXPORTERS,
                    title=f"Expand Export Capacity in {best.sector_name}",
                    message=f"Sector outlook improves by {-best.delta} points. Consider capacity expansion to capture export demand.",
                    priority="Medium",
                    rationale="Export-oriented sectors with improving scores historically outperform by 12-18% during currency depreciation cycles.",
                    sector_focus=best.sector_name,
                ))
        return recs
