# NewAgentForInvest

My first agent to invest in the China stock market: a rules-based,
multi-factor quantitative strategy with a companion CLI that implements the
day-to-day and month-to-month operating procedure.

- **Strategy design**: [`docs/STRATEGY.md`](docs/STRATEGY.md) — universe
  selection, factors, portfolio construction, risk management,
  rebalancing, and backtesting methodology.
- **Operations runbook**: [`docs/OPERATIONS.md`](docs/OPERATIONS.md) —
  the exact step-by-step commands to run daily and at each monthly
  rebalance, including manual order-execution guidance (this project does
  not place live trades).

## Quick start

```bash
pip install -r requirements.txt
pytest tests/                       # sanity-check the environment

# Point config/strategy.yaml `data.csv_dir` at a directory containing a
# market.csv panel (see src/newagent/data/loader.py for the schema), then:
python -m newagent.cli screen        # rebuild the eligible universe
python -m newagent.cli score         # compute factor scores
python -m newagent.cli construct     # build the target portfolio
python -m newagent.cli diff          # compare target vs. current holdings
python -m newagent.cli backtest      # run the historical backtest
```

Strategy parameters (universe, factor weights, position/sector caps,
risk thresholds) live in [`config/strategy.yaml`](config/strategy.yaml).

## Project layout

```
config/strategy.yaml     strategy parameters
docs/STRATEGY.md         strategy design and rationale
docs/OPERATIONS.md       operational runbook
src/newagent/
  data/loader.py         market data panel loading (CSV, or a hook for a live source)
  factors/compute.py     value / quality / momentum / growth factor scoring
  portfolio/construct.py universe screening + target portfolio construction
  portfolio/risk.py      stop-loss and portfolio circuit-breaker checks
  backtest/engine.py     monthly-rebalance backtest
  cli.py                 command-line entrypoint (see docs/OPERATIONS.md)
tests/                   unit tests against a synthetic data panel
```
