"""Strategy parameters — mirrors docs/STRATEGY.md. Change values here, not in logic files."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class UniverseConfig:
    index_bases: tuple = ("CSI300", "CSI500")
    exclude_st: bool = True
    min_days_since_ipo: int = 60
    max_days_since_suspension: int = 20
    min_avg_daily_turnover_cny: float = 50_000_000


@dataclass(frozen=True)
class FactorWeights:
    value: float = 0.25
    quality: float = 0.25
    growth: float = 0.20
    momentum: float = 0.30

    def __post_init__(self):
        total = self.value + self.quality + self.growth + self.momentum
        if abs(total - 1.0) > 1e-6:
            raise ValueError(f"Factor weights must sum to 1.0, got {total}")


@dataclass(frozen=True)
class PortfolioConfig:
    min_positions: int = 15
    max_positions: int = 25
    max_position_weight: float = 0.08
    max_sector_weight: float = 0.30
    min_cash_buffer: float = 0.05
    max_cash_buffer: float = 0.10
    stop_loss_pct: float = 0.15
    portfolio_drawdown_circuit_breaker: float = 0.20
    correlation_flag_threshold: float = 0.80


@dataclass(frozen=True)
class StrategyConfig:
    universe: UniverseConfig = field(default_factory=UniverseConfig)
    factor_weights: FactorWeights = field(default_factory=FactorWeights)
    portfolio: PortfolioConfig = field(default_factory=PortfolioConfig)
    benchmark: str = "CSI300"


DEFAULT_CONFIG = StrategyConfig()
