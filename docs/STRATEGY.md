# Investment Strategy — China A-Share Market

> This document defines the investment philosophy, universe, selection
> criteria, position sizing, and risk controls for this agent. It is a
> **research and decision-support framework**, not financial advice, and
> it does not place trades on its own. Every recommendation it produces
> must be reviewed by a human before any capital moves.

## 1. Objective

- Preserve capital first, grow it second.
- Target absolute return, benchmarked against the CSI 300 (沪深300) over
  a rolling 3-year horizon.
- Prioritize repeatability over prediction: the process should be
  mechanical and auditable, not driven by ad-hoc discretion.

## 2. Universe

- China A-shares listed on the Shanghai (SSE) and Shenzhen (SZSE)
  exchanges, excluding:
  - ST / *ST (special treatment / delisting-risk) stocks
  - Stocks listed for less than 1 year (avoid IPO volatility)
  - Stocks with average daily turnover below RMB 50M over the last
    60 trading days (liquidity floor)
- Optional satellite universe: broad-market ETFs (e.g. 510300, 510500)
  for periods when no individual stock clears the screen.

## 3. Style: Quantitative Value + Quality, Momentum-Confirmed

Combine three factor families instead of relying on any single signal:

### 3.1 Value
- P/E (TTM) below industry median
- P/B below industry median
- EV/EBITDA in the cheapest tercile of the universe

### 3.2 Quality
- ROE (TTM) ≥ 12%
- Debt-to-Asset ratio ≤ 60%
- Positive operating cash flow in each of the last 3 fiscal years
- Revenue growth (YoY) ≥ 0% (no structurally shrinking businesses)

### 3.3 Momentum confirmation (timing filter, not primary driver)
- Price above its 200-day moving average, OR
- 60-day relative strength vs. CSI 300 is positive

A candidate must pass **all** of Value + Quality, and **at least one**
Momentum condition, to enter the buy list.

## 4. Portfolio Construction

- Maximum 15–20 positions at any time (diversification vs. dilution
  trade-off).
- Single-position cap: 8% of portfolio value at cost.
- Single-industry (SW Level-1) cap: 30% of portfolio value.
- Minimum cash buffer: 10%, raised to 20%+ when fewer than 10 names
  pass the screen (signals an expensive/unfavorable market).

## 5. Entry Rules

1. Stock must appear on the screened buy list for **two consecutive**
   screening runs (avoids one-off data noise).
2. Initial position sized at 50% of the target weight; scale to full
   target weight only after a 5%+ pullback from entry or 4 weeks of
   holding, whichever comes first (avoids chasing).
3. No new entries within 5 trading days of a major macro data release
   (PBOC rate decision, PMI) unless the position already cleared rule 1.

## 6. Exit Rules

- **Stop loss:** exit if the position is down 15% from average cost.
- **Fundamental break:** exit if ROE drops below 8% or debt/asset rises
  above 70% at the next quarterly report.
- **Valuation exit:** trim/exit if P/E exceeds 1.5x the industry median.
- **Rebalance exit:** exit if the stock has failed the Value+Quality
  screen for 2 consecutive quarterly rebalances.

## 7. Risk Management

- Portfolio-level stop: if total drawdown from peak exceeds 20%, cut
  gross exposure by half and pause new entries until drawdown recovers
  to within 10% of peak.
- No leverage (no margin financing, no derivatives) in the initial
  version of this strategy.
- Stress-check the portfolio quarterly against a −30% broad market
  scenario; concentration or correlation issues found there feed back
  into section 4's caps.

## 8. Review Cadence

| Cadence   | Action |
|-----------|--------|
| Daily     | Price/liquidity monitoring, stop-loss checks only |
| Weekly    | Re-run momentum filter on current holdings + watchlist |
| Monthly   | Full factor screen re-run, update buy/watch list |
| Quarterly | Fundamental re-check on all holdings against new filings |
| Annually  | Full strategy review: are the rules still working? |

## 9. Non-Goals / Explicit Exclusions

- No day-trading or intraday strategies.
- No IPO/新股 subscription strategy (separate process if added later).
- No short selling in v1.
- No automated order placement — see `docs/OPERATIONS.md` for the
  human-in-the-loop process this agent supports.
