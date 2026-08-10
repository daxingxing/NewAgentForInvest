"""Synthetic market data panel used across tests, so tests never depend on
real network access or a real broker/data account."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from newagent.config import StrategyConfig, load_config

RNG_SEED = 7


@pytest.fixture(scope="session")
def synthetic_panel() -> pd.DataFrame:
    rng = np.random.default_rng(RNG_SEED)

    symbols = [f"60{i:04d}.SH" for i in range(60)]
    sectors = [f"sector_{i % 6}" for i in range(60)]
    dates = pd.bdate_range("2022-01-03", periods=300)

    rows = []
    base_prices = rng.uniform(10, 100, size=len(symbols))
    prices = base_prices.copy()

    for date in dates:
        daily_returns = rng.normal(0.0003, 0.02, size=len(symbols))
        prices = prices * (1 + daily_returns)
        for j, symbol in enumerate(symbols):
            rows.append(
                {
                    "date": date,
                    "symbol": symbol,
                    "sector": sectors[j],
                    "close": prices[j],
                    "amount": rng.uniform(1e7, 5e8),
                    "pe": rng.uniform(8, 60),
                    "pb": rng.uniform(0.8, 8),
                    "roe": rng.uniform(-0.05, 0.25),
                    "debt_equity": rng.uniform(0.1, 2.0),
                    "rev_growth": rng.uniform(-0.2, 0.4),
                    "profit_growth": rng.uniform(-0.3, 0.5),
                    "is_st": False,
                    "suspended_days": 0,
                    "in_index": True,
                }
            )

    return pd.DataFrame(rows)


@pytest.fixture(scope="session")
def config() -> StrategyConfig:
    return load_config()
