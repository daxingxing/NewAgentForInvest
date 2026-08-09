"""Universe filters: liquidity, listing age, ST exclusion.

Expects a DataFrame with at least these columns (names match what
`ak.stock_zh_a_spot_em()` / `ak.stock_individual_info_em()` return once
merged and normalized by the caller):
  - symbol
  - name
  - listing_date (datetime)
  - avg_turnover_60d (float, RMB)
"""

from datetime import datetime

import pandas as pd


def filter_universe(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    cfg = config["universe"]
    out = df.copy()

    if cfg.get("exclude_st", True):
        out = out[~out["name"].str.contains("ST", case=False, na=False)]

    min_age_days = cfg["min_listing_days"]
    cutoff = pd.Timestamp(datetime.now()) - pd.Timedelta(days=min_age_days)
    out = out[out["listing_date"] <= cutoff]

    out = out[out["avg_turnover_60d"] >= cfg["min_avg_daily_turnover_rmb"]]

    return out.reset_index(drop=True)
