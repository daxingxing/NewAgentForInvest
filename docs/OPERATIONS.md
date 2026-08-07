# Operational Playbook

Step-by-step procedure for running the strategy in `STRATEGY.md`. Written so
it can be followed manually today and automated incrementally later (each
step below is a candidate for its own script/module under `src/`).

## Monthly Cycle (signal recompute)

1. **Pull data** (as of prior trading day's close):
   - Index constituents: CSI 300 + CSI 500 lists.
   - Price/volume history (min. 260 trading days) for all constituents.
   - Fundamentals: latest reported EPS, book value, ROE, debt/equity, gross
     margin (trailing 4 quarters).
   - Corporate actions/status flags: ST/*ST flag, suspension flag, listing
     date, upcoming earnings date.
   - Suggested sources: Tushare Pro, AkShare, or a licensed data vendor if
     running with real capital. Cross-check any vendor-derived flag (ST,
     suspension) against the exchange's own disclosure before trusting it.

2. **Apply universe filters** (Section 2 of STRATEGY.md) to produce the
   eligible list for this cycle. Log exclusions and the reason for each
   (auditability — you want to know *why* a stock was dropped).

3. **Compute factor scores** (Section 3): raw signals → winsorize → z-score →
   weighted composite. Save the full scored table (not just the top picks) —
   needed for later attribution.

4. **Rank and shortlist**: top ~40–60 names by composite score become the
   *target* portfolio for this cycle's rebalance.

## Quarterly Cycle (rebalance)

5. **Compare target vs. current holdings.**
   - Names in target but not held → candidate buys.
   - Held names that fell below the ~top-90 rank threshold → candidate sells.
   - Held names still within the top-90 band → hold, no action.

6. **Compute weights** per Section 4 (inverse-vol weighting, position/sector
   caps applied, cash buffer reserved).

7. **Liquidity check**: for each candidate order, confirm size ≤ 10% of the
   name's 20-day average daily traded value. If it fails, split the order
   across multiple sessions or scale down the target weight.

8. **Generate the order list**: symbol, side (buy/sell), target shares,
   limit price band (do not market-order into a thin book), and a note on
   any liquidity-driven multi-day split.

9. **Execute**:
   - Manual: place limit orders through your broker within the computed
     price band; confirm fills before end of day.
   - Semi-automated: broker API submits orders generated in step 8; a human
     approves the batch before submission (no unattended live trading until
     the strategy has a live track record and the approval step is
     explicitly removed by deliberate decision, not by default).
   - Record every fill (symbol, price, quantity, timestamp, fees, stamp
     duty) in the trade log.

10. **Update the portfolio state file** (holdings, cost basis, cash) used as
    the input to the next cycle.

## Daily Checks (risk monitoring — every trading day, independent of the
monthly/quarterly cycle)

11. Pull current prices for all held positions.
12. Compute per-position return from cost basis → flag any breach of the
    -15% stop-loss (Section 6).
13. Compute portfolio drawdown from high-water mark → flag if the -20%
    circuit breaker triggers.
14. For any flagged stop-loss: queue a sell order for the next session
    (cannot same-day due to T+1) and execute per the process in step 9.
15. If the circuit breaker triggers: halt all new-buy processing until the
    recovery condition (drawdown ≥ -10%) is met again; log the freeze/unfreeze
    events.

## Quarterly Review

16. Compute realized return vs. CSI 300 benchmark for the period.
17. Attribution: split return into factor contribution (value/quality/
    momentum/low-vol), sector allocation effect, and stock-selection effect.
18. Log findings in `docs/reviews/YYYY-QN.md`: what worked, what didn't, any
    proposed parameter changes (factor weights, stop-loss threshold, position
    caps) — changes should be tested against historical data before being
    applied live, not made reactively mid-cycle.

## Record-Keeping

- `config/strategy_config.yaml` — all tunable parameters (single source of
  truth; never hardcode a threshold in a script).
- Trade log — append-only, one row per fill.
- Portfolio state — current holdings/cost-basis/cash snapshot.
- Exclusion log — per-cycle universe filter decisions, for auditability.
- Review notes — quarterly retrospectives (step 18).

## Suggested Next Implementation Steps (code, not yet built)

1. `src/data/` — fetchers for constituents, prices, fundamentals, status flags.
2. `src/factors/` — winsorize/z-score/composite scoring functions, unit-tested
   against a small fixture dataset.
3. `src/portfolio/` — target-weight construction, cap enforcement, order-list
   generation.
4. `src/risk/` — daily stop-loss and circuit-breaker checks.
5. `src/backtest/` — historical simulation harness to validate the strategy
   before risking capital, including realistic transaction costs (commission,
   stamp duty, slippage) and T+1 settlement constraints.
6. Backtest across at least one full bull and one full bear regime before any
   live capital is committed.
