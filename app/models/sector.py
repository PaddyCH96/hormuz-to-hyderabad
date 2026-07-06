from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class ExposureLevel(Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    CRITICAL = "Critical"


class ExpectedDirection(Enum):
    BULLISH = "Bullish"
    NEUTRAL = "Neutral"
    BEARISH = "Bearish"


class DependencyType(Enum):
    DIRECT = "direct"           # First-order macro impact
    INDIRECT = "indirect"       # Propagated through another sector
    FEEDBACK = "feedback"       # Sector → Macro feedback loop


@dataclass
class SectorSensitivity:
    oil_sensitivity: float = 0.0
    currency_sensitivity: float = 0.0
    inflation_sensitivity: float = 0.0
    fii_sensitivity: float = 0.0

    oil_direction: int = 0
    currency_direction: int = 0
    inflation_direction: int = 0
    fii_direction: int = 0

    import_exposure: float = 0.0
    export_orientation: float = 0.0
    domestic_demand_exposure: float = 0.0

    def adjust_score(self, macro_score: float, sensitivity: float, direction: int) -> float:
        contribution = macro_score * sensitivity
        return contribution if direction >= 0 else -contribution


@dataclass
class EconomicDependency:
    source: str
    target: str
    dependency_type: DependencyType
    strength: float
    description: str
    lag_days: int = 0


@dataclass
class SectorImpact:
    sector_name: str
    overall_score: int
    exposure: ExposureLevel
    direction: ExpectedDirection
    confidence: int

    oil_contribution: float = 0.0
    currency_contribution: float = 0.0
    inflation_contribution: float = 0.0
    fii_contribution: float = 0.0
    sector_specific_contribution: float = 0.0

    key_drivers: list[str] = field(default_factory=list)
    primary_risks: list[str] = field(default_factory=list)
    positive_opportunities: list[str] = field(default_factory=list)
    short_term_outlook: str = ""
    medium_term_outlook: str = ""
    explanation: str = ""

    def to_dict(self) -> dict:
        return {
            "sector_name": self.sector_name,
            "overall_score": self.overall_score,
            "exposure": self.exposure.value,
            "direction": self.direction.value,
            "confidence": self.confidence,
            "oil_contribution": round(self.oil_contribution, 1),
            "currency_contribution": round(self.currency_contribution, 1),
            "inflation_contribution": round(self.inflation_contribution, 1),
            "fii_contribution": round(self.fii_contribution, 1),
            "sector_specific_contribution": round(self.sector_specific_contribution, 1),
            "key_drivers": self.key_drivers,
            "primary_risks": self.primary_risks,
            "positive_opportunities": self.positive_opportunities,
            "short_term_outlook": self.short_term_outlook,
            "medium_term_outlook": self.medium_term_outlook,
            "explanation": self.explanation,
        }


@dataclass
class SectorHeatmap:
    sectors: list[SectorImpact]
    as_of_date: datetime | None
    macro_risk_score: int = 0
    data_quality_warnings: list[str] = field(default_factory=list)
    total_sectors: int = field(init=False)
    high_risk_count: int = field(init=False)
    moderate_risk_count: int = field(init=False)
    low_risk_count: int = field(init=False)

    def __post_init__(self):
        self.total_sectors = len(self.sectors)
        hi = (ExposureLevel.HIGH, ExposureLevel.CRITICAL)
        self.high_risk_count = sum(1 for s in self.sectors if s.exposure in hi)
        self.moderate_risk_count = sum(1 for s in self.sectors if s.exposure == ExposureLevel.MODERATE)
        self.low_risk_count = sum(1 for s in self.sectors if s.exposure == ExposureLevel.LOW)
