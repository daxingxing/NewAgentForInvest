# NewAgentForInvest

My first agent to invest in the China stock market.

A rule-based, multi-factor investment agent for China A-shares
(CSI 300 / CSI 500). See **[STRATEGY.md](STRATEGY.md)** for the full
strategy definition, risk rules, and day-to-day operating procedure.

**This agent is paper-trading (simulation) only.** It does not place
real orders — see STRATEGY.md section 7 for what going live actually
requires.

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e . -r requirements.txt
```

## Run the daily procedure (paper mode)

```bash
python -m newagentforinvest.main
```

Writes a report to `state/daily_report_<date>.json`.

## Run tests

```bash
pytest tests/
```

## Project layout

```
STRATEGY.md              strategy definition + operating procedure
config/strategy.yaml      all tunable strategy parameters
src/newagentforinvest/
  data.py                 market data access (akshare)
  factors.py               value / quality / momentum / low-vol scoring
  portfolio.py              target portfolio construction + order diffing
  risk.py                    daily risk checks (stop loss, drawdown, etc.)
  backtest.py                 vectorized backtest for parameter validation
  execution.py                 paper-mode order simulation (live = NotImplementedError)
  main.py                       daily orchestration entry point
tests/                    unit tests for factors, portfolio, and risk logic
```

## Status

This is the initial scaffold: strategy rules, config, and the
factor/portfolio/risk/backtest logic are implemented and unit-tested.
Live market data plumbing (`data_refresh`) and wiring it into
`main.py`'s daily run are the next steps — see the TODOs in `main.py`.
