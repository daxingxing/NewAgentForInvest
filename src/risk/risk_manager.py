"""Portfolio-level risk controls layered on top of raw target weights.

Three independent overlays, applied in order:
  1. Volatility targeting -- scale gross exposure so realized portfolio vol
     tracks `target_annual_volatility`.
  2. Drawdown circuit breaker -- progressively de-risk as drawdown from the
     equity peak deepens; go fully to cash past `max_drawdown_flat`.
  3. Per-position stop-loss -- flagged separately since it acts on live
     positions between rebalances, not on the target-weight vector.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def volatility_scalar(realized_portfolio_vol: float, target_annual_volatility: float,
                       min_scalar: float = 0.25, max_scalar: float = 1.5) -> float:
    """Exposure multiplier to bring realized vol toward the target.

    Clipped to [min_scalar, max_scalar] to avoid extreme leverage/de-risking
    from a single noisy vol estimate.
    """
    if realized_portfolio_vol <= 0 or np.isnan(realized_portfolio_vol):
        return 1.0
    scalar = target_annual_volatility / realized_portfolio_vol
    return float(np.clip(scalar, min_scalar, max_scalar))


def drawdown_scalar(current_drawdown: float, deleverage_threshold: float,
                     flat_threshold: float) -> float:
    """Exposure multiplier based on current drawdown from the equity peak.

    `current_drawdown` is a positive number, e.g. 0.10 for a 10% drawdown.
    Below `deleverage_threshold`: full exposure (scalar 1.0).
    Between thresholds: linearly ramp exposure down to 0.
    At/above `flat_threshold`: fully flat (scalar 0.0).
    """
    if current_drawdown <= deleverage_threshold:
        return 1.0
    if current_drawdown >= flat_threshold:
        return 0.0
    span = flat_threshold - deleverage_threshold
    return 1.0 - (current_drawdown - deleverage_threshold) / span


def compute_drawdown(equity_curve: pd.Series) -> pd.Series:
    """Running drawdown (positive values) from the running peak of an equity curve."""
    peak = equity_curve.cummax()
    return (peak - equity_curve) / peak


def apply_risk_overlay(target_weights: pd.Series, realized_portfolio_vol: float,
                        current_drawdown: float, cfg: dict) -> tuple[pd.Series, float]:
    """Scale target weights by the combined vol-target and drawdown overlays.

    Returns (scaled_weights, cash_weight) where cash_weight = 1 - sum(scaled_weights).
    """
    risk_cfg = cfg["risk"]
    vscalar = volatility_scalar(realized_portfolio_vol, risk_cfg["target_annual_volatility"])
    dscalar = drawdown_scalar(
        current_drawdown,
        risk_cfg["max_drawdown_deleverage"],
        risk_cfg["max_drawdown_flat"],
    )
    combined = vscalar * dscalar
    scaled = target_weights * combined
    cash_weight = 1.0 - scaled.sum()
    return scaled, cash_weight


def check_stop_losses(entry_prices: pd.Series, current_prices: pd.Series,
                       stop_loss_per_position: float) -> pd.Index:
    """Return the symbols whose loss from entry exceeds the stop-loss threshold
    and should be exited immediately, independent of the rebalance schedule.
    """
    common = entry_prices.index.intersection(current_prices.index)
    pnl = current_prices[common] / entry_prices[common] - 1.0
    return pnl.index[pnl <= -stop_loss_per_position]
