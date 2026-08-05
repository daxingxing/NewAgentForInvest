"""Order execution. Paper mode simulates fills to a local ledger; live mode
is intentionally unimplemented — see STRATEGY.md section 7 "Going live".
"""

import csv
from pathlib import Path


def execute_orders(orders: dict, mode: str, ledger_path: Path) -> list[dict]:
    if mode == "live":
        raise NotImplementedError(
            "Live trading is not implemented. Going live requires a human to "
            "wire up a licensed broker gateway as a separate, explicit task — "
            "see STRATEGY.md section 7."
        )
    if mode != "paper":
        raise ValueError(f"Unknown execution mode: {mode!r}")

    fills = []
    for code, order in orders.items():
        fills.append(
            {
                "code": code,
                "side": order["side"],
                "delta_weight": order["delta_weight"],
                "status": "simulated_fill",
            }
        )

    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not ledger_path.exists()
    with open(ledger_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["code", "side", "delta_weight", "status"])
        if write_header:
            writer.writeheader()
        writer.writerows(fills)

    return fills
