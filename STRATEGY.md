# Investment Strategy — China A-Share Multi-Factor Rotation

This document defines the initial trading strategy for this agent and the
step-by-step operating procedure for running it. It is the baseline design;
tune parameters in `config/strategy.yaml` as you gather live results.

> **Disclaimer:** This is a systematic research framework, not financial
> advice. Backtest thoroughly and paper-trade before committing real
> capital. China A-shares carry T+1 settlement, no retail short-selling,
> and daily price limits (±10% main board, ±20% ChiNext/STAR) — all of
> which shape the rules below.

## 1. Objective & Risk Profile

- **Goal:** Outperform the CSI 300 on a risk-adjusted basis (higher
  Sharpe, shallower drawdowns) over a 3–5 year horizon.
- **Style:** Medium-frequency, rules-based, long-only equity rotation.
  No leverage, no derivatives, no shorting.
- **Target exposure:** 60–100% invested in equities; the remainder in
  cash/money-market during risk-off regimes (see §4).

## 2. Investable Universe

Start from **CSI 300 + CSI 500** constituents, then exclude:

- ST / *ST / delisting-risk stocks
- Stocks listed < 1 year (no post-IPO track record)
- Stocks suspended, or halted with abnormal price limits, in the last 20
  trading days
- Stocks with average daily turnover < ¥50M over the last 60 days
  (liquidity floor so a reasonable position can be entered/exited in a
  few days without excessive market impact)

## 3. Factor Model

Score every eligible stock 0–1 (percentile rank within the universe) on
four factors, then combine into a composite:

| Factor | Signal | Weight |
|---|---|---|
| Value | Inverse PE (TTM) and PB, industry-neutralized | 25% |
| Quality | ROE (TTM), debt/equity (lower is better) | 25% |
| Momentum | 6-month return, skipping the most recent month (avoid short-term reversal) | 30% |
| Low volatility | Inverse of 60-day realized volatility | 20% |

`composite_score = 0.25*value + 0.25*quality + 0.30*momentum + 0.20*low_vol`

These weights are a reasonable starting point, not sacred — see §9 for
recalibration cadence.

## 4. Market Regime Filter

Because retail accounts can't short, the strategy must de-risk itself in
downtrends rather than hedge:

- Compute CSI 300's 20-day and 120-day moving averages daily.
- **Risk-on:** price > both MAs → target equity exposure 100%.
- **Caution:** price between the two MAs → target equity exposure 70%.
- **Risk-off:** price < both MAs → target equity exposure 40% (raise
  cash pro-rata across positions, largest/weakest scores trimmed first).

This check runs daily; it can force a de-risking trade outside the
normal monthly rebalance, but never a full liquidation in one day (see
§7 execution rules).

## 5. Portfolio Construction

- Rank the universe by composite score; select the **top 25–30 stocks**.
- Weight positions by score (score-tilted), subject to caps:
  - Single position cap: **8%** of equity sleeve
  - Single sector (SW Level 1) cap: **25%** of equity sleeve
- Scale the whole equity sleeve by the regime exposure target from §4;
  the remainder sits in cash.

## 6. Risk Management

- **Per-position stop loss:** exit if a holding closes ‑15% below its
  entry price, or below 2×ATR(14) trailing stop, whichever is tighter.
- **Portfolio drawdown circuit breaker:** if portfolio drawdown from
  peak exceeds 15%, cut equity exposure by half regardless of regime
  signal, and only re-risk once regime turns back to risk-on.
- **Turnover control:** rebalance monthly, not on every score change, to
  keep transaction costs (commission + 0.05% stamp duty on sells) from
  eating the edge.

## 7. Execution Rules (T+1 aware)

- Rebalance decisions are made using the prior day's close (data as of
  15:30 CST) and executed the **next trading day**.
- Buys: limit orders near the open, capped at ±2% of the prior close to
  avoid chasing limit-up moves.
- Sells: because of T+1, a share bought today cannot be sold today —
  sequence sell orders for aged lots first when trimming.
- Do not place orders in a name currently at its daily limit-up/limit-down
  band; defer to the next session.

## 8. Detailed Operational Runbook

**Daily (after 15:30 CST close):**
1. Pull EOD prices, fundamentals, and index levels (data source: Tushare
   Pro / AkShare / other licensed provider).
2. Refresh the eligible universe (apply exclusion filters, §2).
3. Recompute the CSI 300 regime signal (§4). If regime flips (risk-on ↔
   caution ↔ risk-off), flag a de-risk/re-risk order for next session.
4. Check open positions against stop-loss and portfolio drawdown
   triggers (§6). Flag any breaches for next-session exit.
5. Log data pull, regime state, and any triggered flags.

**Monthly (first trading day of month):**
1. Recompute factor scores and composite ranking for the full universe.
2. Generate the target portfolio (top 25–30 names, weighted per §5,
   scaled by current regime exposure).
3. Diff target vs. current holdings → produce buy/sell order list.
4. Route orders per §7 execution rules over the next 1–2 sessions
   (avoid dumping the whole rebalance in a single print for large
   positions).
5. Reconcile fills against intended orders; log slippage.

**Weekly:**
1. Review P&L, exposure, and factor attribution (which factor drove
   returns/losses).
2. Check for any universe-eligibility changes (new ST flags, suspensions).

**Quarterly:**
1. Full strategy review: factor IC (information coefficient) decay,
   realized vs. expected turnover and costs, drawdown behavior vs. plan.
2. Recalibrate factor weights or regime thresholds only with
   out-of-sample evidence — avoid overfitting to the last quarter.

## 9. Tooling & Data

- **Data:** Tushare Pro or AkShare for EOD prices/fundamentals/index
  data (both have free tiers sufficient for daily-frequency research).
- **Backtesting:** vectorized pandas backtest before any live signal is
  trusted; target ≥5 years of history including at least one full bear
  cycle (e.g., 2018 or 2022) to validate the regime filter.
- **Paper trading:** run the full daily/monthly runbook against a
  simulated ledger for at least 2–3 months before committing real
  capital.

## 10. Getting Started Checklist

- [ ] Obtain a data API key (Tushare Pro token or AkShare, no key
      needed) and verify daily pulls of price/fundamental data.
- [ ] Build the backtest and validate the factor model + regime filter
      over ≥5 years of history.
- [ ] Paper-trade the daily/monthly runbook end-to-end.
- [ ] Open/confirm a brokerage account with API or manual order
      support; confirm T+1 and price-limit handling matches §7.
- [ ] Start with a small live allocation, monitor against the weekly/
      quarterly review cadence in §8, and scale up only after the
      process proves itself out-of-sample.
