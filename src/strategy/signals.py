"""Turn factor scores into target portfolio weights.

Selection: rank by composite score, keep the top N eligible names.
Weighting: equal-weight or inverse-volatility (risk parity-lite).
Eligibility filters (ST/suspended/insufficient history) are applied by the
caller before scores reach this module -- ineligible names should already
be NaN in `scores`.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def select_top_n(scores: pd.Series, top_n: int) -> pd.Index:
    """Return the symbols of the top-N scoring, non-NaN names on one date."""
    ranked = scores.dropna().sort_values(ascending=False)
    return ranked.index[:top_n]


def weight_positions(selected: pd.Index, vol: pd.Series, scheme: str) -> pd.Series:
    """Compute target weights (summing to 1.0) for the selected names.

    scheme: "equal" -> 1/N each.
            "inverse_volatility" -> weight proportional to 1/vol, so lower
            volatility names get a larger allocation (risk-balancing).
    """
    if len(selected) == 0:
        return pd.Series(dtype=float)

    if scheme == "equal":
        w = pd.Series(1.0, index=selected)
    elif scheme == "inverse_volatility":
        v = vol.reindex(selected).clip(lower=1e-4)
        w = 1.0 / v
    else:
        raise ValueError(f"Unknown weighting_scheme: {scheme}")

    return w / w.sum()


def apply_position_caps(weights: pd.Series, max_position_weight: float) -> pd.Series:
    """Cap any single position at `max_position_weight` and redistribute the
    excess proportionally across the uncapped names. A few iterations are
    enough to converge since redistribution can push other names over cap.
    """
    w = weights.copy()
    for _ in range(10):
        over = w[w > max_position_weight]
        if over.empty:
            break
        excess = (over - max_position_weight).sum()
        w[over.index] = max_position_weight
        under = w[w < max_position_weight]
        if under.empty:
            break
        w[under.index] += excess * (under / under.sum())
    return w


def apply_sector_caps(weights: pd.Series, sector_map: pd.Series, max_sector_weight: float) -> pd.Series:
    """Cap aggregate weight per sector, redistributing excess to other sectors
    proportionally to their current weight.
    """
    w = weights.copy()
    for _ in range(10):
        sector_totals = w.groupby(sector_map.reindex(w.index)).sum()
        breached = sector_totals[sector_totals > max_sector_weight]
        if breached.empty:
            break
        total_excess = 0.0
        for sector, total in breached.items():
            names = w.index[sector_map.reindex(w.index) == sector]
            scale = max_sector_weight / total
            excess = (w[names] * (1 - scale)).sum()
            w[names] *= scale
            total_excess += excess
        room = w.index[sector_map.reindex(w.index).map(
            lambda s: s not in breached.index)]
        if len(room) == 0 or total_excess == 0:
            break
        w[room] += total_excess * (w[room] / w[room].sum())
    return w


def build_target_weights(scores_row: pd.Series, vol_row: pd.Series, sector_map: pd.Series,
                          cfg: dict) -> pd.Series:
    """End-to-end: select top-N by score, weight, then apply risk caps."""
    sel_cfg = cfg["selection"]
    risk_cfg = cfg["risk"]

    selected = select_top_n(scores_row, sel_cfg["top_n"])
    weights = weight_positions(selected, vol_row, sel_cfg["weighting_scheme"])
    weights = apply_position_caps(weights, risk_cfg["max_position_weight"])
    if sector_map is not None:
        weights = apply_sector_caps(weights, sector_map, risk_cfg["max_sector_weight"])
    return weights
