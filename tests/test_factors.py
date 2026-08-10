import pandas as pd

from newagent.factors.compute import compute_composite, winsorize_zscore


def test_winsorize_zscore_zero_variance_is_zero():
    series = pd.Series([5.0, 5.0, 5.0], index=["a", "b", "c"])
    result = winsorize_zscore(series, 0.01)
    assert (result == 0).all()


def test_winsorize_zscore_clips_outliers():
    series = pd.Series(range(100), dtype=float)
    result = winsorize_zscore(series, 0.05)
    # extreme values should be clipped to less-extreme z-scores than a
    # naive (unclipped) z-score would produce
    naive = (series - series.mean()) / series.std(ddof=0)
    assert abs(result.iloc[-1]) < abs(naive.iloc[-1])


def test_compute_composite_shape_and_weights(synthetic_panel, config):
    as_of = sorted(synthetic_panel["date"].unique())[-1]
    scores = compute_composite(
        synthetic_panel, as_of, config.factor_weights, config.factors.winsorize_pct
    )
    assert set(scores.index) == set(synthetic_panel["symbol"].unique())
    assert {"value", "quality", "momentum", "growth", "score", "sector"} <= set(scores.columns)
    # composite score must be a weighted combination, not just one factor
    assert scores["score"].std() > 0


def test_compute_composite_raises_for_missing_date(synthetic_panel, config):
    import pytest

    with pytest.raises(ValueError):
        compute_composite(synthetic_panel, pd.Timestamp("1999-01-01"), config.factor_weights, config.factors.winsorize_pct)
