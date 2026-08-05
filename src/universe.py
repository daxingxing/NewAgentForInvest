"""股票池筛选：将原始指数成分股过滤为合格标的。

参见 docs/STRATEGY.md 第 2 节。本模块与具体数据源无关——
接入真实行情数据供应商时，实现 `StockDataSource` 并传入即可。
"""

from dataclasses import dataclass
from typing import Protocol

from config import UniverseConfig


@dataclass
class StockSnapshot:
    ticker: str
    is_st: bool
    days_since_ipo: int
    days_since_last_suspension: int
    avg_daily_turnover_cny: float


class StockDataSource(Protocol):
    def get_index_constituents(self, index_bases: tuple) -> list[str]:
        ...

    def get_snapshot(self, ticker: str) -> StockSnapshot:
        ...


def filter_universe(
    tickers: list[str],
    data_source: StockDataSource,
    config: UniverseConfig,
) -> list[str]:
    """应用 docs/STRATEGY.md 第 2 节中的剔除规则，返回合格的股票代码列表。"""
    eligible = []
    for ticker in tickers:
        snapshot = data_source.get_snapshot(ticker)

        if config.exclude_st and snapshot.is_st:
            continue
        if snapshot.days_since_ipo < config.min_days_since_ipo:
            continue
        if snapshot.days_since_last_suspension < config.max_days_since_suspension:
            continue
        if snapshot.avg_daily_turnover_cny < config.min_avg_daily_turnover_cny:
            continue

        eligible.append(ticker)

    return eligible


def build_universe(data_source: StockDataSource, config: UniverseConfig) -> list[str]:
    raw = data_source.get_index_constituents(config.index_bases)
    return filter_universe(raw, data_source, config)
