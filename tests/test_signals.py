import numpy as np
import pandas as pd

from src.strategy.signals import (
    select_top_n, weight_positions, apply_position_caps, apply_sector_caps,
    build_target_weights,
)


def test_select_top_n_drops_nan_and_respects_n():
    scores = pd.Series({"A": 1.0, "B": np.nan, "C": 3.0, "D": 2.0})
    selected = select_top_n(scores, top_n=2)
    assert list(selected) == ["C", "D"]


def test_weight_positions_equal_sums_to_one():
    selected = pd.Index(["A", "B", "C"])
    w = weight_positions(selected, vol=None, scheme="equal")
    assert np.isclose(w.sum(), 1.0)
    assert np.allclose(w.values, 1 / 3)


def test_weight_positions_inverse_volatility_favors_low_vol():
    selected = pd.Index(["A", "B"])
    vol = pd.Series({"A": 0.1, "B": 0.4})
    w = weight_positions(selected, vol, scheme="inverse_volatility")
    assert np.isclose(w.sum(), 1.0)
    assert w["A"] > w["B"]


def test_apply_position_caps_redistributes_excess():
    w = pd.Series({"A": 0.5, "B": 0.3, "C": 0.2})
    capped = apply_position_caps(w, max_position_weight=0.35)
    assert capped["A"] <= 0.35 + 1e-9
    assert np.isclose(capped.sum(), 1.0)


def test_apply_sector_caps_limits_sector_total():
    w = pd.Series({"A": 0.4, "B": 0.3, "C": 0.3})
    sector_map = pd.Series({"A": "Tech", "B": "Tech", "C": "Finance"})
    capped = apply_sector_caps(w, sector_map, max_sector_weight=0.5)
    tech_total = capped[["A", "B"]].sum()
    assert tech_total <= 0.5 + 1e-9
    assert np.isclose(capped.sum(), 1.0)


def test_build_target_weights_end_to_end():
    scores = pd.Series({"A": 3.0, "B": 2.0, "C": 1.0, "D": np.nan})
    vol = pd.Series({"A": 0.2, "B": 0.2, "C": 0.2, "D": 0.2})
    sector_map = pd.Series({"A": "Tech", "B": "Tech", "C": "Finance", "D": "Finance"})
    cfg = {
        "selection": {"top_n": 3, "weighting_scheme": "equal"},
        "risk": {"max_position_weight": 0.5, "max_sector_weight": 0.9},
    }
    w = build_target_weights(scores, vol, sector_map, cfg)
    assert set(w.index) == {"A", "B", "C"}
    assert np.isclose(w.sum(), 1.0)
