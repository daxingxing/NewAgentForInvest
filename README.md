# NewAgentForInvest

My first agent to Invest China Stock Market.

This repo is a research/decision-support framework for a rules-based
A-share investing strategy. It screens candidates and monitors
holdings — **it never places, modifies, or cancels a brokerage order**.
Every trade decision goes through the human checklist in
`docs/OPERATIONS.md`.

- [`docs/STRATEGY.md`](docs/STRATEGY.md) — investment philosophy,
  universe, factor screen, position sizing, and risk rules.
- [`docs/OPERATIONS.md`](docs/OPERATIONS.md) — the day-to-day/week-to-week
  runbook, including the pre-trade decision checklist.

## Quick start

```bash
pip install -r requirements.txt
cp config/settings.example.yaml config/settings.yaml   # then edit to taste
python src/screener.py --output reports/screen_$(date +%Y%m%d).csv
```

`src/data.py` wires this up against [akshare](https://github.com/akfamily/akshare)
for free A-share market data. `fetch_fundamentals()` is left as a
`NotImplementedError` stub — akshare's financial-indicator endpoint
column names shift across releases, so map them against the version
you actually install before running a full screen.

## Status

Early scaffold: strategy rules and the screening/monitoring pipeline
are defined, but the fundamentals data source still needs to be wired
up and the whole pipeline needs a dry run against real data before it's
trustworthy. Treat every output as a candidate list to investigate, not
a signal to act on.
