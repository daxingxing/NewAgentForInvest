"""Factor computation and composite scoring, per docs/STRATEGY.md §3."""
import numpy as np
import pandas as pd


def _zscore(series: pd.Series, winsorize_std: float, direction: str) -> pd.Series:
    values = series.astype(float)
    mean, std = values.mean(), values.std(ddof=0)
    if std == 0 or np.isnan(std):
        return pd.Series(0.0, index=series.index)
    z = (values - mean) / std
    z = z.clip(-winsorize_std, winsorize_std)
    return -z if direction == "lower_better" else z


def compute_momentum(prices: pd.DataFrame) -> pd.DataFrame:
    """prices: columns symbol, date, close, sorted by date ascending.

    Returns per-symbol: return_3m, return_6m_skip_1m.
    """
    out = []
    for symbol, g in prices.sort_values("date").groupby("symbol"):
        closes = g["close"].astype(float).values
        if len(closes) < 130:
            out.append({"symbol": symbol, "return_3m": np.nan, "return_6m_skip_1m": np.nan})
            continue
        # ~21 trading days/month
        p_now, p_1m, p_3m, p_6m = closes[-1], closes[-21], closes[-63], closes[-126]
        out.append(
            {
                "symbol": symbol,
                "return_3m": p_now / p_3m - 1.0,
                "return_6m_skip_1m": p_1m / p_6m - 1.0,
            }
        )
    return pd.DataFrame(out)


def compute_composite_score(fundamentals: pd.DataFrame, momentum: pd.DataFrame, factor_cfg: dict) -> pd.DataFrame:
    """Join fundamentals + momentum, z-score each signal, combine per
    docs/STRATEGY.md §3 weighting. Returns symbol, composite_score, sorted desc.
    """
    df = fundamentals.merge(momentum, on="symbol", how="inner")
    winsorize_std = factor_cfg["winsorize_std"]

    family_scores = {}
    for family_name in ("value", "quality", "momentum"):
        family = factor_cfg[family_name]
        signal_zs = []
        for signal_name, signal_cfg in family["signals"].items():
            if signal_name not in df.columns:
                continue
            z = _zscore(df[signal_name], winsorize_std, signal_cfg["direction"])
            signal_zs.append(z)
        family_scores[family_name] = pd.concat(signal_zs, axis=1).mean(axis=1) if signal_zs else 0.0

    df["composite_score"] = sum(
        factor_cfg[name]["weight"] * family_scores[name] for name in ("value", "quality", "momentum")
    )
    return df.sort_values("composite_score", ascending=False).reset_index(drop=True)
