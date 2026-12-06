"""Load tabular data from supported file formats."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

SUPPORTED_OPEN = {
    ".csv": "csv",
    ".parquet": "parquet",
    ".xlsx": "xlsx",
    ".xls": "xlsx",
    ".sas7bdat": "sas7bdat",
}

OPEN_FILTER = (
    "Data files (*.csv *.parquet *.xlsx *.xls *.sas7bdat);;"
    "CSV (*.csv);;Parquet (*.parquet);;"
    "Excel (*.xlsx *.xls);;SAS (*.sas7bdat);;All files (*.*)"
)


def detect_format(path: Path) -> str:
    ext = path.suffix.lower()
    if ext not in SUPPORTED_OPEN:
        raise ValueError(f"Unsupported file type: {ext}")
    return SUPPORTED_OPEN[ext]


def load_dataframe(path: Path) -> tuple[pd.DataFrame, str]:
    fmt = detect_format(path)
    if fmt == "csv":
        df = pd.read_csv(path)
    elif fmt == "parquet":
        df = pd.read_parquet(path)
    elif fmt == "xlsx":
        df = pd.read_excel(path, engine="openpyxl")
    elif fmt == "sas7bdat":
        try:
            import pyreadstat
        except ImportError as exc:
            raise ImportError(
                "pyreadstat is required for SAS7BDAT files. Install with: pip install pyreadstat"
            ) from exc
        df, _meta = pyreadstat.read_sas7bdat(str(path))
    else:
        raise ValueError(f"Unknown format: {fmt}")
    return df, fmt


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False)


def write_parquet(df: pd.DataFrame, path: Path) -> None:
    df.to_parquet(path, index=False)


def write_xlsx(df: pd.DataFrame, path: Path) -> None:
    df.to_excel(path, index=False, engine="openpyxl")