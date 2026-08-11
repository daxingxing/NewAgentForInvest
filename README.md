# NewAgentForInvest
My first agent to Invest China Stock Market

## Documentation

- [`STRATEGY.md`](./STRATEGY.md) — the investment strategy: universe, factor model,
  position sizing, risk controls, and rebalance rules.
- [`OPERATIONS.md`](./OPERATIONS.md) — the operations runbook: daily/monthly workflow,
  execution steps, monitoring, and incident handling.
- [`config/strategy_config.yaml`](./config/strategy_config.yaml) — the tunable parameters
  referenced by `STRATEGY.md`.

**Status**: strategy design + runbook only, no live trading code yet. The current
configuration defaults to `mode: paper` and should stay there until the capital rollout
plan in `STRATEGY.md` (§8) has been satisfied. Nothing in this repo is financial advice.
