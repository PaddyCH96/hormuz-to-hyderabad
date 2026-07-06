import pathlib
import tempfile

import pandas as pd

from app.repositories.csv_repository import CsvRepository


class TestCsvRepository:
    def test_load_valid_csv(self, sample_brent_path):
        repo = CsvRepository(sample_brent_path, "brent")
        df, warnings = repo.load_all()
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 12
        assert len(warnings) == 0

    def test_load_with_date_parsing(self, sample_brent_path):
        repo = CsvRepository(sample_brent_path, "brent")
        df, warnings = repo.load_all(parse_dates=["date"])
        assert pd.api.types.is_datetime64_any_dtype(df["date"])

    def test_load_with_required_columns(self, sample_brent_path):
        repo = CsvRepository(sample_brent_path, "brent")
        df, warnings = repo.load_all(required_columns=["date", "brent_usd"])
        assert len(warnings) == 0

    def test_load_missing_required_column(self, sample_usd_inr_path):
        repo = CsvRepository(sample_usd_inr_path, "usd_inr")
        df, warnings = repo.load_all(required_columns=["date", "brent_usd"])
        assert len(warnings) == 1
        assert "brent_usd" in warnings[0]

    def test_load_missing_file(self):
        repo = CsvRepository("/nonexistent/path.csv", "missing")
        df, warnings = repo.load_all()
        assert isinstance(df, pd.DataFrame)
        assert df.empty

    def test_load_empty_csv(self, empty_csv_path):
        repo = CsvRepository(empty_csv_path, "empty")
        df, warnings = repo.load_all()
        assert df.empty

    def test_load_header_only_csv(self, header_only_path):
        repo = CsvRepository(header_only_path, "header_only")
        df, warnings = repo.load_all()
        assert df.empty
        assert list(df.columns) == ["date", "value"]

    def test_load_empty_method(self, sample_brent_path):
        repo = CsvRepository(sample_brent_path, "test")
        df, warnings = repo.load_empty()
        assert df.empty
        assert len(warnings) == 1
        assert "empty" in warnings[0]

    def test_path_property(self, sample_brent_path):
        repo = CsvRepository(sample_brent_path, "brent")
        assert repo.path == sample_brent_path

    def test_name_property(self, sample_brent_path):
        repo = CsvRepository(sample_brent_path, "brent")
        assert repo.name == "brent"

    def test_date_column_validation(self, sample_brent_path):
        repo = CsvRepository(sample_brent_path, "brent")
        df, warnings = repo.load_all(date_column="date")
        assert len(warnings) == 0

    def test_invalid_date_column_returns_warnings_or_empty(self, invalid_csv_path):
        repo = CsvRepository(invalid_csv_path, "invalid")
        df, warnings = repo.load_all(date_column="date")
        if not df.empty:
            assert len(warnings) > 0
        else:
            assert len(warnings) == 0 or not warnings

    def test_fii_csv_date_format(self, sample_fii_path):
        repo = CsvRepository(sample_fii_path, "fii")
        df, warnings = repo.load_all()
        assert len(df) == 1
        assert "netValue" in df.columns

    def test_special_characters_in_path(self):
        with tempfile.NamedTemporaryFile(suffix=".csv", delete=False, prefix="test file !@#") as f:
            f.write(b"date,value\n2026-01-01,100\n")
            path = pathlib.Path(f.name)
        try:
            repo = CsvRepository(path, "special")
            df, warnings = repo.load_all()
            assert len(df) == 1
        finally:
            path.unlink()
