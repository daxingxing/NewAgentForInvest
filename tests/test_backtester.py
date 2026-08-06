from src.data.fetch import generate_synthetic_universe
from src.backtest.backtester import run_backtest, performance_summary


def _cfg():
    return {
        "rebalance": {"day_of_month": 1},
        "factors": {
            "momentum": {"lookback_days": 60, "skip_days": 5, "weight": 0.6},
            "low_volatility": {"lookback_days": 30, "weight": 0.4},
        },
        "selection": {"top_n": 10, "weighting_scheme": "inverse_volatility"},
        "risk": {
            "max_position_weight": 0.15,
            "max_sector_weight": 0.4,
            "target_annual_volatility": 0.15,
            "max_drawdown_deleverage": 0.15,
            "max_drawdown_flat": 0.25,
            "stop_loss_per_position": 0.20,
        },
        "costs": {"commission_bps": 3, "stamp_duty_bps": 5, "slippage_bps": 5},
        "backtest": {"start_date": "2020-06-01", "end_date": "2021-12-31",
                     "initial_capital": 1_000_000},
    }


def test_run_backtest_produces_equity_curve_without_lookahead_blowup():
    data = generate_synthetic_universe(n_symbols=20, start_date="2020-01-01", end_date="2021-12-31")
    cfg = _cfg()
    result = run_backtest(data["prices"], data["meta"].set_index("symbol")["industry"], cfg)
    curve = result["equity_curve"].dropna()
    assert len(curve) > 100
    assert curve.iloc[0] > 0
    assert not curve.isna().any()


def test_performance_summary_keys():
    data = generate_synthetic_universe(n_symbols=20, start_date="2020-01-01", end_date="2021-12-31")
    cfg = _cfg()
    result = run_backtest(data["prices"], data["meta"].set_index("symbol")["industry"], cfg)
    summary = performance_summary(result["equity_curve"].dropna())
    for key in ("total_return", "cagr", "annual_volatility", "sharpe", "max_drawdown"):
        assert key in summary
