#!/usr/bin/env python3
"""
Oil Price Shock Analysis Script

Reads brent_crude.csv, computes war impact metrics,
generates interactive chart saved to visuals/brent_shock.html.
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app.services import AnalysisService
from utils.logging import setup_logger

logger = setup_logger("analyze_oil")


def main():
    svc = AnalysisService()

    df = svc.load_brent_data()
    if df.empty:
        logger.error("Cannot proceed — no Brent data available")
        return

    metrics = svc.compute_war_impact(df)
    if metrics:
        logger.info(f"Brent on {metrics.pre_war_date.date()}: ${metrics.pre_war_price:.2f}/bbl")
        logger.info(f"Brent on {metrics.post_war_date.date()}: ${metrics.post_war_price:.2f}/bbl")
        logger.info(f"Change since war start: {metrics.pct_change:.2f}%")
    else:
        logger.warning("Could not compute war impact — insufficient data")

    path = svc.generate_chart(df)
    logger.info(f"Chart saved to {path}")
    logger.info("Oil analysis complete")


if __name__ == "__main__":
    main()
