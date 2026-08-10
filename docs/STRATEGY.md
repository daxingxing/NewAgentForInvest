# Investment Strategy: Multi-Factor Quantitative Strategy for China A-Shares

## 1. Objective

Build a systematic, rules-based strategy that selects a diversified basket of
China A-share stocks (Shanghai/Shenzhen exchanges), rebalances on a fixed
schedule, and manages risk mechanically — removing emotion and discretionary
guesswork from stock picking.

Target profile: medium-turnover, long-only, benchmark-relative strategy
suitable for a single retail-sized account. Not designed for intraday trading,
leverage, or derivatives.

## 2. Universe Selection

- **Base universe**: constituents of CSI 300 (large/mid-cap) or CSI 500
  (mid/small-cap), chosen based on desired risk profile. Start with CSI 300
  for lower volatility.
- **Exclusions**:
  - ST / *ST / delisting-risk stocks
  - Stocks suspended from trading in the last 20 trading days
  - Stocks with < 60 trading days of history (recent IPOs)
  - Stocks with average daily turnover below a liquidity floor (e.g. bottom
    20% of universe by 20-day average traded value), to keep positions
    exitable within 1-2 trading days
- **Refresh cadence**: universe is recomputed at each rebalance date.

## 3. Factors

Combine four factor families into a single composite score. Each factor is
cross-sectionally winsorized (clip at 1st/99th percentile) and z-scored
within the universe before combining.

| Factor family | Signal(s) | Rationale | Weight |
|---|---|---|---|
| Value | Inverse P/E (TTM), Inverse P/B | Cheap relative to fundamentals | 25% |
| Quality | ROE (TTM), Debt/Equity (inverse) | Durable, well-run businesses | 25% |
| Momentum | 6-month return excluding most recent month | Persistence of price trend | 25% |
| Growth | YoY revenue growth, YoY net profit growth | Improving fundamentals | 25% |

Composite score = weighted sum of z-scores. Weights are configurable
(`config/strategy.yaml`) and should be periodically reviewed, not
data-mined/overfit to backtest history.

## 4. Portfolio Construction

- **Selection**: rank universe by composite score, select top N (default
  N=30).
- **Weighting**: score-tilted weighting within band limits — higher score
  gets a higher weight, but every position is capped:
  - Max single-stock weight: 8%
  - Max single-sector (SW Level 1 industry) weight: 25%
  - Min single-stock weight: 1% (else drop from portfolio — avoids
    over-diversifying into noise positions)
- **Cash buffer**: keep 3-5% in cash to absorb rebalance friction and avoid
  forced selling into illiquid conditions.

## 5. Risk Management

- **Position-level stop-loss**: exit a holding if it draws down 20% from its
  entry price, independent of the rebalance schedule (checked daily).
- **Portfolio-level circuit breaker**: if total portfolio drawdown from its
  most recent high exceeds 15%, cut gross exposure by 50% (move to cash)
  until the next scheduled rebalance re-evaluates conviction.
- **Sector concentration cap**: enforced at construction time (see above).
- **Volatility sizing**: within the score-tilt weighting, scale down
  positions whose 60-day realized volatility is in the top decile of the
  universe.
- **China-market-specific constraints**:
  - Respect the ±10% (±5% for ST stocks, ±20% for STAR/ChiNext board) daily
    price-limit rules — orders that would need to trade through a limit are
    deferred to the next session, not chased.
  - T+1 settlement: shares bought today cannot be sold until the next
    trading day; sequence sells before buys on rebalance day to free up
    capital only where settlement already allows it.

## 6. Rebalancing

- **Cadence**: monthly, on the first trading day of each month.
- **Trigger exceptions**: an immediate off-cycle rebalance is allowed only
  for (a) a position hitting its stop-loss, or (b) the portfolio circuit
  breaker firing. Both are risk-reduction-only actions — no off-cycle
  buying.
- **Turnover control**: a stock already held is only sold at rebalance if it
  drops out of the top `N * 1.5` by score (a buffer/"hysteresis" band) —
  this reduces unnecessary round-trip trading and transaction costs.

## 7. Backtesting & Validation

- Backtest on at least 5-8 years of history, including at least one broad
  drawdown period (e.g. 2015, 2018, 2022), to sanity-check the circuit
  breaker and stop-loss logic under stress.
- Report: annualized return, annualized volatility, Sharpe, max drawdown,
  turnover, and factor attribution (return contribution per factor family).
- Compare against CSI 300 total-return benchmark, not price index (dividends
  matter for medium-term holding).
- Out-of-sample check: hold out the most recent 12 months from factor-weight
  tuning; only use it to validate, never to fit.

## 8. Known Limitations

- This is a long-only, single-account strategy — no shorting, no leverage,
  no options overlay.
- Factor weights are a reasonable starting point, not the output of a
  formal optimization; treat `config/strategy.yaml` as the place to
  iterate, and re-validate via backtest before changing live behavior.
- Fundamental data (earnings, ROE, growth) lags real time by up to one
  reporting quarter; the strategy is not designed to react to
  same-day/same-week news.
