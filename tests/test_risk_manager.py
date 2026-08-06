import numpy as np
import pandas as pd

from src.risk.risk_manager import (
    volatility_scalar, drawdown_scalar, compute_drawdown, apply_risk_overlay,
    check_stop_losses,
)


def test_volatility_scalar_scales_down_when_too_hot():
    s = volatility_scalar(realized_portfolio_vol=0.30, target_annual_volatility=0.15)
    assert s < 1.0


def test_volatility_scalar_clips_extremes():
    s_hot = volatility_scalar(0.60, 0.15, min_scalar=0.25, max_scalar=1.5)
    s_cold = volatility_scalar(0.01, 0.15, min_scalar=0.25, max_scalar=1.5)
    assert s_hot == 0.25
    assert s_cold == 1.5


def test_drawdown_scalar_thresholds():
    assert drawdown_scalar(0.05, 0.15, 0.25) == 1.0
    assert drawdown_scalar(0.25, 0.15, 0.25) == 0.0
    assert drawdown_scalar(0.30, 0.15, 0.25) == 0.0
    mid = drawdown_scalar(0.20, 0.15, 0.25)
    assert 0.0 < mid < 1.0


def test_compute_drawdown_zero_at_new_high():
    curve = pd.Series([100, 110, 105, 120])
    dd = compute_drawdown(curve)
    assert dd.iloc[-1] == 0.0
    assert dd.iloc[2] > 0.0


def test_apply_risk_overlay_reduces_exposure_in_drawdown():
    weights = pd.Series({"A": 0.5, "B": 0.5})
    cfg = {"risk": {"target_annual_volatility": 0.15,
                     "max_drawdown_deleverage": 0.15, "max_drawdown_flat": 0.25}}
    scaled, cash = apply_risk_overlay(weights, realized_portfolio_vol=0.15,
                                       current_drawdown=0.20, cfg=cfg)
    assert scaled.sum() < weights.sum()
    assert cash > 0


def test_check_stop_losses_flags_big_losers():
    entry = pd.Series({"A": 100.0, "B": 100.0})
    current = pd.Series({"A": 79.0, "B": 95.0})
    stopped = check_stop_losses(entry, current, stop_loss_per_position=0.20)
    assert list(stopped) == ["A"]
