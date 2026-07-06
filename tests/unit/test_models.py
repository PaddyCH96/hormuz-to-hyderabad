from dataclasses import asdict
from datetime import datetime

from app.models import (
    CrisisAssessment,
    DataFreshness,
    Insight,
    MacroSnapshot,
    NewsItem,
    OilShockMetrics,
    RiskAssessment,
    RiskLevel,
    TimelineEvent,
    TrendDirection,
    TrendResult,
)


class TestMacroSnapshot:
    def test_basic_creation(self):
        snap = MacroSnapshot(usd_inr=83.5, cpi=4.2, fii_net_flow=-1500.0, as_of_date=None)
        assert snap.usd_inr == 83.5
        assert snap.cpi == 4.2
        assert snap.fii_net_flow == -1500.0
        assert snap.as_of_date is None

    def test_with_datetime(self):
        dt = datetime(2026, 3, 24)
        snap = MacroSnapshot(usd_inr=85.62, cpi=157.55, fii_net_flow=-1805.37, as_of_date=dt)
        assert snap.as_of_date == dt

    def test_serializable(self):
        snap = MacroSnapshot(usd_inr=83.5, cpi=4.2, fii_net_flow=-1500.0, as_of_date=None)
        d = asdict(snap)
        assert d["usd_inr"] == 83.5


class TestOilShockMetrics:
    def test_basic_creation(self):
        dt1, dt2 = datetime(2026, 2, 24), datetime(2026, 3, 2)
        shock = OilShockMetrics(
            pre_war_price=71.32, post_war_price=77.24,
            pre_war_date=dt1, post_war_date=dt2, pct_change=8.30,
        )
        assert shock.pct_change == 8.30
        assert shock.pre_war_price == 71.32
        assert shock.post_war_price == 77.24

    def test_negative_change(self):
        dt1, dt2 = datetime(2026, 2, 24), datetime(2026, 3, 2)
        shock = OilShockMetrics(
            pre_war_price=80.0, post_war_price=72.0,
            pre_war_date=dt1, post_war_date=dt2, pct_change=-10.0,
        )
        assert shock.pct_change == -10.0


class TestNewsItem:
    def test_basic_creation(self):
        item = NewsItem(
            source="Reuters", title="Oil prices surge",
            summary="Brent crude rises", published="2026-03-24",
            link="https://reuters.com/article1",
        )
        assert item.source == "Reuters"
        assert item.title == "Oil prices surge"


class TestRiskLevel:
    def test_score_values(self):
        assert RiskLevel.LOW.score() == 20
        assert RiskLevel.MODERATE.score() == 40
        assert RiskLevel.HIGH.score() == 60
        assert RiskLevel.SEVERE.score() == 80
        assert RiskLevel.CRITICAL.score() == 100

    def test_enum_members(self):
        assert RiskLevel.HIGH.value == "High"
        assert RiskLevel.CRITICAL.value == "Critical"


class TestTrendDirection:
    def test_all_members(self):
        assert TrendDirection.STABLE.value == "Stable"
        assert TrendDirection.RISING.value == "Rising"
        assert TrendDirection.FALLING.value == "Falling"
        assert TrendDirection.VOLATILE.value == "Volatile"


class TestTrendResult:
    def test_basic_creation(self):
        t = TrendResult(value=77.24, pct_change=8.30, direction=TrendDirection.RISING, days_covered=30)
        assert t.value == 77.24
        assert t.pct_change == 8.30
        assert t.direction == TrendDirection.RISING

    def test_with_none(self):
        t = TrendResult(value=None, pct_change=None, direction=TrendDirection.STABLE, days_covered=0)
        assert t.value is None
        assert t.days_covered == 0


class TestDataFreshness:
    def test_fresh_data(self):
        dt = datetime(2026, 3, 24)
        f = DataFreshness(dataset="Brent", last_date=dt, days_since_update=5, is_stale=False)
        assert f.is_stale is False
        assert f.days_since_update == 5

    def test_stale_data(self):
        dt = datetime(2025, 1, 1)
        f = DataFreshness(dataset="CPI", last_date=dt, days_since_update=500, is_stale=True)
        assert f.is_stale is True

    def test_none_date(self):
        f = DataFreshness(dataset="Test", last_date=None, days_since_update=None, is_stale=False)
        assert f.last_date is None


class TestTimelineEvent:
    def test_basic_creation(self):
        dt = datetime(2026, 2, 28)
        e = TimelineEvent(
            date=dt, title="Conflict Begins",
            description="Hormuz Strait conflict initiated.",
            event_type="geopolitical",
        )
        assert e.event_type == "geopolitical"

    def test_sort_order(self):
        e1 = TimelineEvent(datetime(2026, 1, 1), "Early", "desc", "oil")
        e2 = TimelineEvent(datetime(2026, 3, 1), "Late", "desc", "fii")
        assert e1.date < e2.date


class TestRiskAssessment:
    def test_basic_creation(self):
        r = RiskAssessment(
            overall_score=57, oil_risk=40, currency_risk=60,
            inflation_risk=30, fii_risk=50, data_quality_risk=40,
            level=RiskLevel.HIGH,
        )
        assert r.overall_score == 57
        assert r.level == RiskLevel.HIGH

    def test_critical_level(self):
        r = RiskAssessment(
            overall_score=85, oil_risk=80, currency_risk=80,
            inflation_risk=70, fii_risk=80, data_quality_risk=80,
            level=RiskLevel.CRITICAL,
        )
        assert r.level.value == "Critical"


class TestInsight:
    def test_basic_creation(self):
        ins = Insight(category="Oil", message="Oil has changed +8.3%", severity="high", icon="🔴")
        assert ins.category == "Oil"
        assert ins.severity == "high"

    def test_all_fields(self):
        ins = Insight(category="FII", message="Outflow detected", severity="low", icon="🟢")
        assert ins.icon == "🟢"


class TestCrisisAssessment:
    def test_full_creation(self):
        dt = datetime(2026, 3, 24)
        risk = RiskAssessment(
            overall_score=57, oil_risk=40, currency_risk=60,
            inflation_risk=30, fii_risk=50, data_quality_risk=40,
            level=RiskLevel.HIGH,
        )
        insights = [Insight(category="Oil", message="test", severity="high", icon="🔴")]
        timeline = [TimelineEvent(datetime(2026, 2, 28), "title", "desc", "geopolitical")]
        freshness = [DataFreshness("Brent", dt, 5, False)]

        ca = CrisisAssessment(
            snapshot_date=dt,
            oil_shock_pct=8.30,
            inr_change_pct=2.93,
            inr_direction="Rising",
            cpi_latest=157.55,
            inflation_direction="Falling",
            fii_latest=-1805.37,
            risk=risk,
            insights=insights,
            timeline=timeline,
            executive_summary="Summary text here.",
            data_freshness=freshness,
        )
        assert ca.oil_shock_pct == 8.30
        assert len(ca.insights) == 1
        assert len(ca.timeline) == 1
        assert ca.executive_summary == "Summary text here."

    def test_serializable(self):
        dt = datetime(2026, 3, 24)
        risk = RiskAssessment(57, 40, 60, 30, 50, 40, RiskLevel.HIGH)
        ca = CrisisAssessment(dt, 8.30, 2.93, "Rising", 157.55, "Falling",
                              -1805.37, risk, [], [], "Summary.", [])
        d = asdict(ca)
        assert d["oil_shock_pct"] == 8.30
