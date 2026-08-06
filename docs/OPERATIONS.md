# Operations Runbook

This is the step-by-step guide to setting up, running, and monitoring the
strategy. Read `STRATEGY.md` first for the "why"; this doc is the "how."

## 0. One-time environment setup

1. Install Python 3.10+.
2. From the repo root:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
3. Review and adjust `config/strategy.yaml` for your capital, risk limits,
   and cost assumptions. In particular:
   - `backtest.initial_capital` -- your actual starting capital.
   - `risk.*` -- confirm the position/sector caps and drawdown thresholds
     match your risk tolerance.
   - `costs.*` -- confirm commission and stamp duty against your broker's
     actual schedule (rates change; do not trust the defaults blindly).
4. Run the test suite to confirm the environment is sound:
   ```
   pytest tests/ -q
   ```
   All tests use synthetic data and require no network access.

## 1. Backtest before touching real capital

Never go live on a strategy you have not backtested over a realistic
period, including at least one full market drawdown.

```python
from src.data.fetch import generate_synthetic_universe  # or your own real-data loader
from src.backtest.backtester import run_backtest, performance_summary
import yaml

cfg = yaml.safe_load(open("config/strategy.yaml"))
data = generate_synthetic_universe(...)  # replace with real historical prices once available
result = run_backtest(data["prices"], data["meta"].set_index("symbol")["industry"], cfg)
print(performance_summary(result["equity_curve"].dropna()))
```

Review at minimum: CAGR, Sharpe, max drawdown, and turnover
(`result["turnover_history"]`). If max drawdown or volatility materially
exceeds what you configured as your risk tolerance, revisit `config/strategy.yaml`
before proceeding -- do not just override the risk overlay after the fact.

## 2. Paper trading (mandatory before live)

Run in `execution.mode: "paper"` (the default) for at least one full
rebalance cycle -- ideally 1-3 months -- before considering live execution.
Paper mode logs every order to `logs/orders.csv` without touching a real
account.

Daily invocation:
```
python -m src.main --config config/strategy.yaml
```

What happens on each run:
1. Fetches current CSI 300 constituents and price history (via akshare).
2. Marks the portfolio to market using the previous day's held weights.
3. Checks per-position stop-losses; any breach is exited immediately
   regardless of the rebalance schedule.
4. If today is a rebalance day (`rebalance.day_of_month`, or forced with
   `--force-rebalance`), recomputes factor scores, target weights, and
   applies the volatility-targeting + drawdown risk overlay, then logs the
   resulting orders.
5. Persists state to `logs/state.json` (current weights, entry prices,
   running equity) and appends to `logs/equity_curve.csv`.

If you have no network access to China market data sources, use
`--synthetic` to exercise the full pipeline against generated data for
development/demo purposes only -- never use `--synthetic` output as a
basis for real decisions.

## 3. Daily operating cadence

Run once per trading day, after China market close (A-shares close 15:00
China Standard Time). Recommended: a daily cron/scheduled task.

```
0 16 * * 1-5  cd /path/to/NewAgentForInvest && .venv/bin/python -m src.main --config config/strategy.yaml >> logs/run.log 2>&1
```
(16:00 China time; adjust the cron timezone to match your server.)

Each day, check:
- `logs/run.log` for errors or `DataUnavailableError` warnings (a data
  source outage should not silently corrupt state -- the script will use
  cached data if available and error clearly if not).
- `logs/state.json` for the current equity and drawdown.
- Any stop-loss triggers logged mid-cycle (outside the normal monthly
  rebalance).

## 4. Monthly rebalance cadence

On `rebalance.day_of_month` (default: the 1st trading day of the month),
the daily run automatically recomputes and logs new target weights. No
separate manual step is required, but you should:
1. Review the new target weights and cash allocation logged to
   `logs/run.log`.
2. Sanity-check position count (should be `selection.top_n` or fewer) and
   that no position/sector breaches the configured caps.
3. If `execution.mode` is `"live"`, confirm the broker adapter actually
   executed the logged orders (see step 6) -- do not assume the log alone
   means fills happened.

## 5. Monitoring checklist (every run)

- [ ] Equity moved in a way consistent with market conditions (a large
      unexplained equity jump/drop usually means a data problem, not a
      real return).
- [ ] Drawdown from peak is within expectations for `risk.max_drawdown_deleverage`
      / `risk.max_drawdown_flat`.
- [ ] No repeated `DataUnavailableError` warnings (stale cached data being
      reused for multiple days is a silent risk).
- [ ] `logs/orders.csv` order count/size looks sane for the rebalance
      (a sudden 100% portfolio turnover on a single day is a red flag --
      investigate before assuming it's correct).

## 6. Going live (execution.mode: "live")

The `PaperBroker` is the only implemented adapter. Do **not** flip
`execution.mode` to `"live"` in `config/strategy.yaml` until:
1. You have implemented a real broker adapter in `src/execution/broker.py`
   (e.g. a QMT/miniQMT gateway, or your broker's official trading API) that
   replaces `LiveBrokerNotImplemented`.
2. That adapter has been tested against your broker's sandbox/simulation
   environment, if one is available.
3. You have confirmed your account/entity is legally permitted to trade
   China A-shares directly or via QFII/Stock Connect, and that automated
   order submission is permitted under your broker's terms.
4. You have set position-size limits at the broker level as a second line
   of defense independent of this codebase's risk overlay.

## 7. Incident response

- **Data source outage**: the pipeline falls back to the last cached
  Parquet file per symbol/index (`data/cache/`). If no cache exists it
  raises `DataUnavailableError` rather than silently proceeding -- treat
  this as "do not rebalance today," not "retry with stale assumptions."
- **Unexpected large drawdown**: the drawdown circuit breaker
  (`risk.max_drawdown_deleverage` / `max_drawdown_flat`) should already be
  cutting exposure automatically. If drawdown exceeds `max_drawdown_flat`
  and the system is not fully flat, treat this as a bug -- stop the
  scheduled job and investigate `src/risk/risk_manager.py` before the next
  run.
- **Suspected bad fill / broker desync** (once live): halt automated
  runs (disable the cron job), reconcile `logs/state.json` weights against
  actual broker positions manually, and only resume once they match.

## 8. Change management

Any change to `config/strategy.yaml` risk parameters (position caps, vol
target, drawdown thresholds) should be re-backtested (step 1) before being
deployed to a live or paper run -- treat config changes with the same care
as code changes.
