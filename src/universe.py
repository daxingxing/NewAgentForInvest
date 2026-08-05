"""Universe selection: filter the raw index constituents down to eligible names.

See docs/STRATEGY.md §2. This module is data-source agnostic — plug in a real
market-data provider by implementing `StockDataSource` and passing it in.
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
    """Apply the exclusion rules from docs/STRATEGY.md §2 and return the eligible tickers."""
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
