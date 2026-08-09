"""Value + Quality fundamental screen (Strategy §3.1-3.2).

Expects a DataFrame with columns:
  - symbol, industry
  - pe_ttm, pb, ev_ebitda
  - roe_ttm, debt_to_asset
  - revenue_growth_yoy
  - operating_cash_flow_positive_3y (bool)
"""

import pandas as pd


def filter_fundamental(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    cfg = config["fundamental"]
    out = df.copy()

    # Value: cheap relative to industry peers, computed per-industry group.
    out["pe_industry_rank"] = out.groupby("industry")["pe_ttm"].rank(pct=True)
    out["pb_industry_rank"] = out.groupby("industry")["pb"].rank(pct=True)

    value_mask = (
        (out["pe_industry_rank"] <= cfg["max_pe_percentile"])
        & (out["pb_industry_rank"] <= cfg["max_pb_percentile"])
    )

    quality_mask = (
        (out["roe_ttm"] >= cfg["min_roe_ttm"])
        & (out["debt_to_asset"] <= cfg["max_debt_to_asset"])
        & (out["revenue_growth_yoy"] >= cfg["min_revenue_growth_yoy"])
        & (out["operating_cash_flow_positive_3y"])
    )

    return out[value_mask & quality_mask].reset_index(drop=True)
