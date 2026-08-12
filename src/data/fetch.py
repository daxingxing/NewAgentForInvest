"""Data access layer. Wraps akshare so the rest of the pipeline never
imports it directly — swapping data providers later only touches this
file.
"""
from pathlib import Path

import pandas as pd


def _cache_path(cache_dir: str, name: str) -> Path:
    d = Path(cache_dir)
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{name}.parquet"


def get_index_constituents(index_code: str, cache_dir: str) -> pd.DataFrame:
    """Return current constituents of an index (e.g. '000300' for CSI 300).

    Columns: symbol, name.
    """
    import akshare as ak

    df = ak.index_stock_cons(symbol=index_code)
    df = df.rename(columns={"品种代码": "symbol", "品种名称": "name"})
    df = df[["symbol", "name"]]
    df.to_parquet(_cache_path(cache_dir, f"constituents_{index_code}"))
    return df


def get_daily_prices(symbols: list[str], start_date: str, end_date: str, cache_dir: str) -> pd.DataFrame:
    """Return daily OHLCV (forward-adjusted) for each symbol, concatenated.

    Columns: symbol, date, open, high, low, close, volume, turnover.
    """
    import akshare as ak

    frames = []
    for symbol in symbols:
        hist = ak.stock_zh_a_hist(
            symbol=symbol,
            period="daily",
            start_date=start_date.replace("-", ""),
            end_date=end_date.replace("-", ""),
            adjust="qfq",
        )
        if hist.empty:
            continue
        hist = hist.rename(
            columns={
                "日期": "date",
                "开盘": "open",
                "最高": "high",
                "最低": "low",
                "收盘": "close",
                "成交量": "volume",
                "成交额": "turnover",
            }
        )
        hist["symbol"] = symbol
        frames.append(hist[["symbol", "date", "open", "high", "low", "close", "volume", "turnover"]])

    result = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    result.to_parquet(_cache_path(cache_dir, "daily_prices"))
    return result


def get_fundamentals(symbols: list[str], cache_dir: str) -> pd.DataFrame:
    """Return latest fundamentals snapshot per symbol.

    Columns: symbol, pe_ttm, pb, roe_ttm, debt_to_equity.
    """
    import akshare as ak

    rows = []
    for symbol in symbols:
        try:
            indicator = ak.stock_a_indicator_lg(symbol=symbol)
            latest = indicator.iloc[-1]
            rows.append(
                {
                    "symbol": symbol,
                    "pe_ttm": latest.get("pe_ttm"),
                    "pb": latest.get("pb"),
                }
            )
        except Exception:
            rows.append({"symbol": symbol, "pe_ttm": None, "pb": None})

    fundamentals = pd.DataFrame(rows)

    quality_rows = []
    for symbol in symbols:
        try:
            fin = ak.stock_financial_analysis_indicator(symbol=symbol)
            latest = fin.iloc[0]
            quality_rows.append(
                {
                    "symbol": symbol,
                    "roe_ttm": latest.get("净资产收益率(%)"),
                    "debt_to_equity": latest.get("资产负债率(%)"),
                }
            )
        except Exception:
            quality_rows.append({"symbol": symbol, "roe_ttm": None, "debt_to_equity": None})

    quality = pd.DataFrame(quality_rows)
    result = fundamentals.merge(quality, on="symbol", how="left")
    result.to_parquet(_cache_path(cache_dir, "fundamentals"))
    return result


def is_st_or_suspended(symbols: list[str]) -> pd.DataFrame:
    """Flag ST/*ST names and currently-suspended names.

    Columns: symbol, is_st, is_suspended.
    """
    import akshare as ak

    spot = ak.stock_zh_a_spot_em()
    spot = spot.rename(columns={"代码": "symbol", "名称": "name", "最新价": "price"})
    spot = spot[spot["symbol"].isin(symbols)]
    spot["is_st"] = spot["name"].str.contains("ST", na=False)
    spot["is_suspended"] = spot["price"].isna()
    return spot[["symbol", "is_st", "is_suspended"]]
