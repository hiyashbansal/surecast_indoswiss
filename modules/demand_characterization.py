"""
demand_characterization.py – Compute demand statistics for a given SKU.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from pathlib import Path

DEMAND_CSV = Path(__file__).parent.parent / "data" / "synthetic_demand.csv"

_demand_cache: pd.DataFrame | None = None


def _load() -> pd.DataFrame:
    global _demand_cache
    if _demand_cache is None:
        df = pd.read_csv(DEMAND_CSV, parse_dates=["date"])
        _demand_cache = df
    return _demand_cache


def get_sku_list() -> list[str]:
    return sorted(_load()["sku"].unique().tolist())


def characterize(sku: str, as_of: str | None = None) -> dict:
    """
    Return demand statistics for a SKU.
    as_of: ISO date string – compute stats up to this date (default: last date in data).
    """
    df = _load()
    sku_df = df[df["sku"] == sku].copy().sort_values("date")

    if as_of:
        sku_df = sku_df[sku_df["date"] <= pd.Timestamp(as_of)]

    if sku_df.empty:
        raise ValueError(f"No data for SKU {sku}")

    # Last 30 days
    last_30 = sku_df.tail(30)["demand"]
    # Last 365 days
    last_365 = sku_df.tail(365)["demand"]

    mean_30 = float(last_30.mean())
    std_30 = float(last_30.std())
    cv_30 = std_30 / mean_30 if mean_30 > 0 else 0.0

    # Simple seasonality index: ratio of last-30-day mean to annual mean
    annual_mean = float(last_365.mean()) if len(last_365) > 0 else mean_30
    seasonality_index = mean_30 / annual_mean if annual_mean > 0 else 1.0

    # Rolling 30-day means for trend visualisation (last 180 days)
    rolling_df = sku_df.tail(180).copy()
    rolling_df["rolling_mean"] = rolling_df["demand"].rolling(30, min_periods=1).mean()

    return {
        "sku": sku,
        "mean": round(mean_30, 2),
        "std": round(std_30, 2),
        "cv": round(cv_30, 4),
        "seasonality_index": round(seasonality_index, 3),
        "min_30": float(last_30.min()),
        "max_30": float(last_30.max()),
        "annual_mean": round(annual_mean, 2),
        "rolling_df": rolling_df[["date", "demand", "rolling_mean"]],
    }
