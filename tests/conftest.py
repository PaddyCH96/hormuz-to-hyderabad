import os
import pathlib
import sys
from datetime import datetime

import pandas as pd
import pytest

# Must set FRED_API_KEY before any project import
os.environ.setdefault("FRED_API_KEY", "test_fred_key_12345")

PROJECT_ROOT = pathlib.Path(__file__).resolve().parent.parent
FIXTURES_DIR = pathlib.Path(__file__).parent / "fixtures"

sys.path.insert(0, str(PROJECT_ROOT))


@pytest.fixture(autouse=True)
def mock_streamlit_cache(monkeypatch):
    def noop_cache(ttl=None, show_spinner=None):
        def wrapper(func):
            return func
        return wrapper
    import streamlit as st
    monkeypatch.setattr(st, "cache_data", noop_cache)


@pytest.fixture
def sample_brent_path():
    return FIXTURES_DIR / "sample_brent.csv"


@pytest.fixture
def sample_usd_inr_path():
    return FIXTURES_DIR / "sample_usd_inr.csv"


@pytest.fixture
def sample_cpi_path():
    return FIXTURES_DIR / "sample_cpi.csv"


@pytest.fixture
def sample_fii_path():
    return FIXTURES_DIR / "sample_fii.csv"


@pytest.fixture
def empty_csv_path():
    return FIXTURES_DIR / "empty.csv"


@pytest.fixture
def header_only_path():
    return FIXTURES_DIR / "header_only.csv"


@pytest.fixture
def invalid_csv_path():
    return FIXTURES_DIR / "invalid.csv"


@pytest.fixture
def sample_brent_df():
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2026-01-06", "2026-01-13", "2026-01-20", "2026-01-27",
            "2026-02-03", "2026-02-10", "2026-02-17", "2026-02-24",
            "2026-03-02", "2026-03-09", "2026-03-16", "2026-03-23",
        ]),
        "brent_usd": [76.44, 75.12, 74.88, 73.50, 74.10, 72.80, 71.95,
                       71.32, 77.24, 78.50, 79.10, 80.05],
    })


@pytest.fixture
def sample_usd_inr_df():
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2026-01-06", "2026-01-13", "2026-01-20", "2026-01-27",
            "2026-02-03", "2026-02-10", "2026-02-17", "2026-02-24",
            "2026-02-28", "2026-03-02", "2026-03-09", "2026-03-16",
            "2026-03-23",
        ]),
        "usd_inr": [83.12, 83.45, 83.88, 84.10, 84.32, 84.50, 84.75,
                     85.00, 85.50, 85.48, 85.60, 85.55, 85.62],
    })


@pytest.fixture
def sample_cpi_df():
    return pd.DataFrame({
        "date": pd.to_datetime([
            "2024-10-01", "2024-11-01", "2024-12-01",
            "2025-01-01", "2025-02-01", "2025-03-01",
        ]),
        "cpi": [155.20, 155.80, 156.10, 156.50, 157.00, 157.55],
    })


@pytest.fixture
def sample_fii_df():
    return pd.DataFrame({
        "date": pd.to_datetime(["2026-03-25"]),
        "category": ["Total"],
        "buyValue": [-1.53],
        "sellValue": [1803.84],
        "netValue": [-1805.37],
    })


@pytest.fixture
def macro_data(sample_usd_inr_df, sample_cpi_df, sample_fii_df):
    return {
        "usd_inr": sample_usd_inr_df,
        "cpi": sample_cpi_df,
        "fii": sample_fii_df,
        "warnings": [],
    }


@pytest.fixture
def mock_market_service(mocker, macro_data, sample_brent_df):
    from app.services.market_service import MarketService
    mock = mocker.MagicMock(spec=MarketService)
    mock.load_macro_data.return_value = macro_data
    mock.get_latest_snapshot.return_value = type("MacroSnapshot", (), {
        "usd_inr": 85.62,
        "cpi": 157.55,
        "fii_net_flow": -1805.37,
        "as_of_date": datetime(2026, 3, 24),
    })()
    return mock


@pytest.fixture
def mock_analysis_service(mocker, sample_brent_df):
    from app.models import OilShockMetrics
    from app.services.analysis_service import AnalysisService
    mock = mocker.MagicMock(spec=AnalysisService)
    mock.load_brent_data.return_value = sample_brent_df
    mock.compute_war_impact.return_value = OilShockMetrics(
        pre_war_price=71.32,
        post_war_price=77.24,
        pre_war_date=datetime(2026, 2, 24),
        post_war_date=datetime(2026, 3, 2),
        pct_change=8.300616937745376,
    )
    return mock


@pytest.fixture
def analytics_service(mock_market_service, mock_analysis_service):
    from app.services.analytics_service import AnalyticsService
    svc = AnalyticsService()
    svc._market = mock_market_service
    svc._analysis = mock_analysis_service
    return svc
