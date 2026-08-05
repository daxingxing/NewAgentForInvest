# Investment Strategy — China A-Share Multi-Factor Rotation

> **Not financial advice.** This is a rule-based framework for the `NewAgentForInvest`
> agent to research and (eventually) paper-trade. Every rule below has a default
> value — tune it to your own capital, risk tolerance, and account type before
> using it with real money. Backtest and paper-trade before committing capital
> (see `docs/OPERATIONS.md`, step 0).

## 1. Objective

- **Goal:** Outperform the CSI 300 benchmark on a risk-adjusted basis (Sharpe),
  not just on raw return.
- **Horizon:** Medium-term swing/rotation, holding periods of weeks to months —
  not day trading, not buy-and-hold-forever.
- **Risk profile (default):** Moderate. Max drawdown target ≤ 20%. Adjust the
  parameters in section 4 if your risk tolerance differs.

## 2. Investment Universe

Start narrow, expand once the pipeline is proven:

- **Index base:** CSI 300 + CSI 500 constituents (large + mid cap, better
  liquidity and data quality than the full A-share universe).
- **Exclusions:**
  - ST / *ST (special treatment / delisting-risk) stocks
  - Stocks suspended in the last 20 trading days
  - IPOs younger than 60 trading days (post-listing volatility)
  - Average daily turnover < ¥50M over the last 20 days (liquidity floor so
    positions can be entered/exited without excessive slippage)
- **Optional later expansion:** ChiNext / STAR Market, once the agent has a
  track record on the core universe — these carry higher volatility and
  different risk limits.

## 3. Signal Framework (Multi-Factor)

Score every stock in the universe monthly on four factor groups, z-score each
within the universe, combine with the weights below (defaults — treat as a
starting point, not gospel):

| Factor group | Metric(s) | Weight | Rationale |
|---|---|---|---|
| Value | PE (TTM), PB, PS — lower is better | 25% | Avoid overpaying |
| Quality | ROE, ROIC, debt/equity — higher ROE/ROIC, lower leverage is better | 25% | Avoid value traps |
| Growth | YoY revenue growth, YoY net income growth | 20% | Avoid stagnant "cheap" names |
| Momentum | 3-month and 6-month price return, skip most recent 1 month (avoid short-term reversal) | 30% | Trend confirmation |

Composite score = weighted sum of factor z-scores. Rank the universe; the top
decile (or top N, whichever is smaller) becomes the **candidate list**.

## 4. Portfolio Construction & Risk Management

- **Position count:** Hold 15–25 names. Fewer than 15 concentrates
  single-stock risk; more than 25 dilutes returns and adds tracking overhead
  for a solo/small-capital operator.
- **Weighting:** Equal-weight by default (simplest, avoids concentration in
  whatever the model likes most). Score-tilted weighting is a later
  enhancement, not a v1 requirement.
- **Position size cap:** No single position > 8% of portfolio at entry.
- **Sector cap:** No single GICS/CSRC sector > 30% of portfolio.
- **Cash buffer:** Keep 5–10% in cash/money-market at all times for
  rebalancing flexibility and to avoid forced selling in a downturn.
- **Stop-loss:** Exit a position if it falls 15% below its entry price
  (hard stop, not discretionary).
- **Portfolio circuit breaker:** If total portfolio drawdown from its most
  recent high exceeds 20%, cut equity exposure by half and pause new entries
  until the monthly review confirms conditions have stabilized.
- **Correlation check:** At rebalance, flag pairs of holdings with >0.8
  trailing 60-day return correlation — avoid adding a new name that's highly
  correlated with an existing large position.

## 5. Rebalance Cadence

- **Monthly full rebalance:** Recompute factor scores, rebuild the candidate
  list, exit names that fall out of the top tier, enter new qualifiers
  (subject to position/sector caps).
- **Weekly risk check (no trading):** Re-run the stop-loss and drawdown
  circuit-breaker checks between full rebalances. Act only on breaches, not on
  daily noise.
- **Ad hoc trigger:** Immediate review (not necessarily a trade) if a holding
  is suspended, hits ST status, or has a material adverse disclosure.

## 6. Benchmark & Success Metrics

- **Benchmark:** CSI 300 total return index.
- **Track monthly:** portfolio return, benchmark return, tracking difference,
  realized volatility, max drawdown, turnover, win rate of closed positions.
- **Review cadence:** Full strategy review (are the factor weights still
  working?) every quarter, using at least 12 months of paper-trading or
  backtest history before the first live-capital review.

## 7. What This Strategy Deliberately Does Not Do (v1)

- No leverage / margin.
- No derivatives (options, futures) in v1.
- No intraday trading or high-frequency signals.
- No discretionary overrides without logging the reason (every manual
  deviation from the rules should be written down in the trade log, see
  `docs/OPERATIONS.md`).

These can be revisited once the base strategy has a real track record.
