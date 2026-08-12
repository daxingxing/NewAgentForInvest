"""CLI entry point tying together the pipeline described in
docs/OPERATIONS.md. Run as `python -m src.main <command> ...`.
"""
from pathlib import Path

import click
import pandas as pd

from src.config import load_config
from src.data import fetch as data_fetch
from src.factors.compute import compute_composite_score, compute_momentum
from src.portfolio.construct import diff_orders, filter_eligible, select_with_hysteresis, size_positions
from src.risk import rules as risk_rules


@click.group()
def cli():
    pass


@cli.command()
@click.option("--universe", default="csi300", help="Universe key, e.g. csi300")
def fetch(universe):
    cfg = load_config()
    index_code = cfg["universe"]["index"]
    cache_dir = cfg["data"]["cache_dir"]

    constituents = data_fetch.get_index_constituents(index_code, cache_dir)
    symbols = constituents["symbol"].tolist()
    click.echo(f"Fetched {len(symbols)} constituents for {universe}")

    end_date = pd.Timestamp.today().strftime("%Y-%m-%d")
    start_date = (pd.Timestamp.today() - pd.Timedelta(days=250)).strftime("%Y-%m-%d")
    prices = data_fetch.get_daily_prices(symbols, start_date, end_date, cache_dir)
    click.echo(f"Fetched {len(prices)} price rows")

    fundamentals = data_fetch.get_fundamentals(symbols, cache_dir)
    click.echo(f"Fetched fundamentals for {len(fundamentals)} symbols")


@cli.command()
@click.option("--date", required=True, help="Scoring date YYYY-MM-DD")
def score(date):
    cfg = load_config()
    cache_dir = cfg["data"]["cache_dir"]

    prices = pd.read_parquet(Path(cache_dir) / "daily_prices.parquet")
    fundamentals = pd.read_parquet(Path(cache_dir) / "fundamentals.parquet")

    momentum = compute_momentum(prices[prices["date"] <= date])
    scored = compute_composite_score(fundamentals, momentum, cfg["factors"])
    out_path = Path(cache_dir) / f"scores_{date}.csv"
    scored.to_csv(out_path, index=False)
    click.echo(f"Wrote scores for {len(scored)} symbols to {out_path}")


@cli.command()
@click.option("--date", required=True, help="Rebalance date YYYY-MM-DD")
@click.option("--top-n", default=None, type=int, help="Override config portfolio.top_n")
@click.option("--current-holdings", default="holdings.csv", help="Path to current holdings CSV")
def construct(date, top_n, current_holdings):
    cfg = load_config()
    if top_n:
        cfg["portfolio"]["top_n"] = top_n
    cache_dir = cfg["data"]["cache_dir"]

    scored = pd.read_csv(Path(cache_dir) / f"scores_{date}.csv")
    flags = data_fetch.is_st_or_suspended(scored["symbol"].tolist())

    prices = pd.read_parquet(Path(cache_dir) / "daily_prices.parquet")
    recent = prices[prices["date"] <= date]
    liquidity = (
        recent.groupby("symbol")
        .agg(avg_daily_turnover_cny=("turnover", "mean"), history_days=("date", "count"))
        .reset_index()
    )

    eligible = filter_eligible(scored, flags, liquidity, cfg)

    current = pd.read_csv(current_holdings) if Path(current_holdings).exists() else pd.DataFrame(columns=["symbol", "shares"])
    selected = select_with_hysteresis(eligible, set(current["symbol"]), cfg)
    target = size_positions(eligible, selected, cfg)

    target.to_csv("target_portfolio.csv", index=False)
    click.echo(f"Wrote target portfolio ({len(target)} positions) to target_portfolio.csv")


@cli.command()
@click.option("--current", default="holdings.csv")
@click.option("--target", default="target_portfolio.csv")
@click.option("--nav", required=True, type=float, help="Current portfolio NAV in CNY")
def diff(current, target, nav):
    cfg = load_config()
    cache_dir = cfg["data"]["cache_dir"]

    current_df = pd.read_csv(current) if Path(current).exists() else pd.DataFrame(columns=["symbol", "shares"])
    target_df = pd.read_csv(target)
    prices = pd.read_parquet(Path(cache_dir) / "daily_prices.parquet")
    latest_prices = prices.sort_values("date").groupby("symbol").tail(1)[["symbol", "close"]]

    orders = diff_orders(current_df, target_df, nav, latest_prices)
    orders.to_csv("orders.csv", index=False)
    click.echo(f"Wrote {len(orders)} orders to orders.csv")


@cli.command(name="risk-check")
@click.option("--current", default="holdings.csv")
def risk_check(current):
    cfg = load_config()
    holdings = pd.read_csv(current)

    stop_losses = risk_rules.check_stop_losses(holdings, cfg)
    if not stop_losses.empty:
        click.echo("STOP-LOSS TRIGGERED:")
        click.echo(stop_losses.to_string(index=False))

    if "sector" in holdings.columns and "weight" in holdings.columns:
        sector_breaches = risk_rules.check_sector_caps(holdings, cfg)
        if not sector_breaches.empty:
            click.echo("SECTOR CAP BREACHED:")
            click.echo(sector_breaches.to_string(index=False))

    if stop_losses.empty and holdings.empty is False:
        click.echo("No stop-loss triggers. Sector caps OK (or not applicable).")


if __name__ == "__main__":
    cli()
