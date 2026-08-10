"""Load and validate strategy configuration from config/strategy.yaml."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "strategy.yaml"


@dataclass(frozen=True)
class UniverseConfig:
    index: str
    min_history_days: int
    liquidity_percentile_floor: float
    exclude_st: bool
    exclude_suspended_days: int


@dataclass(frozen=True)
class FactorsConfig:
    weights: dict
    winsorize_pct: float


@dataclass(frozen=True)
class PortfolioConfig:
    top_n: int
    hysteresis_multiplier: float
    max_position_weight: float
    max_sector_weight: float
    min_position_weight: float
    cash_buffer: float


@dataclass(frozen=True)
class RiskConfig:
    stop_loss_pct: float
    portfolio_drawdown_circuit_breaker_pct: float
    circuit_breaker_reduction_pct: float
    volatility_lookback_days: int
    volatility_top_decile_scale: float


@dataclass(frozen=True)
class DataConfig:
    source: str
    csv_dir: str


@dataclass(frozen=True)
class StrategyConfig:
    universe: UniverseConfig
    factors: FactorsConfig
    portfolio: PortfolioConfig
    risk: RiskConfig
    data: DataConfig

    @property
    def factor_weights(self) -> dict:
        return self.factors.weights


def load_config(path: str | Path = DEFAULT_CONFIG_PATH) -> StrategyConfig:
    raw = yaml.safe_load(Path(path).read_text())

    weights = raw["factors"]["weights"]
    total = sum(weights.values())
    if abs(total - 1.0) > 1e-6:
        raise ValueError(f"factor weights must sum to 1.0, got {total}")

    return StrategyConfig(
        universe=UniverseConfig(**raw["universe"]),
        factors=FactorsConfig(
            weights=weights, winsorize_pct=raw["factors"]["winsorize_pct"]
        ),
        portfolio=PortfolioConfig(**raw["portfolio"]),
        risk=RiskConfig(**raw["risk"]),
        data=DataConfig(**raw["data"]),
    )
