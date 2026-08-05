"""Append-only CSV trade/decision log. See docs/OPERATIONS.md Step 4."""

import csv
import os
from dataclasses import asdict, dataclass

FIELDS = ["date", "ticker", "action", "quantity", "price", "fees", "trigger", "note"]


@dataclass
class TradeLogEntry:
    date: str  # ISO 8601, e.g. "2026-08-05"
    ticker: str
    action: str  # "buy" | "sell"
    quantity: float
    price: float
    fees: float
    trigger: str  # e.g. "monthly_rebalance", "stop_loss", "circuit_breaker", "manual_override"
    note: str = ""


def append_entry(log_path: str, entry: TradeLogEntry) -> None:
    is_new = not os.path.exists(log_path)
    with open(log_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(asdict(entry))


def read_entries(log_path: str) -> list[dict]:
    if not os.path.exists(log_path):
        return []
    with open(log_path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))
