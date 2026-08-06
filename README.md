# NewAgentForInvest

My first agent to invest in the China stock market.

A rules-based, backtestable rotation strategy over CSI 300 constituents:
a momentum + low-volatility composite factor, monthly rebalance, with an
explicit risk overlay (position/sector caps, volatility targeting, a
drawdown circuit breaker, and per-position stop-losses). Execution defaults
to a paper-trading mode that only logs orders -- nothing trades live until
you deliberately wire up a broker adapter.

## Start here

- [`docs/STRATEGY.md`](docs/STRATEGY.md) -- what the strategy is and why it's designed this way.
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md) -- step-by-step setup, daily/monthly operating cadence, monitoring checklist, and the go-live checklist.

## Quick start

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pytest tests/ -q                 # run the test suite (synthetic data, no network needed)
python -m src.main --config config/strategy.yaml --synthetic --force-rebalance  # offline demo run
```

## Layout

```
config/strategy.yaml     strategy, risk, cost, and execution configuration
src/data/                akshare-backed market data fetcher + synthetic data generator for offline dev
src/strategy/            factor computation (momentum, low-volatility) and target-weight construction
src/risk/                position/sector caps, volatility targeting, drawdown circuit breaker, stop-loss
src/backtest/            monthly-rebalance backtester with transaction costs
src/execution/           paper-trading broker adapter (default); live adapter is intentionally unimplemented
src/main.py              daily orchestrator: fetch -> mark-to-market -> stop-loss check -> rebalance -> log
tests/                   unit tests against synthetic data (no network required)
```

This is a framework you configure and are responsible for, not investment
advice -- see the "What this strategy is NOT" section in `docs/STRATEGY.md`
before risking real capital.
