"""Market data access.

Wraps akshare so the rest of the agent depends on a small, typed
interface rather than a third-party API directly. All functions return
pandas DataFrames indexed by stock code.
"""

import pandas as pd


def get_index_constituents(index_codes: list[str]) -> pd.DataFrame:
    import akshare as ak

    frames = []
    for code in index_codes:
        symbol = code.split(".")[0]
        df = ak.index_stock_cons(symbol=symbol)
        df["index_code"] = code
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def get_daily_ohlcv(stock_code: str, start_date: str, end_date: str) -> pd.DataFrame:
    import akshare as ak

    symbol = stock_code.split(".")[0]
    df = ak.stock_zh_a_hist(
        symbol=symbol,
        period="daily",
        start_date=start_date.replace("-", ""),
        end_date=end_date.replace("-", ""),
        adjust="qfq",
    )
    return df


def get_fundamentals(stock_code: str) -> dict:
    import akshare as ak

    symbol = stock_code.split(".")[0]
    df = ak.stock_financial_analysis_indicator(symbol=symbol)
    if df.empty:
        return {}
    latest = df.iloc[0]
    return latest.to_dict()
