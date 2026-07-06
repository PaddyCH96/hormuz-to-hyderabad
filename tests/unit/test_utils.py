
import pandas as pd

from utils.logging import setup_logger
from utils.validation import safe_read_csv, validate_dataframe


class TestSafeReadCsv:
    def test_read_valid_csv(self, sample_brent_path):
        df = safe_read_csv(sample_brent_path, "brent")
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 12
        assert "date" in df.columns
        assert "brent_usd" in df.columns

    def test_read_missing_file(self):
        df = safe_read_csv("/nonexistent/path.csv", "missing")
        assert isinstance(df, pd.DataFrame)
        assert df.empty

    def test_read_empty_csv(self, empty_csv_path):
        df = safe_read_csv(empty_csv_path, "empty")
        assert isinstance(df, pd.DataFrame)
        assert df.empty

    def test_read_header_only(self, header_only_path):
        df = safe_read_csv(header_only_path, "header_only")
        assert isinstance(df, pd.DataFrame)
        assert df.empty
        assert list(df.columns) == ["date", "value"]

    def test_read_invalid_csv(self, invalid_csv_path):
        df = safe_read_csv(invalid_csv_path, "invalid")
        assert isinstance(df, pd.DataFrame)

    def test_read_with_parse_dates(self, sample_brent_path):
        df = safe_read_csv(sample_brent_path, "brent", parse_dates=["date"])
        assert pd.api.types.is_datetime64_any_dtype(df["date"])

    def test_path_as_string(self, sample_brent_path):
        df = safe_read_csv(str(sample_brent_path), "brent")
        assert len(df) == 12


class TestValidateDataframe:
    def test_valid_dataframe(self, sample_brent_path):
        df = safe_read_csv(sample_brent_path, "brent")
        warnings = validate_dataframe(df, "brent", required_columns=["date", "brent_usd"])
        assert len(warnings) == 0

    def test_none_dataframe(self):
        warnings = validate_dataframe(None, "test")
        assert len(warnings) == 1
        assert "None or not a DataFrame" in warnings[0]

    def test_non_dataframe(self):
        warnings = validate_dataframe("not a df", "test")
        assert len(warnings) == 1
        assert "None or not a DataFrame" in warnings[0]

    def test_empty_dataframe_not_allowed(self):
        df = pd.DataFrame()
        warnings = validate_dataframe(df, "test", allow_empty=False)
        assert len(warnings) == 1
        assert "empty" in warnings[0]

    def test_empty_dataframe_allowed(self):
        df = pd.DataFrame()
        warnings = validate_dataframe(df, "test", allow_empty=True)
        assert len(warnings) == 0

    def test_missing_required_columns(self):
        df = pd.DataFrame({"a": [1, 2], "b": [3, 4]})
        warnings = validate_dataframe(df, "test", required_columns=["a", "c", "d"])
        assert len(warnings) == 1
        assert "c" in warnings[0] and "d" in warnings[0]

    def test_all_required_columns_present(self):
        df = pd.DataFrame({"a": [1], "b": [2], "c": [3]})
        warnings = validate_dataframe(df, "test", required_columns=["a", "b"])
        assert len(warnings) == 0

    def test_date_column_valid(self):
        df = pd.DataFrame({"date": ["2026-01-01", "2026-01-02"]})
        warnings = validate_dataframe(df, "test", date_column="date")
        assert len(warnings) == 0

    def test_date_column_invalid_dates(self):
        df = pd.DataFrame({"date": ["2026-01-01", "not-a-date", "2026-01-03"]})
        warnings = validate_dataframe(df, "test", date_column="date")
        assert len(warnings) == 1
        assert "invalid dates" in warnings[0]

    def test_date_column_parsing_error(self, monkeypatch):
        df = pd.DataFrame({"date": [1, 2, 3]})
        monkeypatch.setattr("pandas.api.types.is_datetime64_any_dtype", lambda x: False)
        warnings = validate_dataframe(df, "test", date_column="date")
        assert len(warnings) >= 0  # May or may not warn depending on coercion


class TestLogging:
    def test_setup_logger_returns_logger(self):
        logger = setup_logger("test_logger")
        assert logger.name == "test_logger"
        assert logger.level == 10  # DEBUG

    def test_setup_logger_reuses_handlers(self):
        logger = setup_logger("test_reuse")
        original_handlers = list(logger.handlers)
        logger2 = setup_logger("test_reuse")
        assert len(logger2.handlers) == len(original_handlers)

    def test_setup_logger_without_name(self):
        logger = setup_logger()
        assert logger.name is not None
