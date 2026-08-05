"""组合构建与风险规则。参见 docs/STRATEGY.md 第 4 节以及 docs/OPERATIONS.md 第 2/3 步。"""

from dataclasses import dataclass

from config import PortfolioConfig


@dataclass
class Position:
    ticker: str
    sector: str
    quantity: float
    entry_price: float
    current_price: float

    @property
    def market_value(self) -> float:
        return self.quantity * self.current_price

    @property
    def pnl_pct(self) -> float:
        if self.entry_price == 0:
            return 0.0
        return (self.current_price - self.entry_price) / self.entry_price


def positions_hitting_stop_loss(
    positions: list[Position], config: PortfolioConfig
) -> list[Position]:
    """docs/OPERATIONS.md 第 2.2 步 —— 标记较建仓价跌幅达到 stop_loss_pct 的持仓。"""
    return [p for p in positions if p.pnl_pct <= -config.stop_loss_pct]


def portfolio_drawdown(current_equity: float, peak_equity: float) -> float:
    if peak_equity <= 0:
        return 0.0
    return max(0.0, (peak_equity - current_equity) / peak_equity)


def circuit_breaker_triggered(
    current_equity: float, peak_equity: float, config: PortfolioConfig
) -> bool:
    """docs/OPERATIONS.md 第 2.3 步 —— 若回撤超过阈值，则将股票仓位减半。"""
    return portfolio_drawdown(current_equity, peak_equity) >= config.portfolio_drawdown_circuit_breaker


def target_position_weights(
    candidate_tickers: list[str], config: PortfolioConfig
) -> dict[str, float]:
    """在 [min_positions, max_positions] 范围内等权重分配，
    同时遵守现金缓冲和单一持仓上限。参见 docs/STRATEGY.md 第 4 节。"""
    n = max(config.min_positions, min(len(candidate_tickers), config.max_positions))
    selected = candidate_tickers[:n]
    if not selected:
        return {}

    investable_fraction = 1.0 - config.min_cash_buffer
    equal_weight = investable_fraction / len(selected)
    capped_weight = min(equal_weight, config.max_position_weight)

    return {ticker: capped_weight for ticker in selected}


def sector_weights(positions: list[Position], portfolio_value: float) -> dict[str, float]:
    totals: dict[str, float] = {}
    for p in positions:
        totals[p.sector] = totals.get(p.sector, 0.0) + p.market_value
    if portfolio_value <= 0:
        return {sector: 0.0 for sector in totals}
    return {sector: value / portfolio_value for sector, value in totals.items()}


def sector_cap_violations(
    positions: list[Position], portfolio_value: float, config: PortfolioConfig
) -> list[str]:
    weights = sector_weights(positions, portfolio_value)
    return [sector for sector, w in weights.items() if w > config.max_sector_weight]
