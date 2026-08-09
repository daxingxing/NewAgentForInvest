# Operating Procedure

This is the step-by-step runbook for operating the strategy defined in
`docs/STRATEGY.md`. It is written so that each step can eventually be
backed by a script in `src/`, but every step that touches money is
**manual and requires explicit human confirmation** — this agent
produces candidate lists and reports, it does not submit orders.

## 0. One-Time Setup

1. Open a brokerage account with A-share trading access (this repo does
   not do this for you — it's an offline, human step).
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Copy `config/settings.example.yaml` to `config/settings.yaml` and
   fill in your risk parameters (position caps, watchlist, cash buffer).
   Never commit `config/settings.yaml` if it ends up containing account
   numbers or credentials — keep those in environment variables instead.

## 1. Monthly Screening Run

1. Run the screener:
   ```bash
   python src/screener.py --universe a-share --output reports/screen_$(date +%Y%m%d).csv
   ```
2. The screener applies, in order:
   - Universe filters (liquidity, ST exclusion, listing age) — `src/filters/universe.py`
   - Value + Quality factor screen — `src/filters/fundamental.py`
   - Momentum confirmation — `src/filters/momentum.py`
3. Output is a ranked CSV of candidates with the factor values that
   qualified them (for auditability — never trust a black-box "buy"
   signal).
4. Cross-check any new candidate manually: read the latest annual
   report footnotes and recent announcements for red flags the
   quantitative screen can't see (accounting irregularities,
   litigation, related-party transactions).

## 2. Weekly Momentum Check

1. Run:
   ```bash
   python src/screener.py --mode momentum-only --input current_holdings.csv
   ```
2. Flag any current holding that has lost its momentum confirmation —
   this is a watch signal, not an automatic exit (see Strategy §6).

## 3. Daily Monitoring

1. Run:
   ```bash
   python src/monitor.py --holdings current_holdings.csv
   ```
2. This checks only:
   - Stop-loss breach (−15% from cost)
   - Trading halts / suspensions
   - Major announcements (earnings warnings, regulatory notices)
3. Any stop-loss breach → prepare a sell ticket for human review
   same day. Do not average down on a stop-loss breach.

## 4. Decision Checklist (human sign-off, every trade)

Before entering any order into the brokerage platform, confirm:

- [ ] Position sizing respects the 8% single-name / 30% single-industry
      caps from Strategy §4.
- [ ] Cash buffer stays ≥ 10% after the trade.
- [ ] Entry/exit reason is logged in `reports/trade_log.csv` with the
      rule that triggered it (e.g. "entry: rule 5.1, 2nd consecutive
      screen pass").
- [ ] For exits: which of the 4 exit rules (stop loss / fundamental
      break / valuation / rebalance) applied.

## 5. Quarterly Fundamental Re-check

1. After each quarterly earnings season, re-run the full fundamental
   screen against **current holdings only** (not just new candidates).
2. Any holding that now fails Quality thresholds (ROE < 8%, debt/asset
   > 70%) goes on the exit list per Strategy §6.

## 6. Annual Strategy Review

1. Compute realized performance vs. CSI 300 for the trailing year.
2. Review win rate, average holding period, and whether stop-losses or
   valuation exits were the dominant reason for closed positions.
3. Revisit factor thresholds in `docs/STRATEGY.md` §3 only if there's
   a structural reason (not just one bad quarter) — avoid overfitting
   the rules to recent noise.

## 7. Logging & Record-Keeping

- Every screener run's output CSV is kept under `reports/` (git-ignored
  by default — these are personal, potentially large, and often
  contain no-longer-relevant point-in-time data).
- `reports/trade_log.csv` is the source of truth for what was actually
  done and why; the strategy rules only matter if trades are traceable
  back to them.

## 8. Explicit Non-Automation Boundary

Nothing in this repo places, modifies, or cancels a brokerage order.
Any future addition of order-execution code must:
1. Default to a paper-trading / dry-run mode.
2. Require a separate, explicit opt-in flag to touch a live account.
3. Never store brokerage credentials in the repo or in plaintext config.
