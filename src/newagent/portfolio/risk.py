"""Off-cycle risk checks: per-position stop-loss and portfolio circuit breaker.

These run daily (see docs/OPERATIONS.md section 1) and are the only actions
allowed to trade outside the monthly rebalance.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class RiskAction:
    kind: str        # "SELL" | "REDUCE_ALL" | "NO_ACTION"
    symbol: str | None
    detail: str


def check_stop_losses(
    holdings: dict[str, float],
    entry_prices: dict[str, float],
    current_prices: dict[str, float],
    stop_loss_pct: float,
) -> list[RiskAction]:
    """Flag any holding down more than ``stop_loss_pct`` from its entry price."""
    actions = []
    for symbol in holdings:
        entry = entry_prices.get(symbol)
        current = current_prices.get(symbol)
        if entry is None or current is None or entry <= 0:
            continue
        drawdown = 1 - current / entry
        if drawdown >= stop_loss_pct:
            actions.append(
                RiskAction(
                    kind="SELL",
                    symbol=symbol,
                    detail=f"{symbol} down {drawdown:.1%} from entry (stop-loss {stop_loss_pct:.0%})",
                )
            )
    return actions


def check_circuit_breaker(
    nav_history: pd.Series,
    drawdown_threshold_pct: float,
    reduction_pct: float,
) -> RiskAction:
    """Compare current NAV to its running peak; trigger a gross-exposure cut
    if the drawdown breaches ``drawdown_threshold_pct``."""
    if nav_history.empty:
        return RiskAction(kind="NO_ACTION", symbol=None, detail="no NAV history")

    peak = nav_history.cummax().iloc[-1]
    current = nav_history.iloc[-1]
    if peak <= 0:
        return RiskAction(kind="NO_ACTION", symbol=None, detail="invalid NAV history")

    drawdown = 1 - current / peak
    if drawdown >= drawdown_threshold_pct:
        return RiskAction(
            kind="REDUCE_ALL",
            symbol=None,
            detail=(
                f"portfolio drawdown {drawdown:.1%} >= {drawdown_threshold_pct:.0%}; "
                f"cut gross exposure by {reduction_pct:.0%}"
            ),
        )
    return RiskAction(kind="NO_ACTION", symbol=None, detail=f"drawdown {drawdown:.1%}, within tolerance")
