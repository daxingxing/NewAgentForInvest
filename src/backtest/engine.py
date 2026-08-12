"""Minimal monthly-rebalance backtest engine. Not a full event-driven
simulator — intended to sanity-check the strategy's factor logic and
cost assumptions (docs/STRATEGY.md §7) before any paper/live trading.
"""
import pandas as pd


def run_backtest(rebalance_dates: list[str], target_weights_by_date: dict, prices: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """target_weights_by_date: {date: DataFrame[symbol, weight]} — the
    output of portfolio.construct.size_positions for each rebalance date.
    prices: symbol, date, close — daily prices covering the full backtest window.

    Returns a NAV series (date, nav) starting at 1.0, net of commission,
    stamp duty, and slippage per docs/STRATEGY.md §7.
    """
    costs = cfg["costs"]
    commission = costs["commission_pct_per_side"]
    stamp_duty = costs["stamp_duty_pct_sell_only"]
    slippage = costs["backtest_slippage_pct"]

    price_pivot = prices.pivot(index="date", columns="symbol", values="close").sort_index().ffill()
    all_dates = price_pivot.index.tolist()

    nav = 1.0
    holdings_weight = pd.Series(dtype=float)
    nav_rows = []

    for i, date in enumerate(all_dates):
        if date in target_weights_by_date:
            new_weights = target_weights_by_date[date].set_index("symbol")["weight"]
            turnover = (new_weights.reindex(holdings_weight.index.union(new_weights.index), fill_value=0)
                        - holdings_weight.reindex(new_weights.index.union(holdings_weight.index), fill_value=0)).abs().sum()
            trade_cost = turnover * (commission + slippage) + turnover / 2 * stamp_duty
            nav *= (1 - trade_cost)
            holdings_weight = new_weights

        if i > 0 and not holdings_weight.empty:
            prev_prices = price_pivot.iloc[i - 1]
            curr_prices = price_pivot.iloc[i]
            symbol_returns = (curr_prices / prev_prices - 1.0).reindex(holdings_weight.index).fillna(0.0)
            period_return = (holdings_weight * symbol_returns).sum()
            nav *= (1 + period_return)

        nav_rows.append({"date": date, "nav": nav})

    return pd.DataFrame(nav_rows)
