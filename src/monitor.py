"""Daily monitoring pass — see docs/OPERATIONS.md §3.

Checks current holdings for stop-loss breaches only. This never places
an order; a breach is printed so a human can prepare a sell ticket the
same day, per the Decision Checklist in docs/OPERATIONS.md §4.
"""

import argparse
import sys

import pandas as pd

from config import load_config
from data import fetch_universe_snapshot


def check_stop_losses(holdings: pd.DataFrame, config: dict) -> pd.DataFrame:
    stop_loss_pct = config["risk"]["stop_loss_pct"]

    snapshot = fetch_universe_snapshot()[["symbol", "price"]]
    merged = holdings.merge(snapshot, on="symbol", how="left", suffixes=("", "_current"))

    merged["drawdown_from_cost"] = (merged["price_current"] - merged["avg_cost"]) / merged["avg_cost"]
    breaches = merged[merged["drawdown_from_cost"] <= -stop_loss_pct]

    return breaches[["symbol", "name", "avg_cost", "price_current", "drawdown_from_cost"]]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--holdings", required=True, help="CSV with columns: symbol, name, avg_cost")
    parser.add_argument("--config", help="Path to a settings YAML; defaults to config/settings.yaml")
    args = parser.parse_args()

    config = load_config(args.config)
    holdings = pd.read_csv(args.holdings)

    breaches = check_stop_losses(holdings, config)

    if breaches.empty:
        print("No stop-loss breaches.")
    else:
        print("Stop-loss breaches — prepare sell tickets for human review:")
        print(breaches.to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
