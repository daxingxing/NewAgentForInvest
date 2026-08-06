"""Daily orchestrator: fetch data -> mark-to-market -> stop-loss check ->
rebalance (if due) -> log/execute via the configured broker adapter.

Usage:
    python -m src.main --config config/strategy.yaml
    python -m src.main --config config/strategy.yaml --synthetic   # offline dev/demo
    python -m src.main --config config/strategy.yaml --force-rebalance

State (current weights, entry prices, running equity) persists in
`logs/state.json` between runs so this script is safe to invoke once per
trading day from cron without losing portfolio context.
"""
from __future__ import annotations

import argparse
import json
import logging
import sys
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data import fetch
from src.strategy.factors import composite_score, realized_volatility
from src.strategy.signals import build_target_weights
from src.risk.risk_manager import apply_risk_overlay, compute_drawdown, check_stop_losses
from src.execution.broker import get_broker

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("invest_agent")

STATE_PATH = Path("logs/state.json")
EQUITY_CURVE_PATH = Path("logs/equity_curve.csv")


def load_config(path: str) -> dict:
    with open(path) as f:
        return yaml.safe_load(f)


def load_state(initial_capital: float) -> dict:
    if STATE_PATH.exists():
        with open(STATE_PATH) as f:
            return json.load(f)
    return {"equity": initial_capital, "weights": {}, "entry_prices": {}, "last_date": None}


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2, default=str)


def append_equity_curve(dt: str, equity: float) -> None:
    EQUITY_CURVE_PATH.parent.mkdir(parents=True, exist_ok=True)
    is_new = not EQUITY_CURVE_PATH.exists()
    with open(EQUITY_CURVE_PATH, "a") as f:
        if is_new:
            f.write("date,equity\n")
        f.write(f"{dt},{equity}\n")


def load_universe_prices(cfg: dict, synthetic: bool):
    if synthetic:
        log.warning("Using SYNTHETIC data -- for development/demo only, not real market data.")
        data = fetch.generate_synthetic_universe(
            start_date=cfg["backtest"]["start_date"], end_date=cfg["backtest"]["end_date"])
        return data["prices"], data["meta"]

    constituents = fetch.get_index_constituents(cfg["universe"]["index_code"])
    if cfg["universe"]["exclude_st"]:
        constituents = constituents[
            ~constituents.apply(lambda r: fetch.is_st_or_suspended(r["symbol"], r["name"]), axis=1)
        ]

    bars = {}
    for symbol in constituents["symbol"]:
        try:
            df = fetch.get_daily_bars(symbol, cfg["backtest"]["start_date"],
                                       date.today().isoformat())
            bars[symbol] = df.set_index("date")["close"]
        except fetch.DataUnavailableError:
            log.warning("Skipping %s: no data available", symbol)
    prices = pd.DataFrame(bars)
    return prices, constituents


def is_rebalance_day(today: date, cfg: dict) -> bool:
    return today.day == cfg["rebalance"]["day_of_month"] or today.weekday() == 0


def run_daily(cfg: dict, synthetic: bool = False, force_rebalance: bool = False) -> None:
    prices, meta = load_universe_prices(cfg, synthetic)
    if prices.empty:
        log.error("No price data available; aborting run.")
        return

    today = prices.index[-1]
    sector_map = meta.set_index("symbol")["industry"] if "industry" in meta.columns else None

    state = load_state(cfg["backtest"]["initial_capital"])
    current_weights = pd.Series(state["weights"], dtype=float)
    entry_prices = pd.Series(state["entry_prices"], dtype=float)

    today_prices = prices.loc[today]
    if state["last_date"] is not None and not current_weights.empty:
        prev_prices = prices.loc[:today].iloc[-2] if len(prices.loc[:today]) > 1 else today_prices
        day_ret = ((today_prices.reindex(current_weights.index) /
                    prev_prices.reindex(current_weights.index) - 1).fillna(0.0)
                   * current_weights).sum()
        state["equity"] *= (1 + day_ret)

    broker = get_broker(cfg)

    if not current_weights.empty and not entry_prices.empty:
        stopped = check_stop_losses(entry_prices, today_prices, cfg["risk"]["stop_loss_per_position"])
        if len(stopped) > 0:
            log.info("Stop-loss triggered for: %s", list(stopped))
            current_weights = current_weights.drop(stopped, errors="ignore")
            entry_prices = entry_prices.drop(stopped, errors="ignore")
            broker.rebalance_to(current_weights, pd.Series(state["weights"], dtype=float))

    do_rebalance = force_rebalance or is_rebalance_day(today.date() if hasattr(today, "date") else today, cfg)
    if do_rebalance:
        log.info("Rebalancing portfolio as of %s", today)
        scores = composite_score(prices, cfg).loc[today]
        vol = realized_volatility(prices, cfg["factors"]["low_volatility"]["lookback_days"]).loc[today]

        equity_history = pd.read_csv(EQUITY_CURVE_PATH)["equity"] if EQUITY_CURVE_PATH.exists() else pd.Series([state["equity"]])
        realized_vol = equity_history.pct_change().dropna().tail(60).std() * (252 ** 0.5) if len(equity_history) > 5 else float("nan")
        drawdown = compute_drawdown(equity_history).iloc[-1] if len(equity_history) else 0.0

        target = build_target_weights(scores, vol, sector_map, cfg)
        scaled, cash_weight = apply_risk_overlay(target, realized_vol, drawdown, cfg)

        broker.rebalance_to(scaled, current_weights)
        current_weights = scaled
        entry_prices = today_prices.reindex(scaled.index)
        log.info("New target weights (%d positions, %.1f%% cash): %s",
                  len(scaled), cash_weight * 100, scaled.round(4).to_dict())

    state["weights"] = current_weights.to_dict()
    state["entry_prices"] = entry_prices.to_dict()
    state["last_date"] = str(today)
    save_state(state)
    append_equity_curve(str(today), state["equity"])
    log.info("Run complete. Equity: %.2f", state["equity"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/strategy.yaml")
    parser.add_argument("--synthetic", action="store_true",
                         help="Use synthetic data instead of live akshare data (offline dev/demo).")
    parser.add_argument("--force-rebalance", action="store_true")
    args = parser.parse_args()

    cfg = load_config(args.config)
    run_daily(cfg, synthetic=args.synthetic, force_rebalance=args.force_rebalance)


if __name__ == "__main__":
    main()
