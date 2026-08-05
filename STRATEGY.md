# Investment Strategy & Operations Manual

This document defines the investment strategy for this agent and the
step-by-step operating procedure for running it. It is written for the
China A-share market (CSI 300 / CSI 500 universe) and is designed to be
mechanical and rule-based so it can be automated and audited.

> **Scope note:** This agent runs in **paper-trading (simulation) mode
> only**. It never places real orders. Wiring it to a real broker requires
> a human to explicitly configure broker credentials and flip a live-trading
> flag — see "Going live" at the end of this document.

## 1. Objective

- Benchmark: CSI 300 (000300.SH)
- Target: modest, risk-controlled excess return over the benchmark,
  not maximum return. Capital preservation takes priority over alpha.
- Time horizon: multi-month holding periods, monthly rebalance cadence.

## 2. Strategy: Multi-Factor Quant (Value + Quality + Momentum)

A cross-sectional ranking strategy over a liquid, non-ST universe.

### 2.1 Universe filtering (run every rebalance)

Exclude a stock if any of the following hold:
1. ST / *ST / delisting-risk designation
2. Listed less than 250 trading days (avoid new-listing volatility)
3. Free-float market cap below the 20th percentile of the universe
4. Average daily turnover (60d) below the 20th percentile (liquidity floor)
5. Trading was suspended on any of the last 5 trading days

Remaining universe: CSI 300 + CSI 500 constituents that pass the above.

### 2.2 Factors

Compute a z-score for each factor within the universe, then combine:

| Factor | Signal | Weight |
|---|---|---|
| Value | inverse P/E (trailing, positive earnings only) and inverse P/B | 30% |
| Quality | ROE (ttm), debt-to-asset ratio (lower is better) | 30% |
| Momentum | 6-month price return, excluding the most recent month | 25% |
| Low volatility | inverse of 60-day realized volatility | 15% |

`composite_score = 0.30*value_z + 0.30*quality_z + 0.25*momentum_z + 0.15*low_vol_z`

Winsorize each raw factor at the 1st/99th percentile before z-scoring to
limit outlier influence.

### 2.3 Portfolio construction

- Rank the filtered universe by `composite_score`, descending.
- Select the top 30 names.
- Weight: equal-weight as the default (risk-parity is a documented
  future enhancement, not implemented yet — keep it simple until the
  simple version is validated).
- Position cap: no single name > 5% of portfolio NAV.
- Sector cap: no single Shenwan Level-1 sector > 25% of portfolio NAV.
  If a sector cap is breached, drop the lowest-ranked name(s) in that
  sector and backfill from the next-ranked eligible names.

### 2.4 Rebalance schedule

- Full rebalance: first trading day of each month.
- Between rebalances, only act on risk triggers (Section 3), never on
  new signal opportunities — this keeps turnover and costs predictable.

### 2.5 Turnover & cost control

- Skip a trade if the resulting position change is < 0.5% of NAV
  (avoids churn from noise-level rank changes).
- Estimate transaction cost at 15bps round-trip (commission + stamp
  duty + slippage) and net it against expected factor edge before
  trading — log the estimate, do not trade a name whose net expected
  edge is negative.

## 3. Risk Management

These rules run daily, independent of the rebalance schedule.

1. **Per-position stop loss:** exit a name if it closes down 15% from
   its cost basis.
2. **Portfolio drawdown circuit breaker:** if portfolio NAV drawdown
   from its high-water mark exceeds 12%, cut gross exposure by 50%
   (move the freed capital to cash/money-market) and require a manual
   review before re-risking.
3. **Concentration check:** if any position drifts above 8% of NAV
   due to price moves (not new buying), trim back to the 5% cap.
4. **Liquidity re-check:** if a held name's 60-day average turnover
   drops below the 10th percentile of the universe, exit within 3
   trading days regardless of factor score.
5. **Market-wide circuit breaker:** if CSI 300 drops >5% intraday,
   pause all new order generation for the agent that day; only
   stop-loss/risk exits remain active.

## 4. Daily Operating Procedure

Run in this order, every trading day:

1. **Data refresh** — pull prior day's OHLCV + fundamentals for the
   universe (`data.py`). Validate row counts and null rates; abort the
   run and alert if data completeness < 98%.
2. **Risk checks** — evaluate Section 3 rules against current holdings.
   Generate any forced exit/trim orders.
3. **Rebalance check** — if today is a scheduled rebalance day, run
   factor computation → ranking → target portfolio → diff against
   current holdings → generate orders (Section 2).
4. **Order review (paper mode)** — orders are written to the paper
   ledger (`state/orders.csv`) and simulated fills are recorded, not
   sent to any broker.
5. **Reporting** — write daily NAV, positions, and any triggered risk
   events to `state/daily_report_<date>.json` for review.
6. **Human review point** — a human should read the daily report before
   the next session, especially on any day a risk trigger fired.

## 5. Monthly Review

- Compare realized performance vs. CSI 300 benchmark.
- Review factor attribution (which factor bucket drove returns).
- Check realized turnover and cost vs. the Section 2.5 estimates.
- Re-validate universe filtering thresholds still make sense (e.g.
  liquidity percentile cutoffs) against current market conditions.

## 6. Backtesting Before Any Parameter Change

Any change to factor weights, caps, or thresholds must be backtested
over at least 2 full market cycles (bull + bear, e.g. 2015-2016 and
2021-2022 windows) using `backtest.py` before being applied to the
live paper portfolio. Record backtest results in `state/backtests/`.

## 7. Going Live (explicitly out of scope by default)

This agent is paper-trading only. To ever place real orders, a human
must, deliberately and outside of any automated/scheduled run:

1. Provision a licensed broker API (e.g. a CTP/QMT-compatible gateway)
   with its own credentials, kept out of source control.
2. Set `execution.mode: live` in `config/strategy.yaml` (defaults to
   `paper` and is never changed by the agent itself).
3. Start with a small capital allocation and run live-vs-paper
   reconciliation for at least one full month before scaling up.

No code in this repository sends orders to a real brokerage. `execution.py`
raises `NotImplementedError` for any live-mode call until that piece is
built and reviewed by a human as a separate, explicit task.
