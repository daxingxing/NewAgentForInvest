# Investment Strategy

> **Disclaimer**: This document describes a rules-based, systematic strategy design for
> educational/software-engineering purposes. It is not financial advice. Paper-trade any
> strategy for a meaningful period before committing real capital, and consult a licensed
> advisor before making investment decisions.

## 1. Objective

Build a systematic, rules-based agent that selects and rebalances a basket of China A-share
equities, aiming to outperform a broad benchmark (CSI 300) on a risk-adjusted basis while
keeping turnover, drawdown, and concentration bounded and auditable.

## 2. Investable Universe

- Base universe: constituents of **CSI 300** (large/mid-cap) with an optional extension to
  **CSI 500** (mid/small-cap) once the core strategy is validated.
- Exclusions:
  - `ST` / `*ST` (special treatment / delisting-risk flagged) stocks
  - Stocks listed for fewer than 180 trading days (avoid new-listing volatility)
  - Stocks suspended from trading, or with < 90% of days tradable in the last 3 months
  - Stocks with average daily turnover below a liquidity floor (see `config/strategy_config.yaml`)

## 3. Factor Model

Composite score = weighted rank-average of the following factors (all cross-sectional
percentile ranks within the universe, recomputed at each rebalance):

| Factor    | Signal                                  | Weight |
|-----------|------------------------------------------|--------|
| Value     | Inverse P/E, Inverse P/B (avg rank)      | 30%    |
| Quality   | ROE, Debt/Equity (low leverage favored)  | 30%    |
| Momentum  | 6-month price return, ex last month      | 25%    |
| Low-Vol   | Inverse 90-day realized volatility       | 15%    |

Stocks are ranked by composite score; the **top N** (default N=30, configurable) form the
target basket.

## 4. Position Sizing & Risk Controls

- **Weighting**: score-weighted within band, capped per position at **5%** of portfolio NAV.
- **Sector cap**: no single GICS/CSRC sector may exceed **30%** of NAV.
- **Cash buffer**: minimum **10%** cash/money-market held at all times.
- **Stop loss**: per-position trailing stop at **-15%** from entry high-water mark.
- **Portfolio circuit breaker**: if portfolio drawdown from peak exceeds **-20%**, halt new
  buys and hold/reduce until drawdown recovers to -10% or better.
- **Turnover control**: a stock already held is only sold if it drops out of the top
  `1.5 × N` band (buffer zone) — reduces churn from rank noise near the cutoff.

## 5. Entry / Exit Rules

- **Buy**: stock enters the top-N basket at a scheduled rebalance and is not already held.
- **Sell (rules-based)**:
  - Drops below the `1.5 × N` buffer rank, **or**
  - Trailing stop-loss triggered, **or**
  - Hard fundamental trigger: `ST`/`*ST` flag added, trading suspension, or earnings
    restatement/warning.
- No discretionary overrides in the base version — all entries/exits are rule-driven and
  logged for auditability.

## 6. Rebalance Cadence

- **Monthly**, on the first trading day of each month.
- Recompute factor scores using the most recent complete data as of the prior close.
- Execute the resulting order list over **1-2 trading sessions** to reduce market impact
  (see `OPERATIONS.md` for execution mechanics).

## 7. Benchmark & Performance Review

- Primary benchmark: **CSI 300 Total Return**.
- Track: cumulative return, annualized alpha/beta, max drawdown, Sharpe/Sortino, turnover,
  and factor attribution — reviewed weekly, summarized monthly.

## 8. Capital Rollout Plan

1. **Backtest** the rules above over ≥5 years of history, out-of-sample validated.
2. **Paper trade** for a minimum of **3 months** against live data with no real capital.
3. **Staged live capital**: 10% → 50% → 100% of intended allocation, advancing a stage only
   if live tracking error vs. backtest/paper stays within tolerance.
