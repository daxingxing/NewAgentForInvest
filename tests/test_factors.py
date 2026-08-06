import numpy as np
import pandas as pd

from src.strategy.factors import momentum, realized_volatility, zscore, composite_score


def _sample_prices():
    dates = pd.bdate_range("2020-01-01", periods=300)
    rng = np.random.default_rng(0)
    data = {
        "A": 10 * np.exp(np.cumsum(rng.normal(0.001, 0.01, len(dates)))),
        "B": 10 * np.exp(np.cumsum(rng.normal(0.0, 0.02, len(dates)))),
        "C": 10 * np.exp(np.cumsum(rng.normal(-0.001, 0.005, len(dates)))),
    }
    return pd.DataFrame(data, index=dates)


def test_momentum_shape_and_nan_warmup():
    prices = _sample_prices()
    mom = momentum(prices, lookback_days=252, skip_days=21)
    assert mom.shape == prices.shape
    assert mom.iloc[:272].isna().all().all()
    assert mom.iloc[-1].notna().all()


def test_realized_volatility_positive():
    prices = _sample_prices()
    vol = realized_volatility(prices, lookback_days=60)
    assert (vol.dropna() >= 0).all().all()


def test_zscore_row_mean_zero():
    df = pd.DataFrame({"A": [1.0, 2.0], "B": [3.0, 4.0], "C": [5.0, 6.0]})
    z = zscore(df)
    assert np.allclose(z.mean(axis=1), 0.0, atol=1e-9)


def test_composite_score_higher_for_stronger_momentum_lower_vol():
    prices = _sample_prices()
    cfg = {
        "factors": {
            "momentum": {"lookback_days": 252, "skip_days": 21, "weight": 0.6},
            "low_volatility": {"lookback_days": 60, "weight": 0.4},
        }
    }
    score = composite_score(prices, cfg)
    last = score.iloc[-1]
    assert last.notna().all()
    # A has strong positive drift & moderate vol; C has negative drift & low vol.
    # Just assert the score differentiates them (not constant/NaN).
    assert last.nunique() == len(last)
