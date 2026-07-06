import pandas as pd
import plotly.graph_objects as go

from app.models import OilShockMetrics
from app.repositories import CsvRepository
from config.constants import WAR_START
from config.paths import BRENT_CHART, BRENT_CSV, VISUALS_DIR


class AnalysisService:
    def __init__(self):
        self._repo = CsvRepository(BRENT_CSV, "brent_crude")

    def load_brent_data(self) -> pd.DataFrame:
        df, warnings = self._repo.load_all(
            parse_dates=["date"],
            required_columns=["date", "brent_usd"],
            date_column="date",
        )
        if df.empty:
            return pd.DataFrame()
        return df.sort_values("date").reset_index(drop=True)

    def compute_war_impact(self, df: pd.DataFrame) -> OilShockMetrics | None:
        if df.empty or "date" not in df.columns:
            return None
        pre_war = df[df["date"] <= WAR_START]
        post_war = df[df["date"] >= WAR_START]

        if pre_war.empty or post_war.empty:
            return None

        pre = pre_war.iloc[-1]
        post = post_war.iloc[0]
        pct = (post["brent_usd"] - pre["brent_usd"]) / pre["brent_usd"] * 100

        return OilShockMetrics(
            pre_war_price=pre["brent_usd"],
            post_war_price=post["brent_usd"],
            pre_war_date=pre["date"],
            post_war_date=post["date"],
            pct_change=pct,
        )

    def generate_chart(self, df: pd.DataFrame) -> str:
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=df["date"],
            y=df["brent_usd"],
            mode="lines",
            name="Brent Crude",
            line=dict(color="royalblue"),
        ))
        fig.add_vline(
            x=WAR_START,
            line=dict(color="red", width=2, dash="dash"),
        )
        fig.add_annotation(
            x=WAR_START,
            y=df["brent_usd"].max() * 0.95,
            text="War start",
            showarrow=False,
            font=dict(color="red", size=12),
            xanchor="left",
        )
        fig.update_layout(
            title="Brent Crude Price (Jan 2024 → Today)",
            xaxis_title="Date",
            yaxis_title="Price (USD / barrel)",
            hovermode="x unified",
            template="plotly_white",
        )

        VISUALS_DIR.mkdir(parents=True, exist_ok=True)
        fig.write_html(str(BRENT_CHART))
        return str(BRENT_CHART)
