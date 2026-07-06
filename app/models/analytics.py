from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RiskLevel(Enum):
    LOW = "Low"
    MODERATE = "Moderate"
    HIGH = "High"
    SEVERE = "Severe"
    CRITICAL = "Critical"

    def score(self) -> int:
        return {"Low": 20, "Moderate": 40, "High": 60, "Severe": 80, "Critical": 100}[
            self.value
        ]


class TrendDirection(Enum):
    STABLE = "Stable"
    RISING = "Rising"
    FALLING = "Falling"
    VOLATILE = "Volatile"


@dataclass
class TrendResult:
    value: float | None
    pct_change: float | None
    direction: TrendDirection
    days_covered: int


@dataclass
class DataFreshness:
    dataset: str
    last_date: datetime | None
    days_since_update: int | None
    is_stale: bool


@dataclass
class TimelineEvent:
    date: datetime
    title: str
    description: str
    event_type: str


@dataclass
class RiskAssessment:
    overall_score: int
    oil_risk: int
    currency_risk: int
    inflation_risk: int
    fii_risk: int
    data_quality_risk: int
    level: RiskLevel


@dataclass
class Insight:
    category: str
    message: str
    severity: str
    icon: str


@dataclass
class CrisisAssessment:
    snapshot_date: datetime | None
    oil_shock_pct: float | None
    inr_change_pct: float | None
    inr_direction: str
    cpi_latest: float | None
    inflation_direction: str
    fii_latest: float | None
    risk: RiskAssessment
    insights: list[Insight]
    timeline: list[TimelineEvent]
    executive_summary: str
    data_freshness: list[DataFreshness]
