# Investment Strategy — China A-Share Multi-Factor Portfolio

> **Disclaimer:** This document describes a systematic, rules-based framework for
> personal research and educational purposes. It is not financial advice. Past
> performance (backtested or live) does not guarantee future results. Verify all
> data, test thoroughly in simulation, and consult a licensed advisor before
> committing meaningful capital. You are responsible for your own trading
> decisions and compliance with applicable regulations.

## 1. Objective

Build a rules-based, repeatable strategy for investing in China A-shares that:
- Removes emotion/discretion from stock selection.
- Is liquid enough to execute without heavy market impact.
- Has explicit, auditable risk controls.
- Can be run by a semi-automated "agent" (data → signal → order list → human/API execution).

Target: steady risk-adjusted outperformance vs. the CSI 300 benchmark, with
lower drawdown than the broad market, not maximum absolute return.

## 2. Investment Universe

- **Base universe:** constituents of CSI 300 (large-cap) and CSI 500 (mid-cap).
  Avoids micro-cap/shell-company manipulation risk common outside these indices.
- **Exclusions:**
  - ST / *ST / delisting-risk stocks.
  - Stocks suspended from trading in the last 20 trading days.
  - IPOs listed less than 120 trading days (post-listing volatility).
  - Stocks at the daily price limit (±10%, or ±20% for STAR Market/ChiNext) at
    the time of signal generation — cannot reliably fill.
  - Stocks with negative or non-meaningful earnings when using P/E-based factors
    (use P/B or EV/EBITDA fallback instead).

## 3. Factor Model

Composite score = weighted z-score across four factor families, computed
monthly on the eligible universe:

| Factor family | Signal(s) | Weight | Rationale |
|---|---|---|---|
| Value | Earnings yield (E/P), Book-to-market (B/P) | 30% | Cheap relative to fundamentals |
| Quality | ROE (ttm), Debt/Equity (inverse), Gross margin stability | 30% | Durable, non-distressed businesses |
| Momentum | 12-month return excluding most recent month (12-1 momentum) | 25% | Persistent price trends, avoids short-term reversal |
| Low volatility | Inverse of 60-day realized volatility | 15% | Smoother ride, reduces drawdown |

Each raw signal is winsorized at the 1st/99th percentile, then z-scored
cross-sectionally within the eligible universe before weighting.

## 4. Portfolio Construction

- **Selection:** rank all eligible names by composite score; select top ~40–60
  stocks (roughly top decile of a ~500-name universe).
- **Weighting:** inverse-volatility weighting within the selected basket,
  capped so no single name exceeds 5% and no single sector (CITIC Level-1)
  exceeds 20% of portfolio NAV. Excess weight is redistributed pro-rata to
  the remaining names.
- **Cash buffer:** hold 5–10% cash/money-market at all times for redemptions,
  slippage, and to fund incoming rebalances without forced selling.

## 5. Rebalancing

- **Cadence:** monthly signal recompute; full rebalance quarterly (reduces
  turnover/costs — A-share round-trip costs incl. stamp duty are non-trivial).
- **Between quarterly rebalances:** monthly "hygiene" pass only — force-exit
  any position that has hit a stop-loss/risk trigger (Section 6); no new buys
  outside the quarterly cycle unless a hygiene sale frees cash that must be
  redeployed into the next-best-ranked eligible name.
- **Turnover control:** a held name only exits at rebalance if it falls out of
  the top ~90 rank (not top ~50), to avoid needless whipsaw churn.

## 6. Risk Management

- **Per-position stop-loss:** exit if a position drawdown from its cost basis
  exceeds -15%, checked daily, executed next session (T+1 settlement applies
  to A-shares — a sale today frees cash, not necessarily same-day buying
  power for unrelated proceeds).
- **Portfolio circuit breaker:** if total portfolio drawdown from its most
  recent high-water mark exceeds -20%, freeze all new buys until drawdown
  recovers to -10% or better; continue honoring stop-losses.
- **Concentration limits:** max 5% NAV per name, max 20% NAV per sector, max
  30% NAV in any single style factor tilt beyond the model's natural output.
- **Liquidity filter:** exclude names whose planned order size would exceed
  10% of the stock's 20-day average daily traded value.

## 7. Benchmark & Review

- **Benchmark:** CSI 300 total return index.
- **Review cadence:** quarterly performance attribution (factor contribution,
  sector contribution, stock selection vs. allocation effects) logged in
  `docs/reviews/`. Annual strategy health check: are factor premia still
  present, has capacity/crowding degraded returns, does the risk model still
  hold.

## 8. Known China-Market-Specific Constraints

- **T+1 settlement:** cannot sell shares bought the same day; plan cash flow
  accordingly.
- **Price limits:** ±10% daily move cap for main board, ±20% for
  STAR Market (688xxx) and ChiNext (300xxx); limit-up names may be
  unfillable on buy, limit-down unfillable on sell.
- **No retail short-selling** in this strategy's scope — long-only.
- **Capital controls / foreign access:** if trading via Stock Connect (as a
  non-mainland investor), confirm the name is Connect-eligible before adding
  it to the universe.
- **Disclosure blackouts:** exclude names in the 2 trading days around a
  scheduled earnings release from *new* entries (existing holdings are
  unaffected unless a stop triggers).
