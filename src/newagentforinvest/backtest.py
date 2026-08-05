"""Minimal vectorized backtest for validating factor/portfolio parameter
changes before applying them to the paper portfolio, per STRATEGY.md
section 6.

price_panel: DataFrame, index=date, columns=stock code, values=adjusted close.
score_panel: DataFrame, same shape, values=composite_score on rebalance dates
             (NaN on non-rebalance dates).
"""

import numpy as np
import pandas as pd


def run_backtest(
    price_panel: pd.DataFrame,
    score_panel: pd.DataFrame,
    top_n: int,
    round_trip_bps: float,
) -> pd.DataFrame:
    daily_returns = price_panel.pct_change().fillna(0)
    rebalance_dates = score_panel.dropna(how="all").index

    weights = pd.DataFrame(0.0, index=price_panel.index, columns=price_panel.columns)
    current_weights = pd.Series(0.0, index=price_panel.columns)

    nav = [1.0]
    turnover_series = []

    for date in price_panel.index:
        if date in rebalance_dates:
            scores = score_panel.loc[date].dropna()
            selected = scores.sort_values(ascending=False).head(top_n).index
            new_weights = pd.Series(0.0, index=price_panel.columns)
            if len(selected) > 0:
                new_weights.loc[selected] = 1.0 / len(selected)
            turnover = (new_weights - current_weights).abs().sum()
            turnover_series.append(turnover)
            cost = turnover * (round_trip_bps / 10000)
            nav[-1] *= 1 - cost
            current_weights = new_weights
        weights.loc[date] = current_weights

        day_return = (current_weights * daily_returns.loc[date]).sum()
        nav.append(nav[-1] * (1 + day_return))

    nav = nav[1:]
    return pd.DataFrame({"nav": nav}, index=price_panel.index)


def performance_stats(nav: pd.Series) -> dict:
    daily_ret = nav.pct_change().dropna()
    total_return = nav.iloc[-1] / nav.iloc[0] - 1
    ann_return = (1 + total_return) ** (252 / len(nav)) - 1
    ann_vol = daily_ret.std() * np.sqrt(252)
    sharpe = ann_return / ann_vol if ann_vol > 0 else float("nan")
    running_max = nav.cummax()
    max_drawdown = (nav / running_max - 1).min()
    return {
        "total_return": total_return,
        "annualized_return": ann_return,
        "annualized_volatility": ann_vol,
        "sharpe": sharpe,
        "max_drawdown": max_drawdown,
    }
