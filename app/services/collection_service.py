import time
from datetime import datetime

import feedparser
import pandas as pd
import requests
import yfinance as yf
from fredapi import Fred

from config.constants import API_TIMEOUT, NEWS_KEYWORDS, NSE_SLEEP_SECONDS, START_DATE
from config.settings import FRED_API_KEY
from config.sources import (
    FRED_SERIES,
    INDIAN_SOURCES,
    NSE_FII_URL,
    NSE_HOME_URL,
    RSS_FEEDS,
    YFINANCE_TICKERS,
)
from utils.logging import setup_logger

logger = setup_logger("collection_service")


class CollectionService:
    def __init__(self):
        self._fred = Fred(api_key=FRED_API_KEY)

    def fetch_brent(self) -> pd.DataFrame:
        logger.info("Fetching Brent crude prices from FRED...")
        try:
            end_date = datetime.today().strftime("%Y-%m-%d")
            raw = self._fred.get_series(
                FRED_SERIES["brent"],
                observation_start=START_DATE,
                observation_end=end_date,
            )
            if raw is None or raw.empty:
                logger.warning("Brent crude: no data returned from FRED")
                return pd.DataFrame()

            df = raw.dropna().reset_index()
            df.columns = ["date", "brent_usd"]
            df["date"] = pd.to_datetime(df["date"])
            if not df.empty:
                logger.info(f"Brent crude fetched: {len(df)} rows, latest: ${df['brent_usd'].iloc[-1]:.2f}/bbl")
            else:
                logger.warning("Brent crude: all data dropped after cleaning")
            return df
        except Exception as e:
            logger.error(f"Brent crude fetch failed: {e}")
            return pd.DataFrame()

    def fetch_usd_inr(self) -> pd.DataFrame:
        logger.info("Fetching USD/INR exchange rate from Yahoo Finance...")
        try:
            end_date = datetime.today().strftime("%Y-%m-%d")
            raw = yf.download(
                YFINANCE_TICKERS["usd_inr"],
                start=START_DATE,
                end=end_date,
                progress=False,
                timeout=API_TIMEOUT,
            )
            if raw is None or raw.empty:
                logger.warning("USD/INR: no data returned from Yahoo Finance")
                return pd.DataFrame()

            if isinstance(raw.columns, pd.MultiIndex):
                df = raw["Close"].reset_index()
            else:
                df = raw[["Close"]].reset_index()
            df.columns = ["date", "usd_inr"]
            df["date"] = pd.to_datetime(df["date"])
            df = df.dropna()

            if not df.empty:
                logger.info(f"USD/INR fetched: {len(df)} rows, latest: {df['usd_inr'].iloc[-1]:.2f}")
            else:
                logger.warning("USD/INR: all data dropped after cleaning")
            return df
        except Exception as e:
            logger.error(f"USD/INR fetch failed: {e}")
            return pd.DataFrame()

    def fetch_cpi(self) -> pd.DataFrame:
        logger.info("Fetching India CPI from FRED...")
        try:
            end_date = datetime.today().strftime("%Y-%m-%d")
            raw = self._fred.get_series(
                FRED_SERIES["cpi"],
                observation_start=START_DATE,
                observation_end=end_date,
            )
            if raw is None or raw.empty:
                logger.warning("India CPI: no data returned from FRED")
                return pd.DataFrame()

            df = raw.dropna().reset_index()
            df.columns = ["date", "cpi"]
            df["date"] = pd.to_datetime(df["date"])
            if not df.empty:
                logger.info(f"India CPI fetched: {len(df)} rows, latest: {df['cpi'].iloc[-1]:.2f}")
            else:
                logger.warning("India CPI: all data dropped after cleaning")
            return df
        except Exception as e:
            logger.error(f"India CPI fetch failed: {e}")
            return pd.DataFrame()

    def fetch_fii(self) -> pd.DataFrame:
        logger.info("Fetching FII outflow data from NSE...")
        try:
            session = requests.Session()
            session.get(
                NSE_HOME_URL,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    ),
                    "Accept": "*/*",
                },
                timeout=API_TIMEOUT,
            )
            time.sleep(NSE_SLEEP_SECONDS)

            resp = session.get(
                NSE_FII_URL,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                    ),
                    "Accept": "application/json",
                    "Referer": "https://www.nseindia.com/reports/fii-dii",
                },
                timeout=API_TIMEOUT,
            )

            if resp.status_code != 200:
                logger.warning(f"NSE API returned status {resp.status_code}")
                return pd.DataFrame()

            data = resp.json()
            if not data:
                logger.warning("NSE API returned empty data")
                return pd.DataFrame()

            df = pd.DataFrame(data)
            logger.info(f"FII data fetched: {len(df)} rows, columns: {list(df.columns)}")
            return df
        except requests.exceptions.Timeout:
            logger.warning("NSE API timed out")
            return pd.DataFrame()
        except requests.exceptions.ConnectionError as e:
            logger.warning(f"NSE API connection error: {e}")
            return pd.DataFrame()
        except Exception as e:
            logger.warning(f"FII fetch failed: {e}")
            return pd.DataFrame()

    def fetch_rss_news(self) -> pd.DataFrame:
        logger.info("Fetching RSS news feeds...")
        news_items = []
        all_sources = RSS_FEEDS + INDIAN_SOURCES
        for source, url in all_sources:
            try:
                feed = feedparser.parse(url)
                count = 0
                for entry in feed.entries[:20]:
                    title = entry.get("title", "")
                    summary = entry.get("summary", "")
                    text = (title + " " + summary).lower()
                    if any(kw in text for kw in NEWS_KEYWORDS):
                        news_items.append({
                            "source": source,
                            "title": title,
                            "summary": summary[:200],
                            "published": entry.get("published", ""),
                            "link": entry.get("link", ""),
                        })
                        count += 1
                logger.info(f"RSS {source}: {count} relevant articles")
            except Exception as e:
                logger.warning(f"RSS {source} failed: {e}")

        df = pd.DataFrame(news_items)
        logger.info(f"Total news articles: {len(df)}")
        return df
