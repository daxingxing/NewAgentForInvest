"""Monthly rebalance orchestration. See docs/OPERATIONS.md Step 3.

This wires the modules together but does NOT ship a live data/broker
connection — plug in real implementations of `StockDataSource` (universe.py)
and `FundamentalsDataSource` (factors.py) before running against real
capital. Until then this is a template you can run against mock/backtest
data.
"""

import sys

from config import DEFAULT_CONFIG
from factors import rank_candidates, score_universe
from portfolio import target_position_weights
from universe import build_universe


def run_monthly_rebalance(data_source, fundamentals_source, config=DEFAULT_CONFIG):
    """Executes the read-only planning half of docs/OPERATIONS.md Step 3
    (steps 1-5: refresh universe -> score -> rank -> target weights).
    Order execution (step 6) is intentionally left to a broker-specific
    integration, since it is irreversible and must never run unattended
    without an explicit, reviewed connection to a real account.
    """
    universe = build_universe(data_source, config.universe)
    if not universe:
        raise RuntimeError("Universe is empty after filtering — check data source / filters")

    scores = score_universe(universe, fundamentals_source, config.factor_weights)
    candidates = rank_candidates(scores, top_n=config.portfolio.max_positions)
    weights = target_position_weights(candidates, config.portfolio)

    return {
        "universe_size": len(universe),
        "candidates": candidates,
        "target_weights": weights,
    }


if __name__ == "__main__":
    print(
        "No live data source is wired up yet. Implement StockDataSource "
        "(src/universe.py) and FundamentalsDataSource (src/factors.py) "
        "against your market-data provider, then call run_monthly_rebalance() "
        "with those implementations. See docs/OPERATIONS.md Step 0 for the "
        "required backtest/paper-trade validation before using real capital.",
        file=sys.stderr,
    )
    sys.exit(1)
