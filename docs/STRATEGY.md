# Investment Strategy: A-Share Quality–Value–Momentum (QVM)

## 1. Objective

A rules-based, monthly-rebalanced long-only equity strategy for the
mainland China A-share market. Goal: outperform the CSI 300 benchmark
over a 3+ year horizon with lower drawdown, using transparent factor
scoring rather than discretionary stock-picking.

## 2. Investment Universe

- Base universe: CSI 300 constituents (large/mid-cap, liquid).
  A secondary/optional universe of CSI 500 can be enabled once the
  strategy is validated, for broader mid-cap exposure.
- Exclusions applied before scoring:
  - ST / *ST / delisting-risk stocks
  - Stocks suspended from trading in the last 20 trading days
  - Stocks with < 60 trading days of price history
  - Stocks currently at the daily limit-up/limit-down band (cannot
    reliably fill an order)
  - Average daily turnover (20d) below a liquidity floor (default:
    RMB 30M/day), sized so a target position can be entered/exited in
    ≤ 3 trading days without moving the price materially

## 3. Factors

Each stock in the eligible universe gets a composite score from three
factor families, each cross-sectionally z-scored within the universe
on rebalance day (winsorized at ±3 std dev before scoring):

| Family    | Signal                          | Direction |
|-----------|----------------------------------|-----------|
| Value     | Trailing P/E (inverse)           | lower better |
| Value     | P/B (inverse)                    | lower better |
| Quality   | ROE (TTM)                        | higher better |
| Quality   | Debt/Equity                      | lower better |
| Momentum  | 6-month price return, skip most recent 1 month | higher better |
| Momentum  | 3-month price return             | higher better |

Composite score = 0.35 × Value_z + 0.35 × Quality_z + 0.30 × Momentum_z
(z-scores averaged within each family before family weighting).

Weights are a starting configuration, not fixed — see
`config/strategy.yaml`. Re-tune only after a full backtest, never live.

## 4. Portfolio Construction

- Rank all eligible stocks by composite score, descending.
- Select top **N = 25** stocks.
- Position sizing: score-weighted within a band, capped so:
  - No single position > 8% of portfolio NAV at rebalance
  - No single sector (SW Level 1) > 30% of portfolio NAV
- Remaining weight after caps is redistributed pro-rata to the next
  highest-scoring eligible names.
- Cash buffer: minimum 3% held in cash/money-market at all times for
  settlement and slippage buffer.

## 5. Rebalance Cadence

- Full rebalance: **monthly**, first trading day of the month.
- Interim check: **weekly**, risk-rule check only (see §6) — no factor
  re-scoring, only forced exits.
- A stock already held that falls out of the top 40 (not just top 25)
  is not sold on marginal ranking drift alone — only when it drops out
  of top 60 or triggers a risk rule. This hysteresis band reduces
  unnecessary turnover/costs.

## 6. Risk Controls

- **Per-position stop-loss:** exit if a position is down 15% from its
  entry price, checked daily, independent of rebalance schedule.
- **Portfolio circuit breaker:** if total portfolio drawdown from its
  most recent high exceeds 20%, reduce equity exposure to 50% and halt
  new buys until drawdown recovers to within 10% of the high.
- **Sector cap:** enforced at construction (§4) and re-checked weekly;
  trim the largest offending position if a cap is breached by market
  moves alone.
- **Liquidity re-check:** any held stock that drops below the
  liquidity floor for 5 consecutive trading days is scheduled for exit
  over the next 3 trading days (staged, not a single-day dump).
- **No leverage.** No margin, no derivatives in v1.

## 7. Costs & Taxes Assumed in Backtests

- Commission: 0.03% per side (broker-dependent, adjust in config)
- Stamp duty: 0.05% on sells only (mainland A-share rule)
- Slippage: 0.10% assumed per trade in backtest
- These must be validated against your actual broker's schedule before
  going live — see `config/strategy.yaml`.

## 8. What This Strategy Is Not

- Not a day-trading or high-frequency system — turnover target is
  roughly 100–150%/year.
- Not tax or legal advice. This is a research/execution framework; the
  operator is responsible for compliance with local brokerage,
  reporting, and tax obligations.
- Backtested performance is not a guarantee of future results.
