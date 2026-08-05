"""因子打分：价值、质量、成长、动量。参见 docs/STRATEGY.md 第 3 节。"""

from dataclasses import dataclass
from statistics import mean, pstdev
from typing import Protocol

from config import FactorWeights


@dataclass
class FactorInputs:
    ticker: str
    # 价值（越低越好）
    pe_ttm: float
    pb: float
    ps: float
    # 质量（ROE/ROIC 越高、杠杆越低越好）
    roe: float
    roic: float
    debt_to_equity: float
    # 成长（越高越好）
    revenue_growth_yoy: float
    net_income_growth_yoy: float
    # 动量（越高越好；调用方需负责按 docs/STRATEGY.md 第 3 节的要求，
    # 在计算收益率时剔除最近 1 个月）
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
    """计算每只股票的综合因子得分。返回 {股票代码: 得分}，得分越高越好。"""
    inputs = [data_source.get_factor_inputs(t) for t in tickers]

    # 价值因子：取负号后再做 z-score（PE/PB/PS 越低越好）。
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
