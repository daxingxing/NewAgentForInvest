"""Command-line entrypoint implementing the operations runbook.

See docs/OPERATIONS.md for when to run each command. Run with:

    python -m newagent.cli <command> [options]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from .backtest.engine import run_backtest, summarize
from .config import load_config
from .data.loader import load_panel
from .factors.compute import compute_composite
from .portfolio.construct import build_universe, select_portfolio
from .portfolio.risk import check_circuit_breaker, check_stop_losses

STATE_DIR = Path("state")


def _latest_date(panel: pd.DataFrame) -> pd.Timestamp:
    return panel["date"].max()


def _resolve_date(panel: pd.DataFrame, date_str: str | None) -> pd.Timestamp:
    return pd.Timestamp(date_str) if date_str else _latest_date(panel)


def _load_holdings() -> pd.DataFrame:
    path = STATE_DIR / "holdings.csv"
    if not path.exists():
        return pd.DataFrame(columns=["symbol", "weight", "entry_price"]).set_index("symbol")
    return pd.read_csv(path).set_index("symbol")


def cmd_update_data(args, config) -> int:
    try:
        panel = load_panel(config)
    except NotImplementedError as exc:
        print(f"update-data: {exc}", file=sys.stderr)
        return 1
    print(
        f"loaded {len(panel)} rows, {panel['symbol'].nunique()} symbols, "
        f"dates {panel['date'].min().date()}..{panel['date'].max().date()}"
    )
    return 0


def cmd_screen(args, config) -> int:
    panel = load_panel(config)
    date = _resolve_date(panel, args.date)
    universe = build_universe(panel, date, config)
    STATE_DIR.mkdir(exist_ok=True)
    out = STATE_DIR / f"universe_{date.date()}.csv"
    pd.Series(universe, name="symbol").to_csv(out, index=False)
    print(f"{len(universe)} eligible symbols as of {date.date()} -> {out}")
    return 0


def cmd_score(args, config) -> int:
    panel = load_panel(config)
    date = _resolve_date(panel, args.date)
    scores = compute_composite(panel, date, config.factor_weights, config.factors.winsorize_pct)
    STATE_DIR.mkdir(exist_ok=True)
    out = STATE_DIR / f"scores_{date.date()}.csv"
    scores.to_csv(out)
    print(scores.head(10).to_string())
    print(f"\nwrote {len(scores)} scores -> {out}")
    return 0


def cmd_construct(args, config) -> int:
    panel = load_panel(config)
    date = _resolve_date(panel, args.date)
    universe = build_universe(panel, date, config)
    scores = compute_composite(panel, date, config.factor_weights, config.factors.winsorize_pct)
    holdings = _load_holdings()
    target = select_portfolio(scores, universe, list(holdings.index), config)

    STATE_DIR.mkdir(exist_ok=True)
    out = STATE_DIR / f"target_weights_{date.date()}.csv"
    target.rename("weight").to_csv(out)
    print(target.to_string())
    print(f"\ncash: {1 - target.sum():.2%}")
    print(f"wrote target weights -> {out}")
    return 0


def cmd_diff(args, config) -> int:
    panel = load_panel(config)
    date = _resolve_date(panel, args.date)
    target_path = STATE_DIR / f"target_weights_{date.date()}.csv"
    if not target_path.exists():
        print(f"no target weights file at {target_path}; run `construct` first", file=sys.stderr)
        return 1

    target = pd.read_csv(target_path, index_col=0)["weight"]
    holdings = _load_holdings()["weight"] if not _load_holdings().empty else pd.Series(dtype=float)

    all_symbols = target.index.union(holdings.index)
    diff = pd.DataFrame(
        {
            "current_weight": holdings.reindex(all_symbols, fill_value=0.0),
            "target_weight": target.reindex(all_symbols, fill_value=0.0),
        }
    )
    diff["delta"] = diff["target_weight"] - diff["current_weight"]
    diff["action"] = diff["delta"].apply(lambda d: "BUY" if d > 1e-6 else ("SELL" if d < -1e-6 else "HOLD"))
    diff = diff.loc[diff["action"] != "HOLD"].sort_values("delta")
    print(diff.to_string())
    print(
        "\nDelta is a portfolio-weight change, not shares — size orders "
        "against your actual account value (see docs/OPERATIONS.md section 2)."
    )
    return 0


def cmd_risk_check(args, config) -> int:
    panel = load_panel(config)
    date = _resolve_date(panel, args.date)
    holdings = _load_holdings()

    actions = []
    if not holdings.empty and "entry_price" in holdings.columns:
        current_prices = panel.loc[panel["date"] == date].set_index("symbol")["close"].to_dict()
        actions += check_stop_losses(
            holdings["weight"].to_dict(),
            holdings["entry_price"].to_dict(),
            current_prices,
            config.risk.stop_loss_pct,
        )

    nav_path = STATE_DIR / "nav_history.csv"
    if nav_path.exists():
        nav_history = pd.read_csv(nav_path, parse_dates=["date"]).set_index("date")["nav"]
        actions.append(
            check_circuit_breaker(
                nav_history,
                config.risk.portfolio_drawdown_circuit_breaker_pct,
                config.risk.circuit_breaker_reduction_pct,
            )
        )

    if not actions:
        print("NO_ACTION: no holdings/NAV history to evaluate yet")
        return 0

    for action in actions:
        print(f"{action.kind}: {action.detail}")
    return 0


def cmd_log_nav(args, config) -> int:
    STATE_DIR.mkdir(exist_ok=True)
    path = STATE_DIR / "nav_history.csv"
    row = pd.DataFrame([{"date": pd.Timestamp(args.date) if args.date else pd.Timestamp.today().normalize(), "nav": args.value}])
    if path.exists():
        existing = pd.read_csv(path, parse_dates=["date"])
        row = pd.concat([existing, row], ignore_index=True)
    row.to_csv(path, index=False)
    print(f"logged NAV={args.value} -> {path}")
    return 0


def cmd_report(args, config) -> int:
    nav_path = STATE_DIR / "nav_history.csv"
    if not nav_path.exists():
        print("no state/nav_history.csv yet; run `log-nav` after each trading day", file=sys.stderr)
        return 1
    nav_history = pd.read_csv(nav_path, parse_dates=["date"]).set_index("date")["nav"]
    summary = summarize(nav_history)
    for key, value in summary.items():
        print(f"{key}: {value}")
    return 0


def cmd_backtest(args, config) -> int:
    panel = load_panel(config)
    result = run_backtest(panel, config)
    for key, value in result["summary"].items():
        print(f"{key}: {value}")
    STATE_DIR.mkdir(exist_ok=True)
    out = STATE_DIR / "backtest_nav.csv"
    result["nav_history"].rename("nav").to_csv(out)
    print(f"\nwrote NAV history -> {out}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="newagent", description=__doc__)
    parser.add_argument("--config", default=None, help="path to strategy.yaml")
    sub = parser.add_subparsers(dest="command", required=True)

    for name, help_text in [
        ("update-data", "refresh/validate the market data panel"),
        ("screen", "rebuild the eligible universe"),
        ("score", "compute factor scores for the universe"),
        ("construct", "build the target portfolio for the next rebalance"),
        ("diff", "diff target weights against current holdings"),
        ("risk-check", "run stop-loss and circuit-breaker checks"),
        ("backtest", "run the historical backtest"),
    ]:
        p = sub.add_parser(name, help=help_text)
        if name != "backtest":
            p.add_argument("--date", default=None, help="as-of date (default: latest in data)")

    log_nav = sub.add_parser("log-nav", help="record today's portfolio NAV")
    log_nav.add_argument("value", type=float, help="current portfolio NAV")
    log_nav.add_argument("--date", default=None)

    sub.add_parser("report", help="print performance summary from logged NAV history")

    return parser


COMMANDS = {
    "update-data": cmd_update_data,
    "screen": cmd_screen,
    "score": cmd_score,
    "construct": cmd_construct,
    "diff": cmd_diff,
    "risk-check": cmd_risk_check,
    "log-nav": cmd_log_nav,
    "report": cmd_report,
    "backtest": cmd_backtest,
}


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = load_config(args.config) if args.config else load_config()
    return COMMANDS[args.command](args, config)


if __name__ == "__main__":
    raise SystemExit(main())
