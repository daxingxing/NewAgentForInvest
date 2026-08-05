# NewAgentForInvest

My first agent to invest in the China stock market.

## Contents

- [`docs/STRATEGY.md`](docs/STRATEGY.md) — the investment strategy: universe,
  factor model, portfolio construction, and risk rules.
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md) — the step-by-step operating
  playbook: setup, weekly risk checks, monthly rebalance, trade logging,
  quarterly review.
- [`src/`](src) — a Python scaffold implementing the strategy's logic
  (universe filtering, factor scoring, position sizing, trade log). It is
  **not** wired to a live data source or broker yet — see
  `docs/OPERATIONS.md` Step 0 before using it with real capital.

## Status

This is an early-stage scaffold. Before risking any real capital: implement
a real market-data source, backtest across multiple market regimes, and
paper-trade for at least 3 months, per `docs/OPERATIONS.md` Step 0. Nothing
in this repo should be treated as financial advice.
