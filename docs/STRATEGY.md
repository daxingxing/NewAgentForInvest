# Strategy: CSI 300 Momentum + Low-Volatility Rotation

## Objective

A rules-based, long-only equity rotation strategy trading constituents of
the CSI 300 index (large/mid-cap China A-shares), designed to be simple
enough to fully understand and audit, monitored monthly, with explicit risk
controls rather than relying on discretionary judgment.

## Why this design

- **Large/mid-cap universe (CSI 300)**: better liquidity, lower bid-ask
  costs, less exposure to delisting/fraud risk than small caps, and index
  constituents are rebalanced by the exchange so the universe self-cleans.
- **Momentum factor (12-month return, skipping the most recent month)**:
  one of the most robust, well-documented equity factors globally and in
  China A-shares. Skipping the most recent month avoids the short-term
  reversal effect that partially offsets raw 12-month momentum.
- **Low-volatility factor**: China A-shares have historically shown a
  "low-volatility anomaly" (low-vol stocks have delivered better
  risk-adjusted returns than high-vol stocks, partly due to retail-driven
  speculation in high-vol names). Combining it with momentum also
  diversifies the return driver so the strategy isn't purely a momentum bet.
- **Monthly rebalance**: momentum and volatility factors decay slowly
  enough that monthly (not daily/weekly) rebalancing captures most of the
  factor premium while keeping turnover, transaction costs, and stamp duty
  low.
- **Equal weight / inverse-volatility weight over top-30**: a concentrated
  but diversified basket. Inverse-volatility weighting (the default)
  slightly overweights the calmer names in the selected set, improving
  risk-adjusted returns versus naive equal weight.

## Explicit exclusions

- ST / *ST (special treatment) and suspended stocks are excluded --
  these carry idiosyncratic delisting/fraud/liquidity risk unrelated to the
  factors being traded.
- Names with insufficient price history (< ~12 months) are excluded so the
  momentum factor is well-defined.

## Risk controls (see `src/risk/risk_manager.py`)

1. **Position cap**: no single name > 5% of the portfolio.
2. **Sector cap**: no single industry > 30% of the portfolio (prevents the
   factor screen from concentrating the whole book in one hot sector).
3. **Volatility targeting**: gross exposure is scaled so trailing realized
   portfolio volatility tracks a 15% annualized target -- exposure is cut
   automatically in turbulent regimes and increased modestly in calm ones
   (bounded to [0.25x, 1.5x] to avoid extreme swings from a noisy estimate).
4. **Drawdown circuit breaker**: exposure is linearly reduced once
   drawdown from the equity peak exceeds 15%, going fully to cash at a 25%
   drawdown. This is a mechanical stop against a strategy regime break, not
   a way to "catch the bottom."
5. **Per-position stop-loss**: any single position down 20% from its entry
   price is exited immediately, independent of the monthly rebalance
   schedule.

## What this strategy is NOT

- Not a high-frequency or intraday strategy -- the backtester and
  orchestrator are built around a monthly cadence.
- Not tax or regulatory advice. China A-share stamp duty (0.05% on sells)
  and commission assumptions are configurable in `config/strategy.yaml`
  under `costs`, but you must confirm current rates with your broker.
  Foreign investors' access to A-shares (QFII/Stock Connect) has its own
  eligibility and reporting rules -- confirm you are legally able to trade
  the intended instruments before going live.
- Not investment advice. This is a documented, backtestable framework you
  configure and are responsible for -- validate it against your own risk
  tolerance and capital before committing real money.

## Known limitations

- The value factor (e.g. earnings yield) is not yet implemented; the
  composite score is momentum + low-volatility only. Config already has a
  `factors` section shaped to add a `value` factor later.
- The backtester assumes fills at the rebalance-day close with a flat
  slippage assumption (`costs.slippage_bps`) -- real fills, especially for
  less liquid names or large size, will differ.
- Sector classification for the live pipeline depends on whatever industry
  taxonomy the data source provides; verify it matches your intended
  exposure limits before relying on the sector cap.
