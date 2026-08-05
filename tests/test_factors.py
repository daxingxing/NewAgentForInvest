import pandas as pd

from newagentforinvest.factors import compute_composite_score, winsorize, zscore


def test_zscore_constant_series_returns_zero():
    s = pd.Series([1.0, 1.0, 1.0])
    result = zscore(s)
    assert (result == 0).all()


def test_winsorize_clips_outliers():
    s = pd.Series(range(100))
    clipped = winsorize(s, 0.05)
    assert clipped.max() <= s.quantile(0.95)
    assert clipped.min() >= s.quantile(0.05)


def test_compute_composite_score_ranks_better_fundamentals_higher():
    universe = pd.DataFrame(
        {
            "pe_ttm": [10.0, 30.0],
            "pb": [1.0, 3.0],
            "roe_ttm": [0.20, 0.05],
            "debt_to_asset": [0.30, 0.70],
            "mom_6m_skip_1m": [0.15, -0.10],
            "vol_60d": [0.20, 0.45],
        },
        index=["cheap_quality_stock", "expensive_weak_stock"],
    )
    factor_cfg = {
        "winsorize_pct": 0.01,
        "value": {"weight": 0.30},
        "quality": {"weight": 0.30},
        "momentum": {"weight": 0.25},
        "low_volatility": {"weight": 0.15},
    }
    scores = compute_composite_score(universe, factor_cfg)
    assert scores["cheap_quality_stock"] > scores["expensive_weak_stock"]
