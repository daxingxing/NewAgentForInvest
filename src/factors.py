"""Factor scoring: value, quality, growth, momentum. See docs/STRATEGY.md §3."""

from dataclasses import dataclass
from statistics import mean, pstdev
from typing import Protocol

from config import FactorWeights


@dataclass
class FactorInputs:
    ticker: str
    # Value (lower is better)
    pe_ttm: float
    pb: float
    ps: float
    # Quality (higher ROE/ROIC, lower leverage is better)
    roe: float
    roic: float
    debt_to_equity: float
    # Growth (higher is better)
    revenue_growth_yoy: float
    net_income_growth_yoy: float
    # Momentum (higher is better; caller is responsible for excluding the most
    # recent month per docs/STRATEGY.md §3 when computing these returns)
    return_3m: float
    return_6m: float


class FundamentalsDataSource(Protocol):
    def get_factor_inputs(self, ticker: str) -> FactorInputs:
        ...


def _zscore(values: list[float]) -> list[float]:
    if len(values) < 2:
        return [0.0] * len(values)
    mu = mean(values)
    sigma = pstdev(values)
    if sigma == 0:
        return [0.0] * len(values)
    return [(v - mu) / sigma for v in values]


def score_universe(
    tickers: list[str],
    data_source: FundamentalsDataSource,
    weights: FactorWeights,
) -> dict[str, float]:
    """Compute the composite factor score for every ticker. Returns {ticker: score},
    higher is better."""
    inputs = [data_source.get_factor_inputs(t) for t in tickers]

    # Value: invert (lower PE/PB/PS is better) by negating before z-scoring.
    value_raw = [-(i.pe_ttm + i.pb + i.ps) / 3 for i in inputs]
    quality_raw = [(i.roe + i.roic - i.debt_to_equity) / 3 for i in inputs]
    growth_raw = [(i.revenue_growth_yoy + i.net_income_growth_yoy) / 2 for i in inputs]
    momentum_raw = [(i.return_3m + i.return_6m) / 2 for i in inputs]

    value_z = _zscore(value_raw)
    quality_z = _zscore(quality_raw)
    growth_z = _zscore(growth_raw)
    momentum_z = _zscore(momentum_raw)

    scores = {}
    for idx, i in enumerate(inputs):
        scores[i.ticker] = (
            weights.value * value_z[idx]
            + weights.quality * quality_z[idx]
            + weights.growth * growth_z[idx]
            + weights.momentum * momentum_z[idx]
        )
    return scores


def rank_candidates(scores: dict[str, float], top_n: int) -> list[str]:
    ordered = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    return [ticker for ticker, _ in ordered[:top_n]]
