from datetime import datetime

from config.constants import (
    API_TIMEOUT,
    NEWS_KEYWORDS,
    NSE_SLEEP_SECONDS,
    RSS_TIMEOUT,
    START_DATE,
    WAR_START,
    WAR_START_STR,
)
from config.paths import (
    BRENT_CHART,
    BRENT_CSV,
    CPI_CSV,
    DATA_DIR,
    FII_CSV,
    NEWS_CSV,
    PROJECT_ROOT,
    USD_INR_CSV,
    VISUALS_DIR,
)
from config.sources import (
    FRED_SERIES,
    INDIAN_SOURCES,
    NSE_FII_URL,
    NSE_HOME_URL,
    RSS_FEEDS,
    YFINANCE_TICKERS,
)


class TestConstants:
    def test_war_start_is_datetime(self):
        assert isinstance(WAR_START, datetime)
        assert WAR_START.year == 2026
        assert WAR_START.month == 2
        assert WAR_START.day == 28

    def test_war_start_str_matches(self):
        assert WAR_START_STR == "2026-02-28"

    def test_start_date(self):
        assert START_DATE == "2024-01-01"

    def test_api_timeout(self):
        assert API_TIMEOUT == 30

    def test_nse_sleep_seconds(self):
        assert NSE_SLEEP_SECONDS == 2

    def test_rss_timeout(self):
        assert RSS_TIMEOUT == 15

    def test_news_keywords(self):
        assert "oil" in NEWS_KEYWORDS
        assert "hormuz" in NEWS_KEYWORDS
        assert "india" in NEWS_KEYWORDS
        assert "crude" in NEWS_KEYWORDS
        assert "rupee" in NEWS_KEYWORDS


class TestPaths:
    def test_project_root(self):
        assert PROJECT_ROOT.name == "hormuz-to-hyderabad"

    def test_data_dir(self):
        assert DATA_DIR == PROJECT_ROOT / "data"

    def test_visuals_dir(self):
        assert VISUALS_DIR == PROJECT_ROOT / "visuals"

    def test_brent_csv_path(self):
        assert BRENT_CSV == DATA_DIR / "brent_crude.csv"

    def test_usd_inr_csv_path(self):
        assert USD_INR_CSV == DATA_DIR / "usd_inr.csv"

    def test_cpi_csv_path(self):
        assert CPI_CSV == DATA_DIR / "india_cpi.csv"

    def test_fii_csv_path(self):
        assert FII_CSV == DATA_DIR / "fii_flows.csv"

    def test_news_csv_path(self):
        assert NEWS_CSV == DATA_DIR / "news_headlines.csv"

    def test_brent_chart_path(self):
        assert BRENT_CHART == VISUALS_DIR / "brent_shock.html"


class TestSources:
    def test_rss_feeds_structure(self):
        assert len(RSS_FEEDS) == 3
        for name, url in RSS_FEEDS:
            assert isinstance(name, str)
            assert url.startswith("https://")

    def test_indian_sources_structure(self):
        assert len(INDIAN_SOURCES) == 2
        for name, url in INDIAN_SOURCES:
            assert isinstance(name, str)
            assert url.startswith("https://")

    def test_fred_series(self):
        assert FRED_SERIES["brent"] == "DCOILBRENTEU"
        assert FRED_SERIES["cpi"] == "INDCPIALLMINMEI"

    def test_yfinance_tickers(self):
        assert YFINANCE_TICKERS["usd_inr"] == "INR=X"

    def test_nse_urls(self):
        assert "nseindia.com" in NSE_FII_URL
        assert "nseindia.com" in NSE_HOME_URL
