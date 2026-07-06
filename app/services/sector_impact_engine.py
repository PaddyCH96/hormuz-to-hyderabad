"""
Sector Impact Engine — Pure calculation engine for sector risk scoring.

This engine takes macro context and sector sensitivity profiles and
produces deterministic scores. No page-specific logic. All scoring
rules are documented in ECONOMIC_INTELLIGENCE_REVIEW.md.

Scores are computed as a weighted combination of:
  - Macro baseline (40%): oil, currency, inflation, FII contributions
  - Sector-specific factors (60%): import/export/domestic exposure
  - Confidence derived from data freshness
"""

from app.models.analytics import RiskAssessment
from app.models.sector import (
    DependencyType,
    EconomicDependency,
    ExpectedDirection,
    ExposureLevel,
    SectorImpact,
    SectorSensitivity,
)

# ── Sector Sensitivity Profiles ─────────────────────────────────────
# Each sector defines how it responds to macro changes.
# These are configurable data, not hardcoded outcomes.
# oil_direction: +1 = benefits from oil rise, -1 = hurt by oil rise
# currency_direction: +1 = benefits from INR depreciation, -1 = hurt

SECTOR_PROFILES: dict[str, SectorSensitivity] = {
    "Information Technology": SectorSensitivity(
        oil_sensitivity=0.2, currency_sensitivity=0.9, inflation_sensitivity=0.3, fii_sensitivity=0.5,
        oil_direction=-1, currency_direction=1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.2, export_orientation=0.8, domestic_demand_exposure=0.3,
    ),
    "Banking & Financial Services": SectorSensitivity(
        oil_sensitivity=0.3, currency_sensitivity=0.4, inflation_sensitivity=0.6, fii_sensitivity=0.8,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.1, export_orientation=0.1, domestic_demand_exposure=0.7,
    ),
    "Energy": SectorSensitivity(
        oil_sensitivity=1.0, currency_sensitivity=0.3, inflation_sensitivity=0.2, fii_sensitivity=0.3,
        oil_direction=1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.2, export_orientation=0.1, domestic_demand_exposure=0.8,
    ),
    "Oil & Gas": SectorSensitivity(
        oil_sensitivity=1.0, currency_sensitivity=0.2, inflation_sensitivity=0.2, fii_sensitivity=0.2,
        oil_direction=1, currency_direction=1, inflation_direction=1, fii_direction=-1,
        import_exposure=0.3, export_orientation=0.3, domestic_demand_exposure=0.7,
    ),
    "Aviation": SectorSensitivity(
        oil_sensitivity=1.0, currency_sensitivity=0.6, inflation_sensitivity=0.4, fii_sensitivity=0.2,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.5, export_orientation=0.1, domestic_demand_exposure=0.6,
    ),
    "Logistics & Shipping": SectorSensitivity(
        oil_sensitivity=0.9, currency_sensitivity=0.5, inflation_sensitivity=0.3, fii_sensitivity=0.2,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.4, export_orientation=0.3, domestic_demand_exposure=0.6,
    ),
    "Manufacturing": SectorSensitivity(
        oil_sensitivity=0.5, currency_sensitivity=0.5, inflation_sensitivity=0.5, fii_sensitivity=0.3,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.5, export_orientation=0.4, domestic_demand_exposure=0.5,
    ),
    "Automotive": SectorSensitivity(
        oil_sensitivity=0.6, currency_sensitivity=0.4, inflation_sensitivity=0.6, fii_sensitivity=0.4,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.4, export_orientation=0.3, domestic_demand_exposure=0.6,
    ),
    "Pharmaceuticals": SectorSensitivity(
        oil_sensitivity=0.2, currency_sensitivity=0.6, inflation_sensitivity=0.2, fii_sensitivity=0.2,
        oil_direction=-1, currency_direction=1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.3, export_orientation=0.6, domestic_demand_exposure=0.4,
    ),
    "Healthcare": SectorSensitivity(
        oil_sensitivity=0.2, currency_sensitivity=0.3, inflation_sensitivity=0.3, fii_sensitivity=0.2,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.2, export_orientation=0.1, domestic_demand_exposure=0.8,
    ),
    "FMCG": SectorSensitivity(
        oil_sensitivity=0.3, currency_sensitivity=0.2, inflation_sensitivity=0.7, fii_sensitivity=0.2,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.2, export_orientation=0.1, domestic_demand_exposure=0.9,
    ),
    "Retail": SectorSensitivity(
        oil_sensitivity=0.3, currency_sensitivity=0.3, inflation_sensitivity=0.8, fii_sensitivity=0.3,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.3, export_orientation=0.0, domestic_demand_exposure=1.0,
    ),
    "Infrastructure": SectorSensitivity(
        oil_sensitivity=0.4, currency_sensitivity=0.3, inflation_sensitivity=0.4, fii_sensitivity=0.6,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.3, export_orientation=0.0, domestic_demand_exposure=0.7,
    ),
    "Chemicals": SectorSensitivity(
        oil_sensitivity=0.7, currency_sensitivity=0.4, inflation_sensitivity=0.3, fii_sensitivity=0.2,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.6, export_orientation=0.5, domestic_demand_exposure=0.4,
    ),
    "Metals & Mining": SectorSensitivity(
        oil_sensitivity=0.5, currency_sensitivity=0.3, inflation_sensitivity=0.3, fii_sensitivity=0.3,
        oil_direction=-1, currency_direction=1, inflation_direction=1, fii_direction=-1,
        import_exposure=0.2, export_orientation=0.4, domestic_demand_exposure=0.6,
    ),
    "Real Estate": SectorSensitivity(
        oil_sensitivity=0.2, currency_sensitivity=0.5, inflation_sensitivity=0.6, fii_sensitivity=0.6,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.1, export_orientation=0.0, domestic_demand_exposure=0.8,
    ),
    "Telecom": SectorSensitivity(
        oil_sensitivity=0.3, currency_sensitivity=0.3, inflation_sensitivity=0.3, fii_sensitivity=0.2,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.3, export_orientation=0.2, domestic_demand_exposure=0.7,
    ),
    "Agriculture": SectorSensitivity(
        oil_sensitivity=0.5, currency_sensitivity=0.3, inflation_sensitivity=0.6, fii_sensitivity=0.1,
        oil_direction=-1, currency_direction=-1, inflation_direction=-1, fii_direction=-1,
        import_exposure=0.2, export_orientation=0.2, domestic_demand_exposure=0.8,
    ),
}

# ── Economic Dependency Graph ───────────────────────────────────────
# Each dependency represents a relationship between a source and target.
# Propagation flows from source → target with configurable strength and lag.

ECONOMIC_DEPENDENCIES: list[EconomicDependency] = [
    # Oil → downstream cost chains
    EconomicDependency("Oil & Gas", "Energy", DependencyType.DIRECT, 0.8,
                       "Crude input costs drive energy sector pricing"),
    EconomicDependency("Oil & Gas", "Aviation", DependencyType.DIRECT, 0.9,
                       "ATF fuel costs are the largest operating expense"),
    EconomicDependency("Oil & Gas", "Logistics & Shipping", DependencyType.DIRECT, 0.8,
                       "Fuel costs directly impact transportation margins"),
    EconomicDependency("Oil & Gas", "Chemicals", DependencyType.DIRECT, 0.7,
                       "Petrochemical feedstocks derived from crude"),
    EconomicDependency("Energy", "Manufacturing", DependencyType.INDIRECT, 0.5,
                       "Power costs affect production economics"),
    EconomicDependency("Logistics & Shipping", "Retail", DependencyType.INDIRECT, 0.4,
                       "Transportation costs passed to consumer prices"),
    EconomicDependency("Logistics & Shipping", "FMCG", DependencyType.INDIRECT, 0.4,
                       "Distribution costs affect consumer goods margins"),
    EconomicDependency("Logistics & Shipping", "Agriculture", DependencyType.INDIRECT, 0.3,
                       "Farm input and produce transportation costs"),
    EconomicDependency("Banking & Financial Services", "Real Estate", DependencyType.INDIRECT, 0.5,
                       "Credit availability affects property markets"),
    EconomicDependency("Banking & Financial Services", "Infrastructure", DependencyType.INDIRECT, 0.6,
                       "Project financing depends on banking liquidity"),
    EconomicDependency("Information Technology", "Telecom", DependencyType.INDIRECT, 0.3,
                       "Digital infrastructure spending correlation"),
]


class SectorImpactEngine:
    def compute_sector(
        self,
        sector_name: str,
        profile: SectorSensitivity,
        risk: RiskAssessment,
        stale_count: int,
        total_datasets: int,
    ) -> SectorImpact:
        raw_oil = abs(float(risk.oil_risk) * profile.oil_sensitivity)
        raw_currency = abs(float(risk.currency_risk) * profile.currency_sensitivity)
        raw_inflation = abs(float(risk.inflation_risk) * profile.inflation_sensitivity)
        raw_fii = abs(float(risk.fii_risk) * profile.fii_sensitivity)

        oil_contribution = raw_oil if profile.oil_direction < 0 else -raw_oil
        currency_contribution = raw_currency if profile.currency_direction < 0 else -raw_currency
        inflation_contribution = raw_inflation if profile.inflation_direction < 0 else -raw_inflation
        fii_contribution = raw_fii if profile.fii_direction < 0 else -raw_fii

        macro_raw = raw_oil + raw_currency + raw_inflation + raw_fii
        macro_score = max(0, min(100, macro_raw))

        sector_specific = self._compute_sector_specific_score(profile)
        sector_score = max(0, min(100, sector_specific * 100))

        overall = macro_score * 0.4 + sector_score * 0.6

        exposure = self._classify_exposure(overall)
        direction = self._classify_direction(raw_oil, raw_currency, raw_inflation, raw_fii, profile)
        confidence = self._compute_confidence(stale_count, total_datasets)
        drivers = self._generate_drivers(
            profile, oil_contribution, currency_contribution,
            inflation_contribution, fii_contribution, risk,
        )
        risks = self._generate_risks(sector_name, profile, direction)
        opportunities = self._generate_opportunities(sector_name, profile, direction)
        short_term = self._generate_short_term_outlook(sector_name, direction, overall)
        medium_term = self._generate_medium_term_outlook(sector_name, direction, overall)
        explanation = self._generate_explanation(sector_name, overall, drivers, risk)

        return SectorImpact(
            sector_name=sector_name,
            overall_score=round(overall),
            exposure=exposure,
            direction=direction,
            confidence=confidence,
            oil_contribution=oil_contribution,
            currency_contribution=currency_contribution,
            inflation_contribution=inflation_contribution,
            fii_contribution=fii_contribution,
            sector_specific_contribution=round(sector_score, 1),
            key_drivers=drivers,
            primary_risks=risks,
            positive_opportunities=opportunities,
            short_term_outlook=short_term,
            medium_term_outlook=medium_term,
            explanation=explanation,
        )

    def _compute_sector_specific_score(self, profile: SectorSensitivity) -> float:
        import_risk = profile.import_exposure * 0.5
        export_risk = profile.export_orientation * 0.2
        domestic_risk = profile.domestic_demand_exposure * 0.3
        return min(1.0, import_risk + domestic_risk - export_risk * 0.3)

    def _classify_exposure(self, score: float) -> ExposureLevel:
        if score >= 70:
            return ExposureLevel.CRITICAL
        if score >= 50:
            return ExposureLevel.HIGH
        if score >= 30:
            return ExposureLevel.MODERATE
        return ExposureLevel.LOW

    @staticmethod
    def _classify_direction(
        oil_c: float, currency_c: float, inflation_c: float, fii_c: float,
        profile: SectorSensitivity,
    ) -> ExpectedDirection:
        net = (
            -profile.oil_direction * oil_c
            + -profile.currency_direction * currency_c
            + -profile.inflation_direction * inflation_c
            + -profile.fii_direction * fii_c
        )
        sector_net = (
            profile.import_exposure * -20
            + profile.export_orientation * 20
            - profile.domestic_demand_exposure * 15
        )
        combined = net + sector_net
        if combined > 15:
            return ExpectedDirection.BEARISH
        if combined < -15:
            return ExpectedDirection.BULLISH
        return ExpectedDirection.NEUTRAL

    def _compute_confidence(self, stale_count: int, total_datasets: int) -> int:
        if total_datasets == 0:
            return 0
        stale_ratio = stale_count / total_datasets
        if stale_ratio == 0:
            return 90
        if stale_ratio <= 0.25:
            return 70
        if stale_ratio <= 0.5:
            return 50
        return 30

    def _generate_drivers(
        self,
        profile: SectorSensitivity,
        oil_c: float, currency_c: float, inflation_c: float, fii_c: float,
        risk: RiskAssessment,
    ) -> list[str]:
        drivers = []
        if profile.oil_sensitivity > 0.3:
            if oil_c > 0:
                drivers.append(f"Oil price rise ({risk.oil_risk}/100 risk) supports sector revenues")
            else:
                drivers.append(f"Oil price rise ({risk.oil_risk}/100 risk) increases input costs")
        if profile.currency_sensitivity > 0.3:
            if profile.currency_direction > 0:
                drivers.append(f"INR depreciation ({risk.currency_risk}/100 risk) boosts export competitiveness")
            else:
                drivers.append(f"INR depreciation ({risk.currency_risk}/100 risk) increases import costs")
        if profile.inflation_sensitivity > 0.3:
            drivers.append(f"Inflation trend ({risk.inflation_risk}/100 risk) affects demand and margins")
        if profile.fii_sensitivity > 0.3:
            if risk.fii_risk >= 50:
                drivers.append(f"FII outflows ({risk.fii_risk}/100 risk) tighten sector liquidity")
            else:
                drivers.append(f"Stable FII flows ({risk.fii_risk}/100 risk) support capital availability")
        if profile.export_orientation > 0.5:
            drivers.append(f"High export orientation ({profile.export_orientation:.0%} exposure)")
        if profile.import_exposure > 0.5:
            drivers.append(f"High import dependency ({profile.import_exposure:.0%} exposure)")
        return drivers if drivers else ["Macro conditions stable — no dominant drivers"]

    def _generate_risks(self, sector: str, profile: SectorSensitivity, direction: ExpectedDirection) -> list[str]:
        risks = []
        if profile.oil_sensitivity > 0.5:
            risks.append(f"Sustained oil price elevation erodes margins in {sector}")
        if profile.currency_sensitivity > 0.5 and profile.currency_direction < 0:
            risks.append("Further INR depreciation raises import costs")
        if profile.inflation_sensitivity > 0.5:
            risks.append("Persistent inflation compresses consumer demand")
        if profile.fii_sensitivity > 0.5:
            risks.append("Capital flight risk from sustained FII outflows")
        if profile.import_exposure > 0.4:
            risks.append("Supply chain disruption risk from global trade volatility")
        if direction == ExpectedDirection.BULLISH:
            risks.append("Overvaluation risk if positive sentiment outpaces fundamentals")
        return risks if risks else ["Limited sector-specific risk factors identified"]

    def _generate_opportunities(
        self, sector: str, profile: SectorSensitivity, direction: ExpectedDirection,
    ) -> list[str]:
        opps = []
        if profile.export_orientation > 0.5 and profile.currency_direction > 0:
            opps.append(f"Currency depreciation improves export price competitiveness for {sector}")
        if profile.currency_direction < 0 and profile.import_exposure > 0.3:
            opps.append("Import substitution opportunity as foreign goods become costlier")
        if profile.domestic_demand_exposure > 0.6 and direction != ExpectedDirection.BEARISH:
            opps.append("Large domestic market provides demand buffer against global headwinds")
        if profile.oil_direction > 0:
            opps.append(f"Rising oil prices directly benefit {sector} revenue")
        if profile.inflation_sensitivity > 0.3 and direction != ExpectedDirection.BEARISH:
            opps.append("Pricing power allows margin protection during inflationary periods")
        return opps if opps else ["No significant opportunities identified under current conditions"]

    def _generate_short_term_outlook(self, sector: str, direction: ExpectedDirection, score: float) -> str:
        if direction == ExpectedDirection.BEARISH:
            return (
                f"{sector} faces near-term headwinds from current macro conditions "
                f"(risk score: {round(score)}/100). "
                f"Cost pressures and demand uncertainty are likely to persist in the coming quarter."
            )
        if direction == ExpectedDirection.BULLISH:
            return (
                f"{sector} benefits from favorable macro conditions "
                f"(risk score: {round(score)}/100). "
                f"Revenue growth supported by current economic environment."
            )
        return (
            f"{sector} shows resilience with balanced macro exposure "
            f"(risk score: {round(score)}/100). "
            f"Near-term performance expected to track broader market trends."
        )

    def _generate_medium_term_outlook(self, sector: str, direction: ExpectedDirection, score: float) -> str:
        if direction == ExpectedDirection.BEARISH:
            return (
                f"Medium-term outlook for {sector} depends on macro stabilization. "
                f"Risk mitigation through cost optimization and supply chain diversification "
                f"can reduce exposure if the conflict persists."
            )
        if direction == ExpectedDirection.BULLISH:
            return (
                f"{sector} is well-positioned for medium-term growth if current macro trends continue. "
                f"Capacity expansion and market share gains are plausible opportunities."
            )
        return (
            f"{sector} outlook is cautiously optimistic, with performance tied to "
            f"macroeconomic recovery and resolution of geopolitical uncertainties."
        )

    def _generate_explanation(self, sector: str, score: float, drivers: list[str], risk: RiskAssessment) -> str:
        base = f"{sector} scores {round(score)}/100, reflecting "
        if score >= 60:
            base += "significant exposure to adverse macro conditions. "
        elif score >= 35:
            base += "moderate sensitivity to current economic pressures. "
        else:
            base += "relative resilience given current macro conditions. "
        if drivers:
            base += f"Key factors: {'; '.join(drivers[:3])}. "
        base += (
            f"Composite considers oil ({risk.oil_risk}/100), currency ({risk.currency_risk}/100), "
            f"inflation ({risk.inflation_risk}/100), and FII ({risk.fii_risk}/100) macro risks."
        )
        return base
