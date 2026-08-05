"""Cross-sectional factor scoring, as specified in STRATEGY.md section 2.2."""

import numpy as np
import pandas as pd


def winsorize(series: pd.Series, pct: float) -> pd.Series:
    lower, upper = series.quantile(pct), series.quantile(1 - pct)
    return series.clip(lower, upper)


def zscore(series: pd.Series) -> pd.Series:
    std = series.std(ddof=0)
    if std == 0 or np.isnan(std):
        return pd.Series(0.0, index=series.index)
    return (series - series.mean()) / std


def compute_composite_score(universe: pd.DataFrame, factor_cfg: dict) -> pd.Series:
    """universe must contain raw columns: pe_ttm, pb, roe_ttm, debt_to_asset,
    mom_6m_skip_1m, vol_60d — one row per stock, indexed by stock code.
    """
    pct = factor_cfg["winsorize_pct"]

    value_z = (
        zscore(winsorize((1 / universe["pe_ttm"]).replace([np.inf, -np.inf], np.nan), pct))
        + zscore(winsorize((1 / universe["pb"]).replace([np.inf, -np.inf], np.nan), pct))
    ) / 2
    quality_z = (
        zscore(winsorize(universe["roe_ttm"], pct))
        + zscore(winsorize(-universe["debt_to_asset"], pct))
    ) / 2
    momentum_z = zscore(winsorize(universe["mom_6m_skip_1m"], pct))
    low_vol_z = zscore(winsorize(-universe["vol_60d"], pct))

    weights = {
        "value": factor_cfg["value"]["weight"],
        "quality": factor_cfg["quality"]["weight"],
        "momentum": factor_cfg["momentum"]["weight"],
        "low_volatility": factor_cfg["low_volatility"]["weight"],
    }

    composite = (
        weights["value"] * value_z.fillna(0)
        + weights["quality"] * quality_z.fillna(0)
        + weights["momentum"] * momentum_z.fillna(0)
        + weights["low_volatility"] * low_vol_z.fillna(0)
    )
    return composite.rename("composite_score")
