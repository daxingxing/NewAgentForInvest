"""Risk checks per docs/STRATEGY.md §6. Advisory only — every action
here is a flag for a human to confirm, not an auto-submitted trade.
"""
import pandas as pd


def check_stop_losses(holdings: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """holdings: symbol, entry_price, current_price.

    Returns rows where current loss exceeds the configured stop_loss_pct.
    """
    threshold = cfg["risk"]["stop_loss_pct"]
    h = holdings.copy()
    h["loss_pct"] = 1.0 - (h["current_price"] / h["entry_price"])
    return h[h["loss_pct"] >= threshold][["symbol", "entry_price", "current_price", "loss_pct"]]


def check_drawdown_circuit_breaker(nav_history: pd.Series, cfg: dict) -> dict:
    """nav_history: chronological NAV series.

    Returns {'breached': bool, 'drawdown_pct': float, 'action': str}.
    """
    threshold = cfg["risk"]["portfolio_drawdown_circuit_breaker_pct"]
    running_max = nav_history.cummax()
    drawdown = 1.0 - (nav_history.iloc[-1] / running_max.iloc[-1])
    breached = drawdown >= threshold
    return {
        "breached": breached,
        "drawdown_pct": drawdown,
        "action": (
            f"Reduce equity exposure to {cfg['risk']['circuit_breaker_equity_exposure']:.0%} and halt new buys"
            if breached
            else "none"
        ),
    }


def check_sector_caps(holdings: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """holdings: symbol, sector, weight.

    Returns sectors exceeding max_sector_weight, with the largest
    position in each (candidate to trim).
    """
    max_sector = cfg["portfolio"]["max_sector_weight"]
    sector_weights = holdings.groupby("sector")["weight"].sum()
    offending = sector_weights[sector_weights > max_sector]
    rows = []
    for sector, total in offending.items():
        largest = holdings[holdings["sector"] == sector].sort_values("weight", ascending=False).iloc[0]
        rows.append({"sector": sector, "total_weight": total, "trim_candidate": largest["symbol"]})
    return pd.DataFrame(rows)


def check_liquidity_breach(liquidity_history: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """liquidity_history: symbol, date, below_floor (bool), sorted by date.

    Returns symbols with >= consecutive_days_threshold consecutive
    breaches ending on the latest date.
    """
    threshold = cfg["risk"]["liquidity_breach_consecutive_days"]
    flagged = []
    for symbol, g in liquidity_history.sort_values("date").groupby("symbol"):
        streak = 0
        for below in g["below_floor"]:
            streak = streak + 1 if below else 0
        if streak >= threshold:
            flagged.append({"symbol": symbol, "consecutive_days_below_floor": streak})
    return pd.DataFrame(flagged)
