from newagent.backtest.engine import get_monthly_rebalance_dates, run_backtest


def test_get_monthly_rebalance_dates_one_per_month(synthetic_panel):
    dates = get_monthly_rebalance_dates(synthetic_panel)
    months = {(d.year, d.month) for d in dates}
    assert len(months) == len(dates)


def test_run_backtest_produces_summary(synthetic_panel, config):
    result = run_backtest(synthetic_panel, config)
    assert not result["nav_history"].empty
    assert result["nav_history"].iloc[0] == 1.0

    summary = result["summary"]
    for key in ["total_return", "cagr", "annualized_vol", "sharpe", "max_drawdown"]:
        assert key in summary

    # turnover should never exceed the fully-invested weight (each rebalance
    # can, at most, sell everything and buy everything back)
    assert (result["turnover_history"] <= 1.0 + 1e-9).all()
