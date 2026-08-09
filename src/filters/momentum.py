"""Momentum confirmation filter (Strategy §3.3) — timing gate applied
on top of the Value+Quality screen, never used on its own to select a
buy candidate.

Expects a DataFrame with columns:
  - symbol
  - price, ma_200d
  - relative_strength_60d (return vs. benchmark over the window)
"""

import pandas as pd


def filter_momentum(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    out = df.copy()

    above_ma = out["price"] > out["ma_200d"]
    positive_relative_strength = out["relative_strength_60d"] > 0

    return out[above_ma | positive_relative_strength].reset_index(drop=True)
