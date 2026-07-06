from dataclasses import dataclass
from datetime import datetime


@dataclass
class MacroSnapshot:
    usd_inr: float | None
    cpi: float | None
    fii_net_flow: float | None
    as_of_date: datetime | None


@dataclass
class OilShockMetrics:
    pre_war_price: float
    post_war_price: float
    pre_war_date: datetime
    post_war_date: datetime
    pct_change: float
