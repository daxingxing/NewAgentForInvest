# Operations Playbook

Detailed, step-by-step operating procedure for running the strategy defined in
`docs/STRATEGY.md`. Follow the steps in order — do not skip Step 0.

## Step 0 — Validate Before Risking Capital (one-time, blocking)

1. Implement the strategy rules as code (see `src/` scaffold in this repo).
2. **Backtest** on at least 5 years of historical CSI 300 + CSI 500 data,
   including at least one bear-market period (e.g. 2018, 2022).
   - Check for survivorship bias: the historical universe must include
     stocks that were later delisted or removed from the index, not just
     today's constituents.
   - Include realistic transaction costs (commission + stamp duty + slippage
     — for China A-shares budget roughly 0.15–0.3% round-trip minimum).
3. **Paper-trade** the strategy for a minimum of 3 months with live data
   before committing real capital. Track it exactly like a real account
   (see Step 4, trade log).
4. Only move to live capital once paper-trading results are consistent with
   backtest expectations (return, volatility, drawdown all in the same
   ballpark). If they diverge significantly, the model has a bug or a
   look-ahead bias — find it before going live.

## Step 1 — Data & Account Setup (one-time)

1. Choose a data source for A-share fundamentals + prices (e.g. a licensed
   market data vendor or your broker's API). Do not hardcode credentials in
   the repo — use environment variables / a local `.env` file that is
   git-ignored.
2. Open/configure a brokerage account that supports API or manual order
   entry for the Shanghai/Shenzhen exchanges.
3. Set up a dedicated tracking spreadsheet or database for the trade log
   (Step 4) — separate from the broker's own statements, so you have an
   independent record.

## Step 2 — Weekly Risk Check (no trading, ~15 min)

Run every week between full rebalances:

1. Pull current prices for all holdings.
2. Check each position against its 15% stop-loss level (Strategy §4).
   - Any breach → queue a sell order for the next trading session, log the
     reason as "stop-loss".
3. Compute portfolio drawdown from peak equity.
   - If > 20% → halve equity exposure, pause new entries, log the action and
     the reason.
4. Scan holdings for corporate actions: trading suspensions, ST
   redesignation, restructuring announcements. Flag any for ad hoc review.

## Step 3 — Monthly Rebalance (full cycle, ~1–2 hrs)

1. **Refresh universe:** pull current CSI 300 + CSI 500 constituents, apply
   the exclusion filters (Strategy §2).
2. **Score:** compute the four factor groups for every eligible stock,
   z-score, combine into the composite score (Strategy §3).
3. **Rank:** produce the candidate list (top decile / top N).
4. **Compare to current holdings:**
   - Names that fell out of the candidate list → sell.
   - Names newly in the candidate list, not currently held → candidates to
     buy, subject to position cap (8%) and sector cap (30%).
   - Run the correlation check (Strategy §4) before finalizing new entries.
5. **Size orders:** target equal weight across the target holding count
   (15–25 names), respecting the 5–10% cash buffer.
6. **Execute:**
   - Place sell orders first, wait for fills, then place buy orders — avoid
     being over-invested mid-rebalance.
   - Use limit orders at or near the last trade price; avoid market orders
     on thin names to control slippage.
7. **Log every trade** (Step 4) immediately after execution, not at the end
   of the day.

## Step 4 — Trade & Decision Log (ongoing)

For every trade, record:

- Date, ticker, action (buy/sell), quantity, price, total cost including fees.
- Trigger: which rule fired ("monthly rebalance — new entry", "stop-loss",
  "drawdown circuit breaker", etc.).
- Any manual override and the reason (Strategy §7 — these must be justified
  in writing).

For every month, record portfolio value, cash balance, benchmark value, and
the review metrics from Strategy §6.

## Step 5 — Quarterly Strategy Review

1. Compare realized performance (return, volatility, drawdown, turnover,
   win rate) against the benchmark and against backtest expectations.
2. Review factor weight performance — did value, quality, growth, or
   momentum contribute or detract this quarter? Consider incremental weight
   adjustments only with justification (avoid overfitting to one quarter).
3. Review every stop-loss and circuit-breaker event: was it a false signal
   or a genuinely avoided loss?
4. Decide: continue as-is, adjust parameters, or (if paper-trading) extend
   the validation period.

## Step 6 — Incident Response

- **Data feed failure:** do not trade on stale or partial data; skip the
  cycle and log it rather than guessing.
- **Broker/API outage:** fall back to manual order entry via the broker's
  UI; never skip the stop-loss check because the API is down.
- **Unexpected large drawdown intraday (>10% in a day):** treat as an ad hoc
  trigger — do not wait for the weekly check.

## Cadence Summary

| Cadence | Action | Time budget |
|---|---|---|
| Daily | Monitor for suspensions/halts on holdings only (optional, lightweight) | ~5 min |
| Weekly | Stop-loss + drawdown check (Step 2) | ~15 min |
| Monthly | Full rebalance (Step 3) | ~1–2 hrs |
| Quarterly | Strategy review (Step 5) | ~1 hr |
