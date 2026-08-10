# Operations Runbook

Detailed step-by-step procedure for running the strategy described in
[`STRATEGY.md`](./STRATEGY.md). Split into a daily monitoring loop and a
monthly rebalance loop.

## 0. One-time setup

1. Install dependencies: `pip install -r requirements.txt`
2. Choose a data source and configure it in `config/strategy.yaml`:
   - `csv` (default) — point `data.csv_dir` at a directory of daily OHLCV +
     fundamentals CSVs (see `src/newagent/data/loader.py` for expected
     schema). Use this for backtesting with historical data you already
     have.
   - `akshare` — for live/near-live China market data, install `akshare`
     (`pip install akshare`) and set `data.source: akshare`. Requires
     internet access; respect the provider's rate limits.
3. Set portfolio parameters (universe, N, weight caps, stop-loss %) in
   `config/strategy.yaml`.
4. Run the test suite to confirm the environment is sane:
   `pytest tests/`

## 1. Daily loop (every trading day, run after market close ~15:30 CST)

1. **Pull data**: `python -m newagent.cli update-data`
   - Fetches/refreshes prices and fundamentals for the current universe.
   - Verify the run log shows no missing symbols; investigate gaps before
     proceeding (a stock missing data for >2 days should be treated as
     suspended and excluded, not silently skipped).
2. **Compute risk checks**: `python -m newagent.cli risk-check`
   - Evaluates every held position against the 20% stop-loss.
   - Evaluates portfolio drawdown against the 15% circuit breaker.
   - Output: an action list (`SELL <symbol>` for stop-losses,
     `REDUCE_ALL 50%` if the circuit breaker fires, or `NO_ACTION`).
3. **If action list is non-empty**: execute those trades manually through
   your broker (see "Order execution" below), same day, before continuing
   any other rebalancing logic. Risk-reduction trades are never deferred.
4. **Log NAV**: `python -m newagent.cli log-nav` — appends today's portfolio
   value and cash balance to `state/nav_history.csv` for performance
   tracking.

## 2. Monthly rebalance (first trading day of each month)

1. **Refresh universe**: `python -m newagent.cli screen` — rebuilds the
   eligible universe (index constituents minus ST/suspended/illiquid
   names) and prints the count for a sanity check (expect roughly the full
   index size minus single-digit-percent exclusions).
2. **Score & rank**: `python -m newagent.cli score` — computes factor
   z-scores and the composite score for every name in the universe, writes
   `state/scores_<date>.csv`.
3. **Construct target portfolio**: `python -m newagent.cli construct` —
   applies the top-N selection with the hysteresis band, weight caps, and
   cash buffer; writes `state/target_weights_<date>.csv`.
4. **Diff against current holdings**: `python -m newagent.cli diff` —
   compares target weights to current holdings and produces a trade list
   (symbol, side, target shares) sized to current portfolio value.
5. **Review the trade list by hand** before sending any orders:
   - Confirm no single order exceeds a sane % of that stock's recent daily
     traded volume (avoid moving the price / failing to fill near a limit).
   - Confirm sells are sequenced before buys where T+1 settlement applies.
6. **Execute** (see below), then run `python -m newagent.cli log-nav` and
   commit `state/*.csv` changes so the account's history is auditable.

## 3. Order execution (manual, every trade)

This project does not place live orders — it produces a target trade list.
You execute trades yourself through your broker's terminal/app. For each
order:

1. Use limit orders, not market orders, priced at or inside the current
   bid/ask — China A-share limit-up/limit-down bands mean a market order
   can execute far from the last traded price.
2. Avoid the first 15 and last 15 minutes of the session (09:30-09:45,
   14:45-15:00 CST) where volatility and spread are typically widest.
3. If a name is at or near its daily price limit, skip it this session and
   re-attempt at the next rebalance/risk-check cycle rather than chasing
   the limit.
4. Record the fill (price, quantity, timestamp) in
   `state/trade_log.csv` — this is the source of truth for actual holdings,
   separate from the *target* weights file.

## 4. Monthly review (after rebalance completes)

1. `python -m newagent.cli report --period 1M` — generates return,
   volatility, Sharpe, max drawdown, and turnover for the trailing month
   and since inception, benchmarked against the CSI 300 total-return index.
2. Compare factor attribution to expectations; if one factor family has
   been the sole driver of returns for 3+ consecutive months, treat it as
   a flag to review (possible regime shift or overfit weighting) rather
   than an automatic weight change.
3. File the report (e.g. `docs/reports/<year>-<month>.md`) so strategy
   drift is visible over time.

## 5. Quarterly review

1. Re-run the full backtest (`python -m newagent.cli backtest`) including
   the most recent quarter, and compare live performance to what the
   backtest would have predicted for the same period — large divergence
   indicates implementation slippage (fills, timing, data lag) worth
   investigating.
2. Re-validate factor weights only using data through the prior
   out-of-sample cutoff; do not retune on the most recent quarter's
   results directly (that is look-ahead bias).
