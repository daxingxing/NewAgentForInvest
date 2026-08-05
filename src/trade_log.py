"""只追加写入的 CSV 交易/决策日志。参见 docs/OPERATIONS.md 第 4 步。"""

import csv
import os
from dataclasses import asdict, dataclass

FIELDS = ["date", "ticker", "action", "quantity", "price", "fees", "trigger", "note"]


@dataclass
class TradeLogEntry:
    date: str  # ISO 8601 格式，例如 "2026-08-05"
    ticker: str
    action: str  # "buy"（买入）| "sell"（卖出）
    quantity: float
    price: float
    fees: float
    trigger: str  # 例如 "monthly_rebalance"（月度调仓）、"stop_loss"（止损）、
    # "circuit_breaker"（熔断）、"manual_override"（人工干预）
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
