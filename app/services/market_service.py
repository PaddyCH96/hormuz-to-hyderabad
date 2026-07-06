from typing import Optional

import pandas as pd

from app.models import MacroSnapshot
from app.repositories import CsvRepository
from config.paths import CPI_CSV, FII_CSV, USD_INR_CSV


class MarketService:
    def __init__(self):
        self._usd_inr_repo = CsvRepository(USD_INR_CSV, "usd_inr")
        self._cpi_repo = CsvRepository(CPI_CSV, "india_cpi")
        self._fii_repo = CsvRepository(FII_CSV, "fii_flows")

    def load_macro_data(self) -> dict[str, pd.DataFrame]:
        usd_inr, usd_warnings = self._usd_inr_repo.load_all(parse_dates=["date"])
        cpi, cpi_warnings = self._cpi_repo.load_all(parse_dates=["date"])
        fii, fii_warnings = self._fii_repo.load_all()

        all_warnings = usd_warnings + cpi_warnings + fii_warnings

        fii = self._normalize_fii_dates(fii)

        return {
            "usd_inr": usd_inr,
            "cpi": cpi,
            "fii": fii,
            "warnings": all_warnings,
        }

    def get_latest_snapshot(self) -> MacroSnapshot:
        data = self.load_macro_data()
        usd_inr = data["usd_inr"]
        cpi = data["cpi"]
        fii = data["fii"]

        usd_val = None
        cpi_val = None
        fii_val = None
        as_of = None

        if not usd_inr.empty:
            row = usd_inr.iloc[-1]
            usd_val = _safe_float(row.get("usd_inr"))
            as_of = row.get("date")

        if not cpi.empty:
            row = cpi.iloc[-1]
            cpi_val = _safe_float(row.get("cpi"))
            if as_of is None:
                as_of = row.get("date")

        if not fii.empty:
            row = fii.iloc[-1]
            fii_val = _safe_float(row.get("netValue", row.get("Net Value")))
            if as_of is None:
                as_of = row.get("date")

        return MacroSnapshot(
            usd_inr=usd_val,
            cpi=cpi_val,
            fii_net_flow=fii_val,
            as_of_date=as_of,
        )

    @staticmethod
    def _normalize_fii_dates(fii: pd.DataFrame) -> pd.DataFrame:
        if fii.empty:
            return fii
        date_col = None
        for col in ["date", "timestamp", "Date"]:
            if col in fii.columns:
                date_col = col
                break
        if date_col and date_col != "date":
            fii = fii.rename(columns={date_col: "date"})
        if "date" in fii.columns and not pd.api.types.is_datetime64_any_dtype(fii["date"]):
            try:
                fii["date"] = pd.to_datetime(fii["date"], format="%d-%b-%Y", errors="coerce")
            except Exception:
                fii["date"] = pd.to_datetime(fii["date"], errors="coerce")
        return fii


def _safe_float(val) -> Optional[float]:
    if val is None:
        return None
    try:
        return float(val)
    except (ValueError, TypeError):
        return None
