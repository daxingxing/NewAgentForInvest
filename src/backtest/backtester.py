"""Vectorized-ish monthly-rebalance backtester.

Deliberately simple (loop over rebalance dates, not full event-driven) --
this is sufficient for a monthly-rebalance, long-only rotation strategy and
keeps the code auditable. Not suitable for intraday or high-turnover
strategies without a rewrite.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.strategy.factors import composite_score, realized_volatility
from src.strategy.signals import build_target_weights
from src.risk.risk_manager import apply_risk_overlay, compute_drawdown


def _rebalance_dates(index: pd.DatetimeIndex, day_of_month: int) -> list:
    dates = []
    seen_months = set()
    for d in index:
        key = (d.year, d.month)
        if key not in seen_months:
            seen_months.add(key)
            dates.append(d)
    return dates


def run_backtest(prices: pd.DataFrame, sector_map: pd.Series, cfg: dict) -> dict:
    """Run the backtest and return a dict with the equity curve, weights
    history, and turnover/cost history.
    """
    bt_cfg = cfg["backtest"]
    cost_cfg = cfg["costs"]
    risk_cfg = cfg["risk"]

    prices = prices.loc[bt_cfg["start_date"]:bt_cfg["end_date"]]
    scores = composite_score(prices, cfg)
    vol = realized_volatility(prices, cfg["factors"]["low_volatility"]["lookback_days"])
    rebal_dates = _rebalance_dates(prices.index, cfg["rebalance"]["day_of_month"])

    daily_rets = prices.pct_change().fillna(0.0)

    equity = bt_cfg["initial_capital"]
    equity_curve = pd.Series(index=prices.index, dtype=float)
    weights_history = {}
    turnover_history = {}

    current_weights = pd.Series(dtype=float)
    prior_equity_curve = pd.Series([equity], index=[prices.index[0]])

    one_way_cost = (cost_cfg["commission_bps"] + cost_cfg["slippage_bps"]) / 10000.0
    sell_cost = one_way_cost + cost_cfg["stamp_duty_bps"] / 10000.0

    for i, date in enumerate(prices.index):
        if date in rebal_dates:
            score_row = scores.loc[date]
            vol_row = vol.loc[date]

            realized_portfolio_vol = np.nan
            lookback = prior_equity_curve.tail(60)
            if len(lookback) > 5:
                port_rets = lookback.pct_change().dropna()
                if len(port_rets) > 1:
                    realized_portfolio_vol = port_rets.std() * np.sqrt(252)

            dd = compute_drawdown(prior_equity_curve).iloc[-1] if len(prior_equity_curve) else 0.0

            target = build_target_weights(score_row, vol_row, sector_map, cfg)
            scaled, cash_weight = apply_risk_overlay(target, realized_portfolio_vol, dd, cfg)

            turnover = (scaled.reindex(current_weights.index.union(scaled.index), fill_value=0)
                        - current_weights.reindex(current_weights.index.union(scaled.index), fill_value=0)
                        ).abs().sum()
            buys = (scaled.reindex(current_weights.index.union(scaled.index), fill_value=0)
                    - current_weights.reindex(current_weights.index.union(scaled.index), fill_value=0)
                    ).clip(lower=0).sum()
            sells = (current_weights.reindex(current_weights.index.union(scaled.index), fill_value=0)
                     - scaled.reindex(current_weights.index.union(scaled.index), fill_value=0)
                     ).clip(lower=0).sum()
            cost = buys * one_way_cost + sells * sell_cost
            equity *= (1 - cost)

            current_weights = scaled
            weights_history[date] = current_weights
            turnover_history[date] = turnover

        day_ret = (daily_rets.loc[date].reindex(current_weights.index).fillna(0.0)
                   * current_weights).sum()
        equity *= (1 + day_ret)
        equity_curve.loc[date] = equity
        prior_equity_curve = equity_curve.loc[:date].dropna()

    return {
        "equity_curve": equity_curve,
        "weights_history": weights_history,
        "turnover_history": pd.Series(turnover_history),
    }


def performance_summary(equity_curve: pd.Series) -> dict:
    rets = equity_curve.pct_change().dropna()
    n_years = len(rets) / 252
    total_return = equity_curve.iloc[-1] / equity_curve.iloc[0] - 1
    cagr = (equity_curve.iloc[-1] / equity_curve.iloc[0]) ** (1 / n_years) - 1 if n_years > 0 else np.nan
    ann_vol = rets.std() * np.sqrt(252)
    sharpe = (rets.mean() * 252) / ann_vol if ann_vol > 0 else np.nan
    max_dd = compute_drawdown(equity_curve).max()
    return {
        "total_return": total_return,
        "cagr": cagr,
        "annual_volatility": ann_vol,
        "sharpe": sharpe,
        "max_drawdown": max_dd,
    }
