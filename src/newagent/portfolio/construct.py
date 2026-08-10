"""Universe screening and target-portfolio construction.

Implements the rules in docs/STRATEGY.md sections 2 and 4: eligibility
filters, top-N score selection with a turnover-reducing hysteresis band,
and weight capping by position and sector.
"""

from __future__ import annotations

import pandas as pd


def build_universe(panel: pd.DataFrame, as_of_date: pd.Timestamp, config) -> list[str]:
    """Return the list of eligible symbols as of a given date."""
    snapshot = panel.loc[panel["date"] == as_of_date]
    if snapshot.empty:
        raise ValueError(f"no data for as_of_date={as_of_date}")

    eligible = snapshot["in_index"].astype(bool)
    if config.universe.exclude_st:
        eligible &= ~snapshot["is_st"].astype(bool)
    eligible &= snapshot["suspended_days"] <= 0

    liquidity_cutoff = snapshot["amount"].quantile(config.universe.liquidity_percentile_floor / 100)
    eligible &= snapshot["amount"] >= liquidity_cutoff

    history_days = panel.loc[panel["date"] <= as_of_date].groupby("symbol")["date"].nunique()
    eligible &= snapshot["symbol"].map(history_days).fillna(0) >= config.universe.min_history_days

    return sorted(snapshot.loc[eligible, "symbol"].tolist())


def _cap_position_weights(weights: pd.Series, cap: float) -> pd.Series:
    """Cap each weight at ``cap`` (exact "water-filling": positions that
    would exceed the cap are pinned to it, and the remaining budget is
    reallocated proportionally, by original weight, among the rest).
    Leftover that can't be placed (every position already at cap) is left
    uninvested (cash).

    Terminates in at most ``len(weights)`` iterations: each iteration
    either finishes or permanently moves at least one position from
    "active" to "capped".
    """
    total = weights.sum()
    result = pd.Series(0.0, index=weights.index)
    active = list(weights.index)
    remaining_total = total

    for _ in range(len(weights)):
        if not active:
            break
        active_sum = weights[active].sum()
        if active_sum <= 0:
            break
        scale = remaining_total / active_sum
        scaled = weights[active] * scale
        over = scaled[scaled > cap].index.tolist()
        if not over:
            result[active] = scaled
            break
        result[over] = cap
        remaining_total -= cap * len(over)
        active = [s for s in active if s not in over]

    return result


def _cap_sector_weights(weights: pd.Series, sectors: pd.Series, cap: float) -> pd.Series:
    """Scale down any sector whose total weight exceeds ``cap``. Excess is
    left uninvested rather than redistributed, so this never violates the
    position cap already applied."""
    weights = weights.copy()
    sector_totals = weights.groupby(sectors).sum()
    for sector, total in sector_totals.items():
        if total > cap:
            mask = sectors == sector
            weights[mask] = weights[mask] * (cap / total)
    return weights


def select_portfolio(
    scores: pd.DataFrame,
    universe: list[str],
    current_holdings: list[str],
    config,
) -> pd.Series:
    """Return target weights (indexed by symbol) for the next rebalance.

    ``scores`` must be indexed by symbol with a ``score`` and ``sector``
    column (the output of ``factors.compute.compute_composite``).
    """
    ranked = scores.loc[scores.index.intersection(universe)].sort_values(
        "score", ascending=False
    )
    ranked = ranked.assign(rank=range(1, len(ranked) + 1))

    band = int(config.portfolio.top_n * config.portfolio.hysteresis_multiplier)
    keep_held = [
        s for s in current_holdings if s in ranked.index and ranked.loc[s, "rank"] <= band
    ]
    remaining_slots = max(config.portfolio.top_n - len(keep_held), 0)
    new_candidates = [s for s in ranked.index if s not in keep_held][:remaining_slots]
    selected = (keep_held + new_candidates)[: config.portfolio.top_n]

    if not selected:
        return pd.Series(dtype=float)

    sub = ranked.loc[selected]
    investable = 1.0 - config.portfolio.cash_buffer

    shifted = sub["score"] - sub["score"].min() + 1e-6
    raw_weights = shifted / shifted.sum() * investable

    capped = _cap_position_weights(raw_weights, config.portfolio.max_position_weight)
    capped = _cap_sector_weights(capped, sub["sector"], config.portfolio.max_sector_weight)

    capped = capped[capped >= config.portfolio.min_position_weight]
    return capped.sort_values(ascending=False)
