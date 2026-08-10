"""Minimal monthly-rebalance backtest.

This is intentionally simple: it rebalances at each month's first
available trading date, holds fixed weights until the next rebalance, and
ignores intra-month stop-losses/circuit-breaker action (those are
event-driven and covered separately by ``portfolio.risk`` — see
docs/STRATEGY.md section 7 for what a fuller backtest should add before
being relied on for real capital decisions).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from ..factors.compute import compute_composite
from ..portfolio.construct import build_universe, select_portfolio


def get_monthly_rebalance_dates(panel: pd.DataFrame) -> list[pd.Timestamp]:
    dates = pd.Series(sorted(panel["date"].unique()))
    first_of_month = dates.groupby(dates.dt.to_period("M")).min()
    return list(first_of_month.sort_values())


def run_backtest(panel: pd.DataFrame, config) -> dict:
    rebalance_dates = get_monthly_rebalance_dates(panel)
    if len(rebalance_dates) < 2:
        raise ValueError("need at least 2 monthly rebalance dates to backtest")

    nav = 1.0
    nav_history = []
    turnover_history = []
    weights = pd.Series(dtype=float)

    for i, date in enumerate(rebalance_dates):
        universe = build_universe(panel, date, config)
        scores = compute_composite(panel, date, config.factor_weights, config.factors.winsorize_pct)
        target_weights = select_portfolio(scores, universe, list(weights.index), config)

        all_symbols = weights.index.union(target_weights.index)
        turnover = (
            target_weights.reindex(all_symbols, fill_value=0.0)
            - weights.reindex(all_symbols, fill_value=0.0)
        ).abs().sum() / 2
        turnover_history.append({"date": date, "turnover": turnover})

        weights = target_weights
        nav_history.append({"date": date, "nav": nav})

        if i + 1 < len(rebalance_dates):
            next_date = rebalance_dates[i + 1]
            start_px = panel.loc[panel["date"] == date].set_index("symbol")["close"]
            end_px = panel.loc[panel["date"] == next_date].set_index("symbol")["close"]
            period_return = (end_px / start_px - 1).reindex(weights.index).fillna(0.0)
            portfolio_return = (weights * period_return).sum()
            nav *= 1 + portfolio_return

    nav_history.append({"date": rebalance_dates[-1] + pd.Timedelta(days=1), "nav": nav})
    nav_series = pd.DataFrame(nav_history).set_index("date")["nav"]

    return {
        "nav_history": nav_series,
        "turnover_history": pd.DataFrame(turnover_history).set_index("date")["turnover"],
        "summary": summarize(nav_series),
    }


def summarize(nav_series: pd.Series) -> dict:
    returns = nav_series.pct_change().dropna()
    if returns.empty:
        return {"periods": 0}

    periods_per_year = 12  # monthly rebalance cadence
    total_return = nav_series.iloc[-1] / nav_series.iloc[0] - 1
    years = len(returns) / periods_per_year
    cagr = (nav_series.iloc[-1] / nav_series.iloc[0]) ** (1 / years) - 1 if years > 0 else float("nan")
    vol = returns.std(ddof=0) * np.sqrt(periods_per_year)
    sharpe = (returns.mean() * periods_per_year) / vol if vol else float("nan")
    running_peak = nav_series.cummax()
    max_drawdown = ((nav_series - running_peak) / running_peak).min()

    return {
        "periods": len(returns),
        "total_return": total_return,
        "cagr": cagr,
        "annualized_vol": vol,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown,
    }
