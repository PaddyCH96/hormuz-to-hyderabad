#!/usr/bin/env python3
"""
Data Collection Script

Collects Brent crude, USD/INR, CPI, FII, and RSS news data.
Saves results to data/ as CSV files.
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from app.services.collection_service import CollectionService
from config.paths import DATA_DIR
from utils.logging import setup_logger

logger = setup_logger("collect_data")


def main():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    svc = CollectionService()

    brent_df = svc.fetch_brent()
    if not brent_df.empty:
        brent_df.to_csv(DATA_DIR / "brent_crude.csv", index=False, float_format="%.4f")
        logger.info("Saved brent_crude.csv")

    inr_df = svc.fetch_usd_inr()
    if not inr_df.empty:
        inr_df.to_csv(DATA_DIR / "usd_inr.csv", index=False, float_format="%.4f")
        logger.info("Saved usd_inr.csv")

    cpi_df = svc.fetch_cpi()
    if not cpi_df.empty:
        cpi_df.to_csv(DATA_DIR / "india_cpi.csv", index=False, float_format="%.4f")
        logger.info("Saved india_cpi.csv")

    fii_df = svc.fetch_fii()
    if not fii_df.empty:
        fii_df.to_csv(DATA_DIR / "fii_flows.csv", index=False)
        logger.info("Saved fii_flows.csv")

    news_df = svc.fetch_rss_news()
    if not news_df.empty:
        news_df.to_csv(DATA_DIR / "news_headlines.csv", index=False)
        logger.info("Saved news_headlines.csv")

    logger.info("Data collection complete")


if __name__ == "__main__":
    main()
