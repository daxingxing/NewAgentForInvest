"""Portfolio construction: eligibility filtering, ranking, position
sizing with caps, and hysteresis for existing holdings. Per
docs/STRATEGY.md §4-5.
"""
import pandas as pd


def filter_eligible(scored: pd.DataFrame, flags: pd.DataFrame, liquidity: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """scored: output of compute_composite_score.
    flags: symbol, is_st, is_suspended.
    liquidity: symbol, avg_daily_turnover_cny, history_days.
    """
    df = scored.merge(flags, on="symbol", how="left").merge(liquidity, on="symbol", how="left")
    universe_cfg = cfg["universe"]

    eligible = df[
        (~df["is_st"].fillna(False))
        & (~df["is_suspended"].fillna(False))
        & (df["history_days"].fillna(0) >= universe_cfg["min_history_days"])
        & (df["avg_daily_turnover_cny"].fillna(0) >= universe_cfg["min_avg_daily_turnover_cny"])
    ]
    return eligible.sort_values("composite_score", ascending=False).reset_index(drop=True)


def select_with_hysteresis(eligible: pd.DataFrame, current_holdings: set[str], cfg: dict) -> list[str]:
    """Apply the hold band from docs/STRATEGY.md §5: an existing holding
    is not sold on marginal rank drift, only when it falls below
    drop_rank_threshold.
    """
    port_cfg = cfg["portfolio"]
    top_n = port_cfg["top_n"]
    drop_threshold = port_cfg["hysteresis"]["drop_rank_threshold"]

    ranked_symbols = eligible["symbol"].tolist()
    rank_of = {s: i + 1 for i, s in enumerate(ranked_symbols)}

    selected = list(ranked_symbols[:top_n])
    for symbol in current_holdings:
        rank = rank_of.get(symbol)
        if rank is not None and rank <= drop_threshold and symbol not in selected:
            selected.append(symbol)

    return selected[: max(top_n, len(selected))]


def size_positions(eligible: pd.DataFrame, selected: list[str], cfg: dict) -> pd.DataFrame:
    """Score-weighted sizing with per-position and sector caps, capped
    weight redistributed pro-rata to remaining eligible names.
    """
    port_cfg = cfg["portfolio"]
    max_pos = port_cfg["max_position_weight"]
    max_sector = port_cfg["max_sector_weight"]
    cash_buffer = port_cfg["min_cash_buffer"]
    investable = 1.0 - cash_buffer

    pool = eligible[eligible["symbol"].isin(selected)].copy()
    pool["raw_score"] = pool["composite_score"] - pool["composite_score"].min() + 1e-6
    pool["weight"] = pool["raw_score"] / pool["raw_score"].sum() * investable

    # Iteratively cap positions and redistribute excess.
    for _ in range(20):
        over = pool["weight"] > max_pos
        if not over.any():
            break
        excess = (pool.loc[over, "weight"] - max_pos).sum()
        pool.loc[over, "weight"] = max_pos
        under = ~over
        if not under.any():
            break
        pool.loc[under, "weight"] += excess * (pool.loc[under, "weight"] / pool.loc[under, "weight"].sum())

    if "sector" in pool.columns:
        for _ in range(20):
            sector_weights = pool.groupby("sector")["weight"].sum()
            offending = sector_weights[sector_weights > max_sector]
            if offending.empty:
                break
            for sector, total in offending.items():
                scale = max_sector / total
                pool.loc[pool["sector"] == sector, "weight"] *= scale
            deficit = investable - pool["weight"].sum()
            other_mask = ~pool["sector"].isin(offending.index)
            if other_mask.any() and deficit > 0:
                pool.loc[other_mask, "weight"] += deficit * (
                    pool.loc[other_mask, "weight"] / pool.loc[other_mask, "weight"].sum()
                )

    return pool[["symbol", "weight"]].sort_values("weight", ascending=False).reset_index(drop=True)


def diff_orders(current: pd.DataFrame, target: pd.DataFrame, nav: float, prices: pd.DataFrame) -> pd.DataFrame:
    """current: symbol, shares. target: symbol, weight. prices: symbol, close.

    Returns orders: symbol, side, shares (rounded to board lots of 100).
    """
    price_map = prices.set_index("symbol")["close"].astype(float)
    current_map = current.set_index("symbol")["shares"].astype(float) if not current.empty else pd.Series(dtype=float)

    rows = []
    all_symbols = set(target["symbol"]) | set(current_map.index)
    target_weight = target.set_index("symbol")["weight"] if not target.empty else pd.Series(dtype=float)

    for symbol in all_symbols:
        price = price_map.get(symbol)
        if price is None or price <= 0:
            continue
        target_value = target_weight.get(symbol, 0.0) * nav
        target_shares = round(target_value / price / 100) * 100
        current_shares = current_map.get(symbol, 0.0)
        delta = target_shares - current_shares
        if delta == 0:
            continue
        rows.append(
            {
                "symbol": symbol,
                "side": "buy" if delta > 0 else "sell",
                "shares": abs(int(delta)),
            }
        )
    return pd.DataFrame(rows)
