import pandas as pd

from app.models import MacroSnapshot
from app.services.market_service import MarketService, _safe_float


class TestMarketService:
    def test_load_macro_data_returns_dict(self, mocker, sample_usd_inr_path, sample_cpi_path, sample_fii_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", sample_cpi_path)
        mocker.patch("app.services.market_service.FII_CSV", sample_fii_path)
        svc = MarketService()
        data = svc.load_macro_data()
        assert isinstance(data, dict)
        assert "usd_inr" in data
        assert "cpi" in data
        assert "fii" in data
        assert "warnings" in data

    def test_load_macro_data_returns_dataframes(self, mocker, sample_usd_inr_path, sample_cpi_path, sample_fii_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", sample_cpi_path)
        mocker.patch("app.services.market_service.FII_CSV", sample_fii_path)
        svc = MarketService()
        data = svc.load_macro_data()
        assert isinstance(data["usd_inr"], pd.DataFrame)
        assert isinstance(data["cpi"], pd.DataFrame)
        assert isinstance(data["fii"], pd.DataFrame)
        assert isinstance(data["warnings"], list)

    def test_load_macro_data_parses_fii_dates(self, mocker, sample_fii_path):
        import pathlib
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("date,category,buyValue,sellValue,netValue\n25-Mar-2026,Total,-1.53,1803.84,-1805.37\n")
            tmp = pathlib.Path(f.name)
        try:
            mocker.patch("app.services.market_service.FII_CSV", tmp)
            mocker.patch("app.services.market_service.USD_INR_CSV", sample_fii_path)
            mocker.patch("app.services.market_service.CPI_CSV", sample_fii_path)
            svc = MarketService()
            data = svc.load_macro_data()
            assert pd.api.types.is_datetime64_any_dtype(data["fii"]["date"])
        finally:
            tmp.unlink()

    def test_get_latest_snapshot_returns_macro_snapshot(self, mocker, sample_usd_inr_path, sample_cpi_path, sample_fii_path):
        mocker.patch("app.services.market_service.USD_INR_CSV", sample_usd_inr_path)
        mocker.patch("app.services.market_service.CPI_CSV", sample_cpi_path)
        mocker.patch("app.services.market_service.FII_CSV", sample_fii_path)
        svc = MarketService()
        snap = svc.get_latest_snapshot()
        assert isinstance(snap, MacroSnapshot)
        assert snap.usd_inr is not None
        assert snap.cpi is not None
        assert snap.fii_net_flow is not None
        assert snap.as_of_date is not None

    def test_get_latest_snapshot_empty_data(self, mocker):
        import pathlib
        import tempfile
        with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
            f.write("date,value\n")
            tmp = pathlib.Path(f.name)
        try:
            mocker.patch("app.services.market_service.USD_INR_CSV", tmp)
            mocker.patch("app.services.market_service.CPI_CSV", tmp)
            mocker.patch("app.services.market_service.FII_CSV", tmp)
            svc = MarketService()
            snap = svc.get_latest_snapshot()
            assert snap.usd_inr is None
            assert snap.cpi is None
            assert snap.fii_net_flow is None
        finally:
            tmp.unlink()


class TestNormalizeFiiDates:
    def test_empty_dataframe(self):
        df = pd.DataFrame()
        result = MarketService._normalize_fii_dates(df)
        assert result.empty

    def test_standard_date_column(self):
        df = pd.DataFrame({"date": ["2026-03-25"], "netValue": [-100]})
        result = MarketService._normalize_fii_dates(df)
        assert "date" in result.columns

    def test_timestamp_column(self):
        df = pd.DataFrame({"timestamp": ["25-Mar-2026"], "netValue": [-100]})
        result = MarketService._normalize_fii_dates(df)
        assert "date" in result.columns
        assert "timestamp" not in result.columns

    def test_date_column_rename_and_parse(self):
        df = pd.DataFrame({"Date": ["25-Mar-2026"], "netValue": [-100]})
        result = MarketService._normalize_fii_dates(df)
        assert "date" in result.columns
        assert pd.api.types.is_datetime64_any_dtype(result["date"])

    def test_parse_fii_date_format(self):
        df = pd.DataFrame({"date": ["25-Mar-2026", "26-Mar-2026"], "netValue": [-100, -200]})
        result = MarketService._normalize_fii_dates(df)
        assert str(result["date"].iloc[0]) == "2026-03-25 00:00:00"


class TestSafeFloat:
    def test_none(self):
        assert _safe_float(None) is None

    def test_float_value(self):
        assert _safe_float(42.5) == 42.5

    def test_int_value(self):
        assert _safe_float(42) == 42.0

    def test_string_number(self):
        assert _safe_float("42.5") == 42.5

    def test_invalid_string(self):
        assert _safe_float("abc") is None

    def test_empty_string(self):
        assert _safe_float("") is None
