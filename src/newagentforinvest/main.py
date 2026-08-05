"""CLI entry point implementing the daily operating procedure from
STRATEGY.md section 4. Runs in paper mode only.
"""

import argparse
import json
from datetime import date
from pathlib import Path

from newagentforinvest.config import load_config

STATE_DIR = Path(__file__).resolve().parents[2] / "state"


def run_daily(config_path: Path | None = None) -> dict:
    cfg = load_config(config_path) if config_path else load_config()

    if cfg["execution"]["mode"] != "paper":
        raise RuntimeError(
            "Refusing to run: execution.mode must be 'paper' for automated runs. "
            "See STRATEGY.md section 7 for how to go live (manual, human-driven)."
        )

    today = date.today().isoformat()
    report = {
        "date": today,
        "steps": [],
    }

    # Step 1: data refresh, step 3: rebalance check, etc. are left as
    # integration points — this scaffold wires the pipeline and config,
    # real data plumbing is filled in per STRATEGY.md as the next task.
    report["steps"].append({"name": "data_refresh", "status": "not_implemented"})
    report["steps"].append({"name": "risk_checks", "status": "not_implemented"})
    report["steps"].append({"name": "rebalance_check", "status": "not_implemented"})

    STATE_DIR.mkdir(parents=True, exist_ok=True)
    report_path = STATE_DIR / f"daily_report_{today}.json"
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    return report


def main():
    parser = argparse.ArgumentParser(description="Run the daily investment agent procedure.")
    parser.add_argument("--config", type=Path, default=None)
    args = parser.parse_args()
    report = run_daily(args.config)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
