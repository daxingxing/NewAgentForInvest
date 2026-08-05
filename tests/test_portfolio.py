import pandas as pd

from newagentforinvest.portfolio import build_target_portfolio, diff_orders


def _scored_universe(n=40):
    codes = [f"{600000 + i}.SH" for i in range(n)]
    sectors = [f"sector_{i % 5}" for i in range(n)]
    scores = list(range(n, 0, -1))
    return pd.DataFrame({"composite_score": scores, "sector": sectors}, index=codes)


def test_build_target_portfolio_respects_top_n_and_position_cap():
    universe = _scored_universe()
    portfolio_cfg = {
        "top_n": 30,
        "max_position_weight": 0.05,
        "max_sector_weight": 0.25,
    }
    weights = build_target_portfolio(universe, "sector", portfolio_cfg)
    assert len(weights) <= 30
    assert weights.max() <= 0.05 + 1e-9
    assert abs(weights.sum() - 1.0) < 0.05


def test_build_target_portfolio_respects_sector_cap():
    universe = _scored_universe()
    portfolio_cfg = {
        "top_n": 30,
        "max_position_weight": 0.05,
        "max_sector_weight": 0.25,
    }
    weights = build_target_portfolio(universe, "sector", portfolio_cfg)
    sector_weight = pd.Series(weights).groupby(universe.loc[weights.index, "sector"]).sum()
    assert sector_weight.max() <= 0.25 + 1e-9


def test_diff_orders_skips_small_deltas():
    current = pd.Series({"a": 0.05, "b": 0.05})
    target = pd.Series({"a": 0.051, "b": 0.0})
    orders = diff_orders(current, target, min_trade_weight_delta=0.01)
    assert "a" not in orders.index
    assert "b" in orders.index
    assert orders.loc["b", "side"] == "sell"
