from datetime import datetime
from typing import Optional

import pandas as pd
import streamlit as st

from app.models import (
    CrisisAssessment,
    DataFreshness,
    Insight,
    MacroSnapshot,
    OilShockMetrics,
    RiskAssessment,
    RiskLevel,
    TimelineEvent,
    TrendDirection,
    TrendResult,
)
from app.services.analysis_service import AnalysisService
from app.services.market_service import MarketService
from config.constants import WAR_START
from utils.logging import setup_logger

logger = setup_logger("analytics_service")

STALE_DAYS = 90


class AnalyticsService:
    def __init__(self):
        self._market = MarketService()
        self._analysis = AnalysisService()

    @st.cache_data(ttl=300, show_spinner="Computing analytics…")
    def get_crisis_assessment(_self) -> CrisisAssessment:  # noqa: N805 — streamlit cache convention
        return _self._compute_crisis_assessment()

    def _compute_crisis_assessment(self) -> CrisisAssessment:
        macro = self._market.load_macro_data()
        snapshot = self._market.get_latest_snapshot()

        brent_df = self._analysis.load_brent_data()
        oil_metrics = self._analysis.compute_war_impact(brent_df) if not brent_df.empty else None

        oil_trend = self._compute_oil_trend(brent_df)
        inr_trend = self._compute_inr_trend(macro["usd_inr"])
        cpi_trend = self._compute_inflation_trend(macro["cpi"])
        fii_trend = self._compute_fii_trend(macro["fii"])

        freshness = self._compute_data_freshness(macro, brent_df)
        risk = self._compute_risk_assessment(oil_trend, inr_trend, cpi_trend, fii_trend, freshness)
        insights = self._generate_insights(oil_metrics, inr_trend, cpi_trend, fii_trend, freshness)
        timeline = self._generate_timeline(brent_df, macro, oil_metrics)
        summary = self._generate_executive_summary(
            snapshot, oil_metrics, risk, insights, freshness
        )

        return CrisisAssessment(
            snapshot_date=snapshot.as_of_date,
            oil_shock_pct=oil_metrics.pct_change if oil_metrics else None,
            inr_change_pct=inr_trend.pct_change,
            inr_direction=inr_trend.direction.value,
            cpi_latest=snapshot.cpi,
            inflation_direction=cpi_trend.direction.value,
            fii_latest=snapshot.fii_net_flow,
            risk=risk,
            insights=insights,
            timeline=timeline,
            executive_summary=summary,
            data_freshness=freshness,
        )

    # ── Trend Analysis ──────────────────────────────────────────

    def _compute_oil_trend(self, df: pd.DataFrame) -> TrendResult:
        if df.empty or len(df) < 2:
            return TrendResult(value=None, pct_change=None, direction=TrendDirection.STABLE, days_covered=0)
        recent = df.tail(30)
        first_val = recent["brent_usd"].iloc[0]
        last_val = recent["brent_usd"].iloc[-1]
        pct = ((last_val - first_val) / first_val) * 100
        days = (recent["date"].iloc[-1] - recent["date"].iloc[0]).days
        direction = self._classify_trend(pct, 3.0)
        return TrendResult(value=last_val, pct_change=pct, direction=direction, days_covered=days)

    def _compute_inr_trend(self, df: pd.DataFrame) -> TrendResult:
        if df.empty or len(df) < 2:
            return TrendResult(value=None, pct_change=None, direction=TrendDirection.STABLE, days_covered=0)
        recent = df.tail(30)
        first_val = recent["usd_inr"].iloc[0]
        last_val = recent["usd_inr"].iloc[-1]
        pct = ((last_val - first_val) / first_val) * 100
        days = (recent["date"].iloc[-1] - recent["date"].iloc[0]).days
        direction = self._classify_trend(pct, 1.0)
        return TrendResult(value=last_val, pct_change=pct, direction=direction, days_covered=days)

    def _compute_inflation_trend(self, df: pd.DataFrame) -> TrendResult:
        if df.empty or len(df) < 2:
            return TrendResult(value=None, pct_change=None, direction=TrendDirection.STABLE, days_covered=0)
        recent = df.tail(6)
        first_val = recent["cpi"].iloc[0]
        last_val = recent["cpi"].iloc[-1]
        pct = ((last_val - first_val) / first_val) * 100
        days = (recent["date"].iloc[-1] - recent["date"].iloc[0]).days if "date" in recent.columns else 0
        direction = self._classify_trend(pct, 1.0)
        return TrendResult(value=last_val, pct_change=pct, direction=direction, days_covered=days)

    def _compute_fii_trend(self, df: pd.DataFrame) -> TrendResult:
        if df.empty or len(df) < 2:
            return TrendResult(value=None, pct_change=None, direction=TrendDirection.STABLE, days_covered=0)
        last_val = _safe_float(df["netValue"].iloc[-1])
        return TrendResult(value=last_val, pct_change=None, direction=TrendDirection.VOLATILE, days_covered=1)

    # ── Data Freshness ──────────────────────────────────────────

    def _compute_data_freshness(
        self, macro: dict, brent_df: pd.DataFrame
    ) -> list[DataFreshness]:
        today = datetime.today()
        results = []

        if not brent_df.empty:
            last = brent_df["date"].max()
            delta = (today - last).days
            results.append(DataFreshness("Brent Crude", last, delta, delta > STALE_DAYS))

        for name, df in [("USD/INR", macro["usd_inr"]), ("CPI", macro["cpi"]), ("FII", macro["fii"])]:
            if not df.empty:
                date_col = "date" if "date" in df.columns else df.columns[0]
                last = pd.to_datetime(df[date_col]).max()
                last = last.to_pydatetime() if hasattr(last, "to_pydatetime") else last
                delta = (today - last).days if isinstance(last, datetime) else None
                stale = delta is not None and delta > STALE_DAYS
                results.append(DataFreshness(name, last, delta, stale))

        return results

    # ── Risk Assessment ──────────────────────────────────────────

    def _compute_risk_assessment(
        self,
        oil: TrendResult,
        inr: TrendResult,
        cpi: TrendResult,
        fii: TrendResult,
        freshness: list[DataFreshness],
    ) -> RiskAssessment:
        oil_score = 0
        if oil.pct_change is not None:
            if abs(oil.pct_change) > 20:
                oil_score = 80
            elif abs(oil.pct_change) > 10:
                oil_score = 60
            elif abs(oil.pct_change) > 5:
                oil_score = 40
            else:
                oil_score = 20

        inr_score = 0
        if inr.pct_change is not None:
            if abs(inr.pct_change) > 5:
                inr_score = 80
            elif abs(inr.pct_change) > 3:
                inr_score = 60
            elif abs(inr.pct_change) > 1:
                inr_score = 40
            else:
                inr_score = 20

        cpi_score = 0
        if cpi.pct_change is not None:
            if cpi.pct_change > 5:
                cpi_score = 70
            elif cpi.pct_change > 2:
                cpi_score = 50
            else:
                cpi_score = 30

        fii_score = 30
        if fii.value is not None:
            if fii.value < -2000:
                fii_score = 80
            elif fii.value < -1000:
                fii_score = 60
            elif fii.value < 0:
                fii_score = 50
            else:
                fii_score = 20

        data_score = sum(1 for f in freshness if f.is_stale) * 20
        data_score = min(data_score, 80)

        overall = (oil_score * 0.30 + inr_score * 0.25 + cpi_score * 0.20 + fii_score * 0.15 + data_score * 0.10)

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
            overall_score=int(overall),
            oil_risk=oil_score,
            currency_risk=inr_score,
            inflation_risk=cpi_score,
            fii_risk=fii_score,
            data_quality_risk=data_score,
            level=level,
        )

    # ── Insights ──────────────────────────────────────────

    def _generate_insights(
        self,
        oil: Optional[OilShockMetrics],
        inr: TrendResult,
        cpi: TrendResult,
        fii: TrendResult,
        freshness: list[DataFreshness],
    ) -> list[Insight]:
        insights = []

        if oil and oil.pct_change is not None:
            icon = "🔴" if oil.pct_change > 5 else "🟡"
            insights.append(Insight(
                category="Oil",
                message=(
                    f"Oil has changed {oil.pct_change:+.1f}% since the conflict began "
                    f"(${oil.pre_war_price:.0f} → ${oil.post_war_price:.0f}/bbl)."
                ),
                severity="high" if abs(oil.pct_change) > 10 else "medium",
                icon=icon,
            ))

        if inr.pct_change is not None:
            icon = "🔴" if abs(inr.pct_change) > 3 else "🟢"
            direction = "depreciated" if inr.pct_change and inr.pct_change > 0 else "appreciated"
            insights.append(Insight(
                category="Currency",
                message=f"INR has {direction} by {abs(inr.pct_change):.1f}% over the last {inr.days_covered} days.",
                severity="high" if abs(inr.pct_change) > 3 else "low",
                icon=icon,
            ))

        if cpi.pct_change is not None:
            icon = "🔴" if cpi.pct_change and cpi.pct_change > 2 else "🟢"
            direc = "rising" if cpi.pct_change and cpi.pct_change > 0 else "stable"
            if cpi.value:
                msg = (
                    f"Inflation is {direc} ({cpi.pct_change:+.1f}% over last "
                    f"{cpi.days_covered} days). Latest CPI: {cpi.value:.1f}."
                )
            else:
                msg = f"Inflation is {direc} ({cpi.pct_change:+.1f}%)."
            insights.append(Insight(
                category="Inflation",
                message=msg,
                severity="high" if cpi.pct_change and cpi.pct_change > 2 else "medium",
                icon=icon,
            ))

        if fii.value is not None:
            icon = "🟢" if fii.value and fii.value >= 0 else "🔴"
            flow = "inflows" if fii.value and fii.value >= 0 else "outflows"
            insights.append(Insight(
                category="FII",
                message=f"Foreign investment shows {flow} of ₹{abs(fii.value):.0f}Cr on the latest trading day.",
                severity="high" if fii.value and fii.value < 0 else "low",
                icon=icon,
            ))

        stale_sources = [f.dataset for f in freshness if f.is_stale]
        if stale_sources:
            insights.append(Insight(
                category="Data Quality",
                message=f"Data is stale for: {', '.join(stale_sources)}. Run data collection to refresh.",
                severity="medium",
                icon="⚠️",
            ))

        return insights

    # ── Timeline ──────────────────────────────────────────

    def _generate_timeline(
        self,
        brent_df: pd.DataFrame,
        macro: dict,
        oil: Optional[OilShockMetrics],
    ) -> list[TimelineEvent]:
        events = []

        events.append(TimelineEvent(
            date=WAR_START,
            title="Conflict Begins",
            description="Hormuz Strait conflict initiated. Global oil markets react.",
            event_type="geopolitical",
        ))

        if oil:
            events.append(TimelineEvent(
                date=oil.post_war_date,
                title=f"Oil at ${oil.post_war_price:.0f}/bbl",
                description=(
                    f"Brent crude reached ${oil.post_war_price:.0f}/bbl post-conflict, a "
                    f"{oil.pct_change:+.1f}% change from pre-war levels."
                ),
                event_type="oil",
            ))

        if not macro["usd_inr"].empty:
            recent = macro["usd_inr"].tail(60)
            if len(recent) >= 2:
                min_row = recent.loc[recent["usd_inr"].idxmin()]
                max_row = recent.loc[recent["usd_inr"].idxmax()]
                events.append(TimelineEvent(
                    date=min_row["date"],
                    title=f"INR strongest at ₹{min_row['usd_inr']:.2f}",
                    description=f"USD/INR touched ₹{min_row['usd_inr']:.2f}, the strongest level in recent weeks.",
                    event_type="currency",
                ))
                if max_row["date"] != min_row["date"]:
                    events.append(TimelineEvent(
                        date=max_row["date"],
                        title=f"INR weakest at ₹{max_row['usd_inr']:.2f}",
                        description=f"USD/INR touched ₹{max_row['usd_inr']:.2f}, the weakest level in recent weeks.",
                        event_type="currency",
                    ))

        if not macro["fii"].empty and "netValue" in macro["fii"].columns:
            worst = macro["fii"].loc[macro["fii"]["netValue"].idxmin()]
            events.append(TimelineEvent(
                date=worst["date"],
                title=f"FII outflow of ₹{abs(worst['netValue']):.0f}Cr",
                description=f"Largest FII outflow recorded: ₹{abs(worst['netValue']):.0f}Cr on {worst['date']}.",
                event_type="fii",
            ))

        events.sort(key=lambda e: e.date)
        return events

    # ── Executive Summary ──────────────────────────────────────────

    def _generate_executive_summary(
        self,
        snapshot: MacroSnapshot,
        oil: Optional[OilShockMetrics],
        risk: RiskAssessment,
        insights: list[Insight],
        freshness: list[DataFreshness],
    ) -> str:
        parts = []
        level = risk.level.value

        if oil:
            parts.append(
                f"The Hormuz Strait conflict has driven Brent crude to ${oil.post_war_price:.0f}/bbl, "
                f"a {oil.pct_change:+.1f}% change since pre-conflict levels."
            )
        else:
            parts.append("Oil price data is currently unavailable.")

        if snapshot.usd_inr is not None:
            parts.append(
                f"The rupee trades at ₹{snapshot.usd_inr:.2f} against the US dollar."
            )
        if snapshot.cpi is not None:
            parts.append(f"Consumer inflation stands at {snapshot.cpi:.1f} (latest reading).")

        stale_sources = [f.dataset for f in freshness if f.is_stale]
        if stale_sources:
            parts.append(f"Data freshness warning: {', '.join(stale_sources)} data is outdated.")

        parts.append(f"Overall market risk is assessed as **{level}** (score: {risk.overall_score}/100).")

        return " ".join(parts)

    @staticmethod
    def _classify_trend(pct_change: float, volatility_threshold: float) -> TrendDirection:
        if abs(pct_change) < volatility_threshold:
            return TrendDirection.STABLE
        if pct_change > 0:
            return TrendDirection.RISING
        return TrendDirection.FALLING


def _safe_float(val) -> Optional[float]:
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None
