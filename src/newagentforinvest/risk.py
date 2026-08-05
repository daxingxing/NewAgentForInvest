"""Daily risk checks, as specified in STRATEGY.md section 3."""

from dataclasses import dataclass, field

import pandas as pd


@dataclass
class RiskEvent:
    code: str
    rule: str
    detail: str


@dataclass
class RiskCheckResult:
    forced_exits: list[str] = field(default_factory=list)
    trims: dict = field(default_factory=dict)  # code -> new target weight
    exposure_cut: bool = False
    events: list[RiskEvent] = field(default_factory=list)


def run_risk_checks(
    positions: pd.DataFrame,
    nav_high_water_mark: float,
    current_nav: float,
    universe_liquidity_percentile: pd.Series,
    risk_cfg: dict,
    benchmark_intraday_return: float | None = None,
) -> RiskCheckResult:
    """positions must have columns: code (index), weight, cost_basis, last_price."""
    result = RiskCheckResult()

    # 1. per-position stop loss
    if not positions.empty:
        ret = positions["last_price"] / positions["cost_basis"] - 1
        stopped = ret[ret <= -risk_cfg["stop_loss_pct"]]
        for code, r in stopped.items():
            result.forced_exits.append(code)
            result.events.append(RiskEvent(code, "stop_loss", f"return {r:.2%}"))

    # 2. portfolio drawdown circuit breaker
    if nav_high_water_mark > 0:
        drawdown = 1 - current_nav / nav_high_water_mark
        if drawdown >= risk_cfg["drawdown_circuit_breaker_pct"]:
            result.exposure_cut = True
            result.events.append(
                RiskEvent("PORTFOLIO", "drawdown_circuit_breaker", f"drawdown {drawdown:.2%}")
            )

    # 3. concentration check
    if not positions.empty:
        drifted = positions[positions["weight"] > risk_cfg["position_drift_trim_weight"]]
        for code, row in drifted.iterrows():
            result.trims[code] = risk_cfg["position_drift_trim_weight"]
            result.events.append(
                RiskEvent(code, "concentration_trim", f"weight {row['weight']:.2%}")
            )

    # 4. liquidity re-check
    if not positions.empty:
        illiquid = universe_liquidity_percentile.reindex(positions.index)
        exiting = illiquid[illiquid < risk_cfg["liquidity_exit_percentile"]]
        for code in exiting.index:
            if code not in result.forced_exits:
                result.forced_exits.append(code)
                result.events.append(RiskEvent(code, "liquidity_exit", "below liquidity floor"))

    # 5. market-wide circuit breaker
    if (
        benchmark_intraday_return is not None
        and benchmark_intraday_return <= -risk_cfg["market_circuit_breaker_pct"]
    ):
        result.events.append(
            RiskEvent(
                "MARKET",
                "market_circuit_breaker",
                f"benchmark return {benchmark_intraday_return:.2%}, new orders paused",
            )
        )

    return result
