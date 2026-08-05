"""Target portfolio construction, as specified in STRATEGY.md section 2.3."""

import pandas as pd


def build_target_portfolio(
    scored_universe: pd.DataFrame,
    sector_col: str,
    portfolio_cfg: dict,
) -> pd.Series:
    """scored_universe must have columns: composite_score, <sector_col>,
    indexed by stock code. Returns target weights indexed by stock code.
    """
    top_n = portfolio_cfg["top_n"]
    max_position = portfolio_cfg["max_position_weight"]
    max_sector = portfolio_cfg["max_sector_weight"]

    ranked = scored_universe.sort_values("composite_score", ascending=False)
    selected: list[str] = []
    sector_counts: dict[str, int] = {}

    max_names_per_sector = max(1, int(max_sector / max_position))

    for code, row in ranked.iterrows():
        if len(selected) >= top_n:
            break
        sector = row[sector_col]
        if sector_counts.get(sector, 0) >= max_names_per_sector:
            continue
        selected.append(code)
        sector_counts[sector] = sector_counts.get(sector, 0) + 1

    if not selected:
        return pd.Series(dtype=float)

    weight = min(1.0 / len(selected), max_position)
    weights = pd.Series(weight, index=selected, name="target_weight")
    return weights


def diff_orders(
    current_weights: pd.Series,
    target_weights: pd.Series,
    min_trade_weight_delta: float,
) -> pd.DataFrame:
    all_codes = current_weights.index.union(target_weights.index)
    current = current_weights.reindex(all_codes, fill_value=0.0)
    target = target_weights.reindex(all_codes, fill_value=0.0)
    delta = target - current
    trades = delta[delta.abs() >= min_trade_weight_delta]
    return pd.DataFrame(
        {
            "current_weight": current.loc[trades.index],
            "target_weight": target.loc[trades.index],
            "delta_weight": trades,
            "side": trades.apply(lambda x: "buy" if x > 0 else "sell"),
        }
    ).sort_values("delta_weight")
