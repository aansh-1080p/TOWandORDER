"""Leakage-aware rolling backtest of station ranking signals.

Only records dated on or before each cutoff construct a ranking. The following
seven days of recorded tickets provide an observational, enforcement-biased
outcome. This does not validate traffic delay or intervention effects.
"""
from __future__ import annotations

from datetime import timedelta

import duckdb
import numpy as np
import pandas as pd

from tow_and_order import config as C

METHODS = ("Recorded volume", "Historical PCIS", "Blind-spot proxy")


def _scale(series: pd.Series) -> pd.Series:
    s = series.astype(float)
    lo, hi = float(s.min()), float(s.max())
    return (s - lo) / (hi - lo) if hi > lo else pd.Series(0.0, index=s.index)


def _rankings(train: pd.DataFrame, cutoff: pd.Timestamp) -> dict[str, list[str]]:
    g = train.groupby("police_station", observed=True)
    features = g.agg(n=("police_station", "size"), severity=("severity", "mean"),
                     location=("loc_score", "mean"), peak=("peak_w", "mean"),
                     evening=("evening", "mean"))
    recent = train[train["day"] > cutoff - pd.Timedelta(days=28)].groupby("police_station").size()
    prior = train[(train["day"] <= cutoff - pd.Timedelta(days=28)) &
                  (train["day"] > cutoff - pd.Timedelta(days=56))].groupby("police_station").size()
    features["trend"] = ((recent.reindex(features.index, fill_value=0) -
                          prior.reindex(features.index, fill_value=0)) /
                         (prior.reindex(features.index, fill_value=0) + 10)).clip(-2, 2)
    weights = C.PCIS_WEIGHTS
    features["pcis"] = (weights["V"] * _scale(np.log1p(features["n"])) +
                        weights["S"] * _scale(features["severity"]) +
                        weights["L"] * _scale(features["location"]) +
                        weights["P"] * _scale(features["peak"]) +
                        weights["T"] * _scale(features["trend"]))
    # Device IDs are absent from the committed clean artifact. Ticket activity
    # by hour is therefore an imperfect exposure proxy, calculated on train only.
    by_hour = train.groupby("hour").size().reindex(range(24), fill_value=0)
    exposure = (by_hour / max(int(by_hour.max()), 1)).clip(lower=C.EXPOSURE_FLOOR)
    ipw = (1 / exposure).clip(upper=C.IPW_WEIGHT_CAP)
    weighted = train.assign(ipw=train["hour"].map(ipw))
    latent = weighted.groupby("police_station")["ipw"].sum().reindex(features.index, fill_value=0)
    prior_congestion = (0.35 + 0.65 * features["location"]).clip(0, 1)
    divergence = (prior_congestion - features["evening"]).clip(lower=0)
    features["blind"] = _scale(latent) * _scale(divergence)
    return {
        "Recorded volume": features.sort_values("n", ascending=False).index.tolist(),
        "Historical PCIS": features.sort_values("pcis", ascending=False).index.tolist(),
        "Blind-spot proxy": features.sort_values("blind", ascending=False).index.tolist(),
    }


def run_backtest(top_k: int = 8, folds: int = 8, source: pd.DataFrame | None = None) -> dict:
    if not 1 <= top_k <= 20 or not 1 <= folds <= 20:
        raise ValueError("Unsupported backtest configuration")
    if source is None:
        path = C.PROCESSED / "violations_clean.parquet"
        source = duckdb.read_parquet(str(path)).project(
            "police_station, created_ist, severity, loc_score, peak_w, hour"
        ).df()
    df = source.copy()
    df["day"] = pd.to_datetime(df["created_ist"]).dt.normalize()
    df["evening"] = df["hour"].between(17, 20).astype(float)
    df = df.dropna(subset=["police_station", "day", "severity", "loc_score", "peak_w", "hour"])
    first, last = df["day"].min(), df["day"].max()
    results = []
    for i in range(folds, 0, -1):
        cutoff = last - pd.Timedelta(days=7 * i)
        if (cutoff - first).days < 56:
            continue
        train = df[df["day"] <= cutoff]
        observed = df[(df["day"] > cutoff) & (df["day"] <= cutoff + timedelta(days=7))]
        actual = observed.groupby("police_station").size().sort_values(ascending=False)
        actual_top = set(actual.head(top_k).index)
        for method, ordered in _rankings(train, cutoff).items():
            chosen = ordered[:top_k]
            results.append({"cutoff": cutoff.date().isoformat(),
                            "test_end": (cutoff + timedelta(days=7)).date().isoformat(),
                            "method": method,
                            "precision_at_k": round(len(set(chosen) & actual_top) / top_k, 3),
                            "ticket_share_pct": round(100 * actual.reindex(chosen, fill_value=0).sum() / max(actual.sum(), 1), 1),
                            "selected": chosen,
                            "train_records": len(train), "test_records": len(observed)})
    if not results:
        raise ValueError("At least 63 days of historical records are required")
    weekly = pd.DataFrame(results)
    summary = []
    for method in METHODS:
        sub = weekly[weekly["method"] == method]
        summary.append({"method": method,
                        "mean_precision_at_k": round(float(sub["precision_at_k"].mean()), 3),
                        "mean_ticket_share_pct": round(float(sub["ticket_share_pct"].mean()), 1)})
    return {"top_k": top_k, "folds": len(results) // len(METHODS),
            "data_start": first.date().isoformat(), "data_end": last.date().isoformat(),
            "summary": summary, "weekly": results,
            "outcome": "Next 7 days of recorded tickets, not true violations or congestion",
            "replay_note": "Scores are reconstructed from pre-cutoff records. The blind-spot replay uses ticket-hour activity as an exposure proxy because historical device IDs are not in the committed clean artifact; it is not an exact replay of the production blind-spot score."}
