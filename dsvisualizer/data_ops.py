"""Filter, sort, and deduplicate operations on DataFrames."""

from __future__ import annotations

import re
from typing import Literal

import numpy as np
import pandas as pd

Operator = Literal["=", "!=", ">", ">=", "<", "<=", "like"]

OPERATORS: list[Operator] = ["=", "!=", ">", ">=", "<", "<=", "like"]


def _like_to_regex(pattern: str) -> str:
    """Translate SQL-style % wildcards to a regex."""
    escaped = re.escape(pattern).replace("%", ".*")
    return f"^{escaped}$"


def apply_filter(df: pd.DataFrame, column: str, operator: Operator, value: str) -> pd.DataFrame:
    if column not in df.columns:
        raise ValueError(f"Column not found: {column}")

    series = df[column]
    empty_mask = series.isna()
    str_series = series.astype(str)
    value_str = value.strip()

    if operator == "like":
        regex = _like_to_regex(value_str)
        mask = str_series.str.match(regex, na=False)
        return df.loc[mask].reset_index(drop=True)

    numeric_col = pd.to_numeric(series, errors="coerce")
    numeric_val = pd.to_numeric(pd.Series([value_str]), errors="coerce").iloc[0]

    if operator in (">", ">=", "<", "<=") and pd.notna(numeric_val):
        col = numeric_col
        val = float(numeric_val)
        if operator == ">":
            mask = col > val
        elif operator == ">=":
            mask = col >= val
        elif operator == "<":
            mask = col < val
        else:
            mask = col <= val
        mask = mask.fillna(False)
        return df.loc[mask].reset_index(drop=True)

    if operator == "=":
        if value_str.lower() in ("", "nan", "none", "null"):
            mask = empty_mask
        else:
            mask = (str_series == value_str) | (
                pd.notna(numeric_col) & pd.notna(numeric_val) & (numeric_col == numeric_val)
            )
        return df.loc[mask].reset_index(drop=True)

    if operator == "!=":
        if value_str.lower() in ("", "nan", "none", "null"):
            mask = ~empty_mask
        else:
            mask = (str_series != value_str) & ~(
                pd.notna(numeric_col) & pd.notna(numeric_val) & (numeric_col == numeric_val)
            )
        return df.loc[mask].reset_index(drop=True)

    if operator in (">", ">=", "<", "<="):
        col = numeric_col
        val = float(numeric_val) if pd.notna(numeric_val) else np.nan
        if pd.isna(val):
            return df.iloc[0:0].copy()
        if operator == ">":
            mask = col > val
        elif operator == ">=":
            mask = col >= val
        elif operator == "<":
            mask = col < val
        else:
            mask = col <= val
        mask = mask.fillna(False)
        return df.loc[mask].reset_index(drop=True)

    raise ValueError(f"Unsupported operator: {operator}")


def remove_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    return df.drop_duplicates().reset_index(drop=True)


def sort_dataframe(df: pd.DataFrame, columns: list[str], ascending: list[bool]) -> pd.DataFrame:
    if not columns:
        return df
    for col in columns:
        if col not in df.columns:
            raise ValueError(f"Column not found: {col}")
    return df.sort_values(by=columns, ascending=ascending, kind="mergesort").reset_index(drop=True)