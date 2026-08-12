# NewAgentForInvest

My first agent to invest in the China A-share stock market.

A rules-based, monthly-rebalanced multi-factor (Quality / Value /
Momentum) long-only strategy over the CSI 300 universe, with explicit
risk controls and a documented operations runbook — no discretionary
stock-picking, no leverage.

- **Strategy details:** [docs/STRATEGY.md](docs/STRATEGY.md) — universe,
  factors, portfolio construction, rebalance cadence, risk controls.
- **How to run it:** [docs/OPERATIONS.md](docs/OPERATIONS.md) —
  step-by-step monthly rebalance cycle, weekly risk checks, and
  emergency procedures.
- **Configuration:** [config/strategy.yaml](config/strategy.yaml) — all
  tunable parameters (factor weights, position caps, risk thresholds).

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python -m src.main fetch --universe csi300
python -m src.main score --date 2026-08-01
python -m src.main construct --date 2026-08-01
python -m src.main diff --nav 1000000
python -m src.main risk-check
```

This produces `target_portfolio.csv` and `orders.csv` — a proposed
trade list for a human to review and execute through their broker. It
does **not** place trades automatically.

**Before risking real capital:** read `docs/STRATEGY.md` in full,
backtest over your own history window, and paper-trade for at least
one quarter per `docs/OPERATIONS.md` §0.
