"""Execution adapters.

`PaperBroker` is the default and only fully-implemented adapter: it never
sends real orders, it just computes the diff between current and target
weights and appends the resulting orders to a CSV log. This is intentional
-- live trading requires a broker-specific adapter (e.g. a QMT/miniQMT
gateway or a licensed broker API) that is out of scope here and must be
added deliberately, not defaulted into.
"""
from __future__ import annotations

import csv
import os
from datetime import datetime
from pathlib import Path

import pandas as pd


class PaperBroker:
    def __init__(self, order_log_path: str):
        self.order_log_path = order_log_path
        Path(order_log_path).parent.mkdir(parents=True, exist_ok=True)
        if not os.path.exists(order_log_path):
            with open(order_log_path, "w", newline="") as f:
                csv.writer(f).writerow(
                    ["timestamp", "symbol", "side", "target_weight", "prev_weight"]
                )

    def rebalance_to(self, target_weights: pd.Series, current_weights: pd.Series) -> pd.DataFrame:
        """Compute and log the orders needed to move from current_weights to
        target_weights. Returns the orders as a DataFrame; does not touch
        any real account.
        """
        all_symbols = current_weights.index.union(target_weights.index)
        cur = current_weights.reindex(all_symbols, fill_value=0.0)
        tgt = target_weights.reindex(all_symbols, fill_value=0.0)
        diff = tgt - cur
        orders = diff[diff.abs() > 1e-6]

        rows = []
        ts = datetime.utcnow().isoformat()
        with open(self.order_log_path, "a", newline="") as f:
            writer = csv.writer(f)
            for symbol, delta in orders.items():
                side = "BUY" if delta > 0 else "SELL"
                writer.writerow([ts, symbol, side, tgt[symbol], cur[symbol]])
                rows.append({"timestamp": ts, "symbol": symbol, "side": side,
                             "target_weight": tgt[symbol], "prev_weight": cur[symbol]})
        return pd.DataFrame(rows)


class LiveBrokerNotImplemented:
    """Placeholder that raises clearly instead of silently no-op'ing.

    Wire up a real adapter here before ever setting execution.mode: "live"
    in config/strategy.yaml.
    """

    def rebalance_to(self, *args, **kwargs):
        raise NotImplementedError(
            "No live broker adapter is configured. Implement one (e.g. a "
            "QMT/miniQMT gateway or your broker's official API) and wire it "
            "in before switching execution.mode to 'live'."
        )


def get_broker(cfg: dict):
    mode = cfg["execution"]["mode"]
    if mode == "paper":
        return PaperBroker(cfg["execution"]["order_log_path"])
    if mode == "live":
        return LiveBrokerNotImplemented()
    raise ValueError(f"Unknown execution mode: {mode}")
