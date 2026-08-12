# Operations Runbook

This document is the step-by-step checklist for running the QVM
strategy (see `docs/STRATEGY.md`). Follow it in order; do not skip the
pre-trade checks.

## 0. One-Time Setup

1. Install dependencies:
   ```bash
   python -m venv .venv && source .venv/bin/activate
   pip install -r requirements.txt
   ```
2. Confirm data access: this project uses `akshare` (free, no key
   required) for prices/fundamentals/index constituents. If you later
   switch to `tushare` for higher reliability, set `TUSHARE_TOKEN` as
   an environment variable — never commit it to the repo.
3. Open a brokerage account that supports the CSI 300 universe and
   confirm: commission schedule, T+1 settlement, and whether API
   trading is available (manual order entry is fine for v1 — this
   repo produces an order list, it does not auto-submit orders).
4. Paper-trade or backtest for at least one full quarter before
   committing real capital. Do not skip this.

## 1. Monthly Rebalance Cycle (first trading day of each month)

1. **Refresh data**
   ```bash
   python -m src.main fetch --universe csi300
   ```
   Pulls latest constituents, daily prices, and fundamentals into
   local cache.

2. **Compute factors & scores**
   ```bash
   python -m src.main score --date <YYYY-MM-DD>
   ```
   Produces a ranked table of the eligible universe with composite
   scores.

3. **Generate target portfolio**
   ```bash
   python -m src.main construct --date <YYYY-MM-DD> --top-n 25
   ```
   Applies caps and hysteresis band from `config/strategy.yaml`,
   outputs `target_portfolio.csv` (ticker, target weight, target
   shares given current NAV).

4. **Diff against current holdings**
   ```bash
   python -m src.main diff --current holdings.csv --target target_portfolio.csv
   ```
   Produces `orders.csv`: buy/sell list with quantities.

5. **Pre-trade manual checks** (do this before submitting anything):
   - [ ] No order is for a stock currently suspended or at
         limit-up/limit-down (script flags these, but re-verify)
   - [ ] No single order exceeds ~10% of the stock's 20-day average
         volume (avoid moving the price)
   - [ ] Cash buffer after all buys is still ≥ 3% of NAV
   - [ ] Sector exposure post-trade respects the 30% cap
   - [ ] Sells are queued before buys where possible (T+1 settlement
         means sell proceeds aren't available same-day, but queuing
         order matters for planning)

6. **Execute orders**
   - Submit through your broker (manual or API). Use limit orders
     priced within ~0.5% of last trade to control slippage; do not
     chase price.
   - Record actual fill price/quantity/time in `holdings.csv` and
     `trade_log.csv` as you go — this is the source of truth, not the
     target file.

7. **Confirm settlement** the next trading day (T+1) before treating
   the rebalance as complete.

## 2. Weekly Risk Check (every trading week, between rebalances)

1. ```bash
   python -m src.main risk-check --current holdings.csv
   ```
2. Review flags:
   - Any position down ≥15% from entry → stop-loss exit, execute
     same day if possible, next trading day at latest.
   - Portfolio drawdown ≥20% from peak → apply circuit breaker
     (reduce equity exposure to 50%, halt new buys).
   - Sector cap breach from price drift alone → trim largest offender
     back to cap.
   - Liquidity floor breach for 5+ consecutive days → stage exit over
     3 trading days.
3. Log every forced action (what, why, when) in `trade_log.csv` — the
   risk-check script is advisory, a human confirms every trade before
   it's placed.

## 3. Daily (lightweight, ~5 min)

- Check for trading halts/suspensions on held names.
- Check for major news/announcements on held names (earnings warnings,
  regulatory action, index removal) — the factor model is monthly and
  will not react same-day to news; a human judgment call is expected
  here on whether to pre-empt the next rebalance.

## 4. Monthly/Quarterly Review

- Monthly: compare realized portfolio return vs. CSI 300 benchmark,
  log turnover and realized transaction costs vs. the assumptions in
  `docs/STRATEGY.md` §7.
- Quarterly: run a fresh backtest over the trailing period using
  actual fills (not model fills) to check for slippage/model drift.
  Re-tuning factor weights requires backtesting the change over the
  full history first — never adjust weights live without doing so.

## 5. Emergency Procedures

- **Data feed down:** do not force a rebalance on stale data; delay
  up to 3 trading days, log the delay and reason.
- **Broker outage / can't execute:** hold current positions, re-check
  risk rules manually (stop-losses still apply — call the broker or
  use a backup channel if the platform is unreachable and a stop-loss
  is breached).
- **Market-wide circuit breaker / trading halt:** no action required
  beyond normal risk monitoring once trading resumes.

## 6. File Layout Reference

```
holdings.csv        # current live positions (source of truth, hand-maintained)
trade_log.csv       # append-only log of every executed trade
target_portfolio.csv# output of `construct`, overwritten each rebalance
orders.csv          # output of `diff`, overwritten each rebalance
config/strategy.yaml# all tunable parameters — see inline comments
```

`holdings.csv` and `trade_log.csv` are operator-owned records of real
money and are intentionally **not** committed to this repo (see
`.gitignore`) — keep them in your own secured storage.
