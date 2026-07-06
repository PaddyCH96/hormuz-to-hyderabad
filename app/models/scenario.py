from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class TimeHorizon(Enum):
    DAYS_30 = "30 Days"
    DAYS_90 = "90 Days"
    DAYS_180 = "180 Days"
    MONTHS_12 = "12 Months"


class PropagationLevel(Enum):
    DIRECT = "direct"
    INDIRECT = "indirect"
    FULL = "full"


class RecommendationAudience(Enum):
    GOVERNMENT = "Government"
    BUSINESSES = "Businesses"
    INVESTORS = "Investors"
    SUPPLY_CHAIN = "Supply Chain"
    IMPORTERS = "Importers"
    EXPORTERS = "Exporters"
    CONSUMERS = "Consumers"


@dataclass
class ScenarioInput:
    oil_price: float = 85.0
    usd_inr: float = 85.5
    inflation: float = 4.5
    fii_flow: float = -500.0
    war_duration_days: int = 180
    shipping_disruption: float = 0.3
    supply_chain_severity: float = 0.4

    def to_dict(self) -> dict:
        return {
            "oil_price": self.oil_price,
            "usd_inr": self.usd_inr,
            "inflation": self.inflation,
            "fii_flow": self.fii_flow,
            "war_duration_days": self.war_duration_days,
            "shipping_disruption": self.shipping_disruption,
            "supply_chain_severity": self.supply_chain_severity,
        }


@dataclass
class ScenarioDefinition:
    name: str
    description: str
    assumptions: list[str]
    inputs: ScenarioInput
    confidence: int
    rationale: str


@dataclass
class ForecastPoint:
    horizon: TimeHorizon
    projection_date: datetime
    macro_risk_score: int
    oil_risk: int
    currency_risk: int
    inflation_risk: int
    fii_risk: int
    economic_stability_score: int
    avg_sector_exposure: float
    high_risk_sector_count: int
    is_observed: bool = False


@dataclass
class ImpactPropagationNode:
    source: str
    target: str
    propagated_score: float
    path: list[str]
    depth: int
    strength: float
    description: str


@dataclass
class ImpactPropagationResult:
    chains: list[ImpactPropagationNode]
    max_depth_reached: int
    total_propagations: int


@dataclass
class SectorForecast:
    sector_name: str
    baseline_score: int
    simulated_score: int
    delta: int
    direction_change: bool
    risk_level_change: bool


@dataclass
class ScenarioResult:
    name: str
    description: str
    inputs: ScenarioInput
    generated_at: datetime
    forecasts: list[ForecastPoint]
    sector_forecasts: list[SectorForecast]
    propagation: ImpactPropagationResult
    economic_stability: str
    overall_confidence: int


@dataclass
class ScenarioComparison:
    baseline: ScenarioResult
    alternative: ScenarioResult
    macro_score_delta: int
    stability_change: str
    sector_winners: list[str]
    sector_losers: list[str]
    confidence_delta: int
    key_differences: list[str]


@dataclass
class Recommendation:
    audience: RecommendationAudience
    title: str
    message: str
    priority: str
    rationale: str
    sector_focus: str = ""

    def to_dict(self) -> dict:
        return {
            "audience": self.audience.value,
            "title": self.title,
            "message": self.message,
            "priority": self.priority,
            "rationale": self.rationale,
            "sector_focus": self.sector_focus,
        }


BUILTIN_SCENARIOS: dict[str, ScenarioDefinition] = {
    "Baseline": ScenarioDefinition(
        name="Baseline",
        description="Current trajectory — assumes no major escalation or de-escalation. War continues with existing intensity, sanctions remain in place.",
        assumptions=[
            "Oil remains elevated at $85-90/bbl",
            "INR trades in 85-87 range",
            "Inflation persists at 4-5%",
            "Moderate FII outflows continue",
            "Shipping disruption at current levels",
            "Supply chain remains strained but functional",
        ],
        inputs=ScenarioInput(),
        confidence=85,
        rationale="Based on current observable trends with conservative extrapolation. No policy change assumed.",
    ),
    "Escalation": ScenarioDefinition(
        name="Escalation",
        description="Conflict intensifies — broader blockade, missile strikes on shipping, and potential regional involvement.",
        assumptions=[
            "Oil spikes to $105-120/bbl",
            "INR breaches 90 against USD",
            "Inflation rises to 6-8%",
            "Sharp FII outflows exceed ₹3,000Cr/day",
            "Shipping disruption increases 2x",
            "Supply chain severity reaches critical levels",
        ],
        inputs=ScenarioInput(
            oil_price=110.0,
            usd_inr=92.0,
            inflation=7.0,
            fii_flow=-3000.0,
            war_duration_days=365,
            shipping_disruption=0.7,
            supply_chain_severity=0.8,
        ),
        confidence=60,
        rationale="Historical escalation patterns in Middle East conflicts suggest 30-40% oil spikes and capital flight to safe havens.",
    ),
    "Worst Case": ScenarioDefinition(
        name="Worst Case",
        description="Full regional conflict — Hormuz fully blocked, global oil supply crisis, India faces severe economic stress.",
        assumptions=[
            "Oil exceeds $130/bbl (previous all-time highs adjusted for inflation)",
            "INR crashes past 100 against USD",
            "Inflation spikes to 10%+",
            "Complete FII exodus",
            "Shipping effectively halted through Hormuz",
            "Supply chains severely disrupted across all sectors",
        ],
        inputs=ScenarioInput(
            oil_price=140.0,
            usd_inr=105.0,
            inflation=12.0,
            fii_flow=-5000.0,
            war_duration_days=540,
            shipping_disruption=0.95,
            supply_chain_severity=0.95,
        ),
        confidence=30,
        rationale="Extreme but plausible tail risk. 1973 oil crisis and 1990 Gulf War provide historical analogs for worst-case pricing.",
    ),
    "Rapid Recovery": ScenarioDefinition(
        name="Rapid Recovery",
        description="Ceasefire reached within 60 days. Hormuz reopens. Diplomatic resolution restores normal trade flows.",
        assumptions=[
            "Oil retreats to $75-80/bbl",
            "INR strengthens to 82-83",
            "Inflation moderates to 3-4%",
            "FII flows turn positive within 90 days",
            "Shipping disruption resolved within 30 days",
            "Supply chains normalize within 60 days",
        ],
        inputs=ScenarioInput(
            oil_price=78.0,
            usd_inr=82.5,
            inflation=3.5,
            fii_flow=1000.0,
            war_duration_days=60,
            shipping_disruption=0.1,
            supply_chain_severity=0.15,
        ),
        confidence=40,
        rationale="Diplomatic precedent exists (2019 Hormuz tensions de-escalated). Market relief would be swift but confidence recovery takes longer.",
    ),
    "Supply Chain Recovery": ScenarioDefinition(
        name="Supply Chain Recovery",
        description="Conflict continues but alternate trade routes and supply chain adaptations significantly reduce economic impact.",
        assumptions=[
            "Oil remains elevated at $90-95/bbl",
            "INR stabilizes at 86-88",
            "Inflation holds at 4-5%",
            "FII outflows moderate",
            "Alternate shipping routes reduce disruption by 60%",
            "Supply chain adaptations restore 70% of normal capacity",
        ],
        inputs=ScenarioInput(
            oil_price=92.0,
            usd_inr=87.0,
            inflation=4.5,
            fii_flow=-800.0,
            war_duration_days=270,
            shipping_disruption=0.2,
            supply_chain_severity=0.25,
        ),
        confidence=55,
        rationale="India has invested in alternate trade corridors (INSTC, Chabahar). Historical adaptation during prolonged disruptions supports moderate recovery.",
    ),
    "Global Recession": ScenarioDefinition(
        name="Global Recession",
        description="Conflict triggers global economic downturn. Demand destruction lowers oil prices but exports collapse and risk aversion spikes.",
        assumptions=[
            "Oil falls to $60-70/bbl due to demand destruction",
            "INR weakens past 95 as global risk-off",
            "Inflation initially spikes then moderates",
            "Extreme FII outflows to safe havens",
            "Export demand collapses 30%+",
            "Global trade volumes shrink significantly",
        ],
        inputs=ScenarioInput(
            oil_price=65.0,
            usd_inr=97.0,
            inflation=6.0,
            fii_flow=-4000.0,
            war_duration_days=450,
            shipping_disruption=0.5,
            supply_chain_severity=0.7,
        ),
        confidence=35,
        rationale="2008 GFC and COVID-19 provide analogs for demand-driven oil collapse during global downturns. Lower oil is insufficient compensation for export losses.",
    ),
}
