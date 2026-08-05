import pandas as pd

from newagentforinvest.risk import run_risk_checks

RISK_CFG = {
    "stop_loss_pct": 0.15,
    "drawdown_circuit_breaker_pct": 0.12,
    "position_drift_trim_weight": 0.08,
    "liquidity_exit_percentile": 10,
    "market_circuit_breaker_pct": 0.05,
}


def test_stop_loss_triggers_forced_exit():
    positions = pd.DataFrame(
        {"weight": [0.05], "cost_basis": [100.0], "last_price": [80.0]},
        index=["600000.SH"],
    )
    result = run_risk_checks(
        positions, nav_high_water_mark=1.0, current_nav=1.0,
        universe_liquidity_percentile=pd.Series(dtype=float), risk_cfg=RISK_CFG,
    )
    assert "600000.SH" in result.forced_exits


def test_drawdown_circuit_breaker_triggers_exposure_cut():
    result = run_risk_checks(
        pd.DataFrame(columns=["weight", "cost_basis", "last_price"]),
        nav_high_water_mark=1.0,
        current_nav=0.85,
        universe_liquidity_percentile=pd.Series(dtype=float),
        risk_cfg=RISK_CFG,
    )
    assert result.exposure_cut is True


def test_no_triggers_on_healthy_portfolio():
    positions = pd.DataFrame(
        {"weight": [0.03], "cost_basis": [100.0], "last_price": [105.0]},
        index=["600000.SH"],
    )
    result = run_risk_checks(
        positions, nav_high_water_mark=1.0, current_nav=1.0,
        universe_liquidity_percentile=pd.Series({"600000.SH": 50}), risk_cfg=RISK_CFG,
    )
    assert result.forced_exits == []
    assert result.exposure_cut is False
    assert result.trims == {}
