import pandas as pd

from newagent.factors.compute import compute_composite
from newagent.portfolio.construct import build_universe, select_portfolio
from newagent.portfolio.risk import check_circuit_breaker, check_stop_losses


def test_build_universe_excludes_st_and_illiquid(synthetic_panel, config):
    as_of = sorted(synthetic_panel["date"].unique())[-1]
    panel = synthetic_panel.copy()
    victim = panel["symbol"].unique()[0]
    panel.loc[(panel["date"] == as_of) & (panel["symbol"] == victim), "is_st"] = True

    universe = build_universe(panel, as_of, config)
    assert victim not in universe
    assert len(universe) < panel["symbol"].nunique()


def test_select_portfolio_respects_position_and_sector_caps(synthetic_panel, config):
    as_of = sorted(synthetic_panel["date"].unique())[-1]
    universe = build_universe(synthetic_panel, as_of, config)
    scores = compute_composite(
        synthetic_panel, as_of, config.factor_weights, config.factors.winsorize_pct
    )
    weights = select_portfolio(scores, universe, [], config)

    assert len(weights) <= config.portfolio.top_n
    assert (weights <= config.portfolio.max_position_weight + 1e-9).all()
    assert weights.sum() <= 1.0 + 1e-9

    sectors = scores.loc[weights.index, "sector"]
    sector_totals = weights.groupby(sectors).sum()
    assert (sector_totals <= config.portfolio.max_sector_weight + 1e-9).all()


def test_select_portfolio_hysteresis_keeps_held_name_within_band(synthetic_panel, config):
    as_of = sorted(synthetic_panel["date"].unique())[-1]
    universe = build_universe(synthetic_panel, as_of, config)
    scores = compute_composite(
        synthetic_panel, as_of, config.factor_weights, config.factors.winsorize_pct
    )
    ranked = scores.sort_values("score", ascending=False)
    just_outside_top_n = ranked.index[config.portfolio.top_n]  # rank N+1

    weights = select_portfolio(scores, universe, [just_outside_top_n], config)
    assert just_outside_top_n in weights.index


def test_check_stop_losses_flags_breach():
    actions = check_stop_losses(
        holdings={"AAA": 0.1},
        entry_prices={"AAA": 100.0},
        current_prices={"AAA": 75.0},
        stop_loss_pct=0.20,
    )
    assert len(actions) == 1
    assert actions[0].kind == "SELL"
    assert actions[0].symbol == "AAA"


def test_check_stop_losses_no_action_within_tolerance():
    actions = check_stop_losses(
        holdings={"AAA": 0.1},
        entry_prices={"AAA": 100.0},
        current_prices={"AAA": 90.0},
        stop_loss_pct=0.20,
    )
    assert actions == []


def test_check_circuit_breaker_triggers_on_drawdown():
    nav = pd.Series([1.0, 1.2, 1.0], index=pd.date_range("2024-01-01", periods=3))
    action = check_circuit_breaker(nav, drawdown_threshold_pct=0.15, reduction_pct=0.5)
    assert action.kind == "REDUCE_ALL"


def test_check_circuit_breaker_no_action_within_tolerance():
    nav = pd.Series([1.0, 1.05, 1.02], index=pd.date_range("2024-01-01", periods=3))
    action = check_circuit_breaker(nav, drawdown_threshold_pct=0.15, reduction_pct=0.5)
    assert action.kind == "NO_ACTION"
