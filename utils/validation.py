from typing import Any, List, Optional

import pandas as pd


def validate_dataframe(
    df: pd.DataFrame,
    name: str,
    required_columns: Optional[List[str]] = None,
    allow_empty: bool = False,
    date_column: Optional[str] = None,
) -> List[str]:
    warnings = []

    if df is None or (not isinstance(df, pd.DataFrame)):
        warnings.append(f"{name}: data is None or not a DataFrame")
        return warnings

    if df.empty:
        if not allow_empty:
            warnings.append(f"{name}: dataset is empty")
        return warnings

    if required_columns:
        missing_cols = [c for c in required_columns if c not in df.columns]
        if missing_cols:
            warnings.append(
                f"{name}: missing required columns: {', '.join(missing_cols)}"
            )

    if date_column and date_column in df.columns:
        try:
            if not pd.api.types.is_datetime64_any_dtype(df[date_column]):
                df[date_column] = pd.to_datetime(df[date_column], errors="coerce")
            na_dates = df[date_column].isna().sum()
            if na_dates > 0:
                warnings.append(
                    f"{name}: {na_dates} rows with invalid dates in '{date_column}'"
                )
        except Exception as e:
            warnings.append(f"{name}: date parsing failed for '{date_column}': {e}")

    return warnings


def safe_read_csv(
    path: Any, name: str, parse_dates: Optional[List[str]] = None, **kwargs
) -> pd.DataFrame:
    try:
        import pathlib
        p = pathlib.Path(path)
        if not p.is_file():
            print(f"[WARNING] {name}: file not found at {p}, returning empty DataFrame")
            return pd.DataFrame()

        df = pd.read_csv(p, parse_dates=parse_dates, **kwargs)
        return df
    except Exception as e:
        print(f"[WARNING] {name}: failed to read CSV: {e}, returning empty DataFrame")
        return pd.DataFrame()
