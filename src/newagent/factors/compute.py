"""Factor computation: value, quality, momentum, growth -> composite score.

All functions operate on a single-date cross-section unless noted
otherwise. Momentum needs price history, so it takes the full panel plus an
as-of date.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def winsorize_zscore(series: pd.Series, pct: float) -> pd.Series:
    """Clip at the [pct, 1-pct] quantiles, then z-score.

    Returns 0 for every entry when the series has no variance (e.g. a
    universe of size 1), rather than dividing by zero.
    """
    lower, upper = series.quantile(pct), series.quantile(1 - pct)
    clipped = series.clip(lower, upper)
    std = clipped.std(ddof=0)
    if not std or np.isnan(std):
        return pd.Series(0.0, index=series.index)
    return (clipped - clipped.mean()) / std


def compute_value(snapshot: pd.DataFrame, winsorize_pct: float) -> pd.Series:
    inv_pe = winsorize_zscore((1.0 / snapshot["pe"]).replace([np.inf, -np.inf], np.nan).fillna(0), winsorize_pct)
    inv_pb = winsorize_zscore((1.0 / snapshot["pb"]).replace([np.inf, -np.inf], np.nan).fillna(0), winsorize_pct)
    return ((inv_pe + inv_pb) / 2).rename("value")


def compute_quality(snapshot: pd.DataFrame, winsorize_pct: float) -> pd.Series:
    roe_z = winsorize_zscore(snapshot["roe"], winsorize_pct)
    debt_z = winsorize_zscore(-snapshot["debt_equity"], winsorize_pct)
    return ((roe_z + debt_z) / 2).rename("quality")


def compute_growth(snapshot: pd.DataFrame, winsorize_pct: float) -> pd.Series:
    rev_z = winsorize_zscore(snapshot["rev_growth"], winsorize_pct)
    profit_z = winsorize_zscore(snapshot["profit_growth"], winsorize_pct)
    return ((rev_z + profit_z) / 2).rename("growth")


def compute_momentum(
    panel: pd.DataFrame,
    as_of_date: pd.Timestamp,
    winsorize_pct: float,
    lookback_days: int = 126,
    skip_days: int = 21,
) -> pd.Series:
    """6-month return excluding the most recent month, cross-sectionally z-scored.

    ``lookback_days``/``skip_days`` default to ~6 trading months / ~1
    trading month.
    """
    dates = sorted(panel.loc[panel["date"] <= as_of_date, "date"].unique())
    if len(dates) < lookback_days + 1:
        return pd.Series(0.0, index=panel.loc[panel["date"] == as_of_date, "symbol"].unique(), name="momentum")

    start_date = dates[-(lookback_days + 1)]
    end_date = dates[-(skip_days + 1)] if len(dates) > skip_days else dates[-1]

    start_px = panel.loc[panel["date"] == start_date].set_index("symbol")["close"]
    end_px = panel.loc[panel["date"] == end_date].set_index("symbol")["close"]

    ret = (end_px / start_px - 1).dropna()
    return winsorize_zscore(ret, winsorize_pct).rename("momentum")


def compute_composite(
    panel: pd.DataFrame,
    as_of_date: pd.Timestamp,
    weights: dict,
    winsorize_pct: float,
) -> pd.DataFrame:
    """Compute the composite factor score for every symbol as of a given date.

    Returns a DataFrame indexed by symbol with columns for each factor
    family plus ``score`` (the weighted composite).
    """
    snapshot = panel.loc[panel["date"] == as_of_date].set_index("symbol")
    if snapshot.empty:
        raise ValueError(f"no data for as_of_date={as_of_date}")

    value = compute_value(snapshot, winsorize_pct)
    quality = compute_quality(snapshot, winsorize_pct)
    growth = compute_growth(snapshot, winsorize_pct)
    momentum = compute_momentum(panel, as_of_date, winsorize_pct)

    factors = pd.concat([value, quality, momentum, growth], axis=1).fillna(0.0)
    factors["score"] = (
        factors["value"] * weights["value"]
        + factors["quality"] * weights["quality"]
        + factors["momentum"] * weights["momentum"]
        + factors["growth"] * weights["growth"]
    )
    factors["sector"] = snapshot["sector"]
    return factors.sort_values("score", ascending=False)
