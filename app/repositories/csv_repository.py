from typing import Optional

import pandas as pd

from utils.validation import safe_read_csv, validate_dataframe


class CsvRepository:
    def __init__(self, file_path, name: str):
        self._path = file_path
        self._name = name

    def load_all(
        self,
        parse_dates: Optional[list[str]] = None,
        required_columns: Optional[list[str]] = None,
        date_column: Optional[str] = None,
        **kwargs,
    ) -> pd.DataFrame:
        df = safe_read_csv(self._path, self._name, parse_dates=parse_dates, **kwargs)
        warnings = validate_dataframe(
            df,
            self._name,
            required_columns=required_columns,
            allow_empty=True,
            date_column=date_column,
        )
        return df, warnings

    def load_empty(self) -> tuple[pd.DataFrame, list[str]]:
        return pd.DataFrame(), [f"{self._name}: repository returned empty"]

    @property
    def path(self):
        return self._path

    @property
    def name(self):
        return self._name
