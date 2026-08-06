"""Market data access layer.

Wraps akshare for live China A-share data and provides a synthetic data
generator so the rest of the pipeline (factors, signals, backtester) can be
developed and tested without network access to Chinese market data sources.

All fetch functions cache results to Parquet under ``data_dir`` so repeated
runs on the same trading day don't re-hit the network.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd


class DataUnavailableError(RuntimeError):
    """Raised when live market data cannot be retrieved."""


def _cache_path(data_dir: str, name: str) -> Path:
    path = Path(data_dir)
    path.mkdir(parents=True, exist_ok=True)
    return path / f"{name}.parquet"


def get_index_constituents(index_code: str, data_dir: str = "data/cache") -> pd.DataFrame:
    """Return current constituents of a China index (e.g. '000300' for CSI 300).

    Columns: symbol, name, industry.
    """
    cache = _cache_path(data_dir, f"constituents_{index_code}")
    try:
        import akshare as ak

        df = ak.index_stock_cons_csindex(symbol=index_code)
        df = df.rename(columns={"成分券代码": "symbol", "成分券名称": "name"})
        df = df[["symbol", "name"]]
        df.to_parquet(cache)
        return df
    except Exception as exc:  # network / akshare unavailable
        if cache.exists():
            return pd.read_parquet(cache)
        raise DataUnavailableError(
            f"Could not fetch constituents for {index_code} and no cache exists"
        ) from exc


def get_daily_bars(symbol: str, start_date: str, end_date: str,
                    data_dir: str = "data/cache") -> pd.DataFrame:
    """Return daily OHLCV bars for a single symbol.

    Columns: date, open, high, low, close, volume.
    """
    cache = _cache_path(data_dir, f"bars_{symbol}")
    try:
        import akshare as ak

        df = ak.stock_zh_a_hist(
            symbol=symbol, period="daily",
            start_date=start_date.replace("-", ""),
            end_date=end_date.replace("-", ""),
            adjust="hfq",  # backward-adjusted for splits/dividends
        )
        df = df.rename(columns={
            "日期": "date", "开盘": "open", "最高": "high",
            "最低": "low", "收盘": "close", "成交量": "volume",
        })[["date", "open", "high", "low", "close", "volume"]]
        df["date"] = pd.to_datetime(df["date"])
        df.to_parquet(cache)
        return df
    except Exception as exc:
        if cache.exists():
            return pd.read_parquet(cache)
        raise DataUnavailableError(f"Could not fetch bars for {symbol}") from exc


def is_st_or_suspended(symbol: str, name: str) -> bool:
    """Heuristic ST/suspension filter based on the security name prefix."""
    flagged_prefixes = ("ST", "*ST", "SST", "S*ST")
    return name.strip().upper().startswith(flagged_prefixes)


def generate_synthetic_universe(n_symbols: int = 50, start_date: str = "2015-01-01",
                                 end_date: str = "2024-12-31", seed: int = 42) -> dict:
    """Generate a synthetic multi-stock price panel for offline development/tests.

    Returns a dict: {"prices": DataFrame[date x symbol close],
                      "meta": DataFrame[symbol, name, industry]}.
    Not a substitute for real data -- used only so the pipeline is runnable
    and testable without network access.
    """
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(start_date, end_date)
    symbols = [f"60{i:04d}" for i in range(n_symbols)]
    industries = ["Finance", "Tech", "Consumer", "Industrial", "Healthcare", "Energy"]
    meta = pd.DataFrame({
        "symbol": symbols,
        "name": [f"Stock{i}" for i in range(n_symbols)],
        "industry": [industries[i % len(industries)] for i in range(n_symbols)],
    })

    n_days = len(dates)
    # Each stock: idiosyncratic drift/vol plus a shared market factor.
    market_factor = rng.normal(0.0002, 0.012, size=n_days)
    prices = {}
    for i, sym in enumerate(symbols):
        drift = rng.normal(0.0003, 0.0004)
        vol = rng.uniform(0.012, 0.03)
        beta = rng.uniform(0.6, 1.4)
        idio = rng.normal(0, vol, size=n_days)
        rets = drift + beta * market_factor + idio
        price = 10 * np.exp(np.cumsum(rets))
        prices[sym] = price

    price_df = pd.DataFrame(prices, index=dates)
    price_df.index.name = "date"
    return {"prices": price_df, "meta": meta}
