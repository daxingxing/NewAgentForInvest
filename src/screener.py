"""Monthly (or on-demand) screening run — see docs/OPERATIONS.md §1.

Produces a ranked CSV of candidates. Does not place any orders; the
output is meant for human review per the Decision Checklist in
docs/OPERATIONS.md §4.
"""

import argparse
import sys

from config import load_config
from data import fetch_fundamentals, fetch_listing_dates, fetch_universe_snapshot
from filters.fundamental import filter_fundamental
from filters.momentum import filter_momentum
from filters.universe import filter_universe


def run_full_screen(config: dict) -> "pd.DataFrame":
    snapshot = fetch_universe_snapshot()
    listing_dates = fetch_listing_dates(snapshot["symbol"].tolist())
    merged = snapshot.merge(listing_dates, on="symbol", how="inner")

    universe = filter_universe(merged, config)
    fundamentals = fetch_fundamentals(universe["symbol"].tolist())
    candidates = filter_fundamental(fundamentals, config)
    candidates = filter_momentum(candidates, config)

    return candidates.sort_values("roe_ttm", ascending=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--universe", default="a-share", choices=["a-share"])
    parser.add_argument("--mode", default="full", choices=["full", "momentum-only"])
    parser.add_argument("--input", help="Existing holdings CSV, required for --mode momentum-only")
    parser.add_argument("--output", required=True, help="Where to write the resulting CSV")
    parser.add_argument("--config", help="Path to a settings YAML; defaults to config/settings.yaml")
    args = parser.parse_args()

    config = load_config(args.config)

    if args.mode == "momentum-only":
        if not args.input:
            parser.error("--mode momentum-only requires --input")
        import pandas as pd

        holdings = pd.read_csv(args.input)
        result = filter_momentum(holdings, config)
    else:
        result = run_full_screen(config)

    result.to_csv(args.output, index=False)
    print(f"Wrote {len(result)} candidates to {args.output}")


if __name__ == "__main__":
    sys.exit(main())
