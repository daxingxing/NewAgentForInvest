# Operations Runbook

This document defines the day-to-day and month-to-month operational steps for running the
strategy described in `STRATEGY.md`. It assumes a **paper-trading** deployment unless/until
the capital rollout plan (Strategy §8) explicitly authorizes live orders.

## 0. Prerequisites

- [ ] Market data source configured (e.g., AkShare / Tushare Pro / a licensed vendor) for:
      daily OHLCV, fundamentals (PE/PB/ROE/debt), index constituents, ST-flag status.
- [ ] Broker/paper-trading API credentials stored as environment variables or a secrets
      manager — **never committed to the repo**.
- [ ] Backtest of the current `config/strategy_config.yaml` parameters completed and reviewed.
- [ ] Logging/alerting destination configured (file log at minimum; Slack/email optional).

## 1. Daily Workflow (every trading day)

1. **Data refresh (T, pre-open)**
   - Pull prior-day EOD prices, corporate actions (splits/dividends), and any overnight
     fundamental updates.
   - Validate data completeness (row counts, null checks) before use; halt and alert on
     data-quality failures rather than trading on stale/partial data.
2. **Universe & flag check**
   - Refresh ST/*ST flags, suspension status, and index constituent changes.
   - Drop any held position that newly fails an exclusion rule; flag for exit.
3. **Risk checks**
   - Compute current portfolio drawdown vs. peak NAV; if breaching the -20% circuit
     breaker, disable new-buy logic for the day.
   - Check each held position against its trailing stop-loss level.
4. **Order generation (if any triggers fired)**
   - Stop-loss exits and hard-trigger exits (ST flag, suspension) are generated daily,
     independent of the monthly rebalance.
   - Write the day's intended orders to an order log (ticker, side, qty, reason, timestamp)
     **before** submission.
5. **Execution**
   - Paper mode: simulate fills at next-open or VWAP proxy; record simulated fills.
   - Live mode (only once authorized per Strategy §8): submit via broker API, split large
     orders across the first hour of trading (TWAP-style) to reduce impact; confirm fills.
6. **Reconciliation**
   - Compare expected vs. actual (or simulated) fills; update position book and cash balance.
   - Log end-of-day NAV, positions, and any discrepancies.

## 2. Monthly Rebalance (first trading day of month)

1. Recompute factor scores for the full eligible universe using data as of prior close.
2. Rank and select the top-N basket; apply the 1.5×N buffer rule against current holdings.
3. Compute target weights (score-weighted, capped per Strategy §4).
4. Diff target weights vs. current holdings → generate a buy/sell order list.
5. Review the order list against risk limits (position cap, sector cap, cash buffer) before
   execution — reject/trim any order that would breach a limit.
6. Execute over 1-2 sessions (see Daily Workflow §5); log every order with the rebalance
   date and target weight for audit purposes.
7. Post-rebalance: verify realized weights are within tolerance (±0.5%) of targets.

## 3. Weekly Review

- Generate a performance report: cumulative return, drawdown, Sharpe, turnover, and
  benchmark-relative return vs. CSI 300.
- Spot-check for data anomalies (e.g., a factor score computed from stale fundamentals).
- Confirm no exclusion-list stock is still held (data lag safety net).

## 4. Monthly Review

- Full factor attribution: which factor(s) drove returns/losses this month.
- Compare live/paper tracking error against the original backtest; this is the gate for
  advancing (or rolling back) the capital-stage in Strategy §8.
- Review and, if needed, propose parameter changes to `config/strategy_config.yaml` —
  changes should be backtested before being applied live.

## 5. Incident Handling

- **Data outage**: skip trading actions for the day; do not trade on stale/incomplete data;
  alert and log the gap.
- **Broker/API failure**: halt new order submission; reconcile any partially-filled orders
  manually before resuming automated flow.
- **Circuit breaker triggered**: no new buys until portfolio drawdown recovers per Strategy
  §4; continue to honor stop-losses and hard-trigger exits.

## 6. Change Management

- All parameter changes go through: backtest → paper-trade validation → PR review →
  merge → deploy. No direct edits to live config without this sequence.
