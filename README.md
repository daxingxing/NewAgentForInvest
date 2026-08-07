# NewAgentForInvest

My first agent to invest in the China A-share stock market.

## Status

The strategy design and operational playbook are drafted; the execution
code under `src/` has not been built yet (see "Suggested Next Implementation
Steps" in `docs/OPERATIONS.md`).

## Docs

- [`docs/STRATEGY.md`](docs/STRATEGY.md) — the investment strategy: universe,
  factor model, portfolio construction, rebalancing, and risk rules.
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md) — the step-by-step operational
  playbook for running the strategy (monthly/quarterly cycles, daily risk
  checks, record-keeping).
- [`config/strategy_config.yaml`](config/strategy_config.yaml) — all tunable
  strategy parameters in one place.

**Not financial advice.** This is a personal, educational research project.
See the disclaimer at the top of `docs/STRATEGY.md`.
