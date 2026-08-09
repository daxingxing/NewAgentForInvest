"""Data access layer, backed by akshare (free, no API key required for
the endpoints used here).

akshare's function surface changes fairly often between releases — treat
this module as the single place to patch when an endpoint gets renamed,
rather than scattering `ak.*` calls through the filters/screener.
"""

import akshare as ak
import pandas as pd


def fetch_universe_snapshot() -> pd.DataFrame:
    """Full A-share snapshot: symbol, name, price, and turnover data."""
    spot = ak.stock_zh_a_spot_em()
    spot = spot.rename(
        columns={
            "代码": "symbol",
            "名称": "name",
            "最新价": "price",
            "成交额": "turnover_today",
        }
    )
    return spot[["symbol", "name", "price", "turnover_today"]]


def fetch_listing_dates(symbols: list[str]) -> pd.DataFrame:
    """Listing date per symbol, needed for the universe age filter."""
    rows = []
    for symbol in symbols:
        try:
            info = ak.stock_individual_info_em(symbol=symbol)
            listing_date = info.loc[info["item"] == "上市时间", "value"].iloc[0]
            rows.append({"symbol": symbol, "listing_date": pd.to_datetime(str(listing_date))})
        except Exception:
            # A single symbol failing to resolve shouldn't kill the whole
            # run; it just won't clear the universe filter.
            continue
    return pd.DataFrame(rows)


def fetch_fundamentals(symbols: list[str]) -> pd.DataFrame:
    """Per-symbol fundamentals needed by the Value+Quality screen.

    Placeholder wiring for `ak.stock_financial_analysis_indicator()` /
    `ak.stock_a_indicator_lg()` — fill in the exact field mapping against
    the akshare version you're running, since column names have shifted
    across releases.
    """
    raise NotImplementedError(
        "Wire this up against your installed akshare version's financial "
        "indicator endpoints, then map its columns to: symbol, industry, "
        "pe_ttm, pb, ev_ebitda, roe_ttm, debt_to_asset, revenue_growth_yoy, "
        "operating_cash_flow_positive_3y."
    )


def fetch_price_history(symbol: str, days: int = 260) -> pd.DataFrame:
    """Daily OHLCV history, used for the momentum filter's moving average
    and relative-strength calculations."""
    hist = ak.stock_zh_a_hist(symbol=symbol, period="daily", adjust="qfq")
    return hist.tail(days).reset_index(drop=True)
