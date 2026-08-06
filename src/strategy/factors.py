"""Factor computation on a price panel.

All functions take a wide DataFrame indexed by date with one column per
symbol (close prices) and return a same-shaped (or date-indexed) DataFrame
of factor values.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def momentum(prices: pd.DataFrame, lookback_days: int, skip_days: int) -> pd.DataFrame:
    """12-1 style momentum: total return over `lookback_days`, excluding the
    most recent `skip_days` (to avoid short-term mean-reversion contamination).
    """
    lagged = prices.shift(skip_days)
    past = prices.shift(lookback_days + skip_days)
    return lagged / past - 1.0


def realized_volatility(prices: pd.DataFrame, lookback_days: int) -> pd.DataFrame:
    """Annualized realized volatility over a trailing window."""
    rets = prices.pct_change()
    return rets.rolling(lookback_days).std() * np.sqrt(252)


def zscore(df: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional (row-wise) z-score, robust to a row being all-NaN."""
    mean = df.mean(axis=1)
    std = df.std(axis=1).replace(0, np.nan)
    return df.sub(mean, axis=0).div(std, axis=0)


def composite_score(prices: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Combine momentum (higher is better) and low-volatility (lower vol is
    better, so we negate) into a single weighted z-score per stock per date.
    """
    mom_cfg = cfg["factors"]["momentum"]
    vol_cfg = cfg["factors"]["low_volatility"]

    mom = momentum(prices, mom_cfg["lookback_days"], mom_cfg["skip_days"])
    vol = realized_volatility(prices, vol_cfg["lookback_days"])

    mom_z = zscore(mom)
    low_vol_z = zscore(-vol)  # negate so higher score == lower volatility

    score = mom_cfg["weight"] * mom_z + vol_cfg["weight"] * low_vol_z
    return score
