"""Seven-day station forecast for an uploaded ticket CSV.

Uploads are read in memory and never replace the project's archived artifacts.
The time conversion and lag features match the existing ETL/forecast pipeline.
"""
from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO

import numpy as np
import pandas as pd

from tow_and_order import config as C
from tow_and_order.models.train_forecast import BASE_PARAMS, FEATS_BASE, build_grid, indian_holidays, make_features

REQUIRED_COLUMNS = {"created_datetime", "police_station"}
MAX_UPLOAD_BYTES = 150 * 1024 * 1024
MIN_HISTORY_DAYS = 60
HORIZON = 7
FEATURES = [*FEATS_BASE, "samedow_mean", "days_to_holiday"]


class UploadValidationError(ValueError):
    pass


@dataclass
class UploadForecast:
    metadata: dict
    metrics: dict
    series: pd.DataFrame
    city: pd.DataFrame
    top: pd.DataFrame


def daily_counts_from_csv(payload: bytes) -> tuple[pd.DataFrame, dict]:
    if not payload:
        raise UploadValidationError("Choose a non-empty CSV file.")
    if len(payload) > MAX_UPLOAD_BYTES:
        raise UploadValidationError("CSV exceeds the 150 MB upload limit.")
    try:
        header = pd.read_csv(BytesIO(payload), nrows=0, encoding="utf-8-sig")
    except (UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise UploadValidationError("The file must be a UTF-8 CSV with a header row.") from exc
    missing = REQUIRED_COLUMNS - set(header.columns)
    if missing:
        raise UploadValidationError(f"Missing required column(s): {', '.join(sorted(missing))}.")

    columns = list(REQUIRED_COLUMNS | ({"id"} if "id" in header.columns else set()))
    try:
        raw = pd.read_csv(BytesIO(payload), usecols=columns, dtype="string", encoding="utf-8-sig", low_memory=False)
    except (UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise UploadValidationError("Could not read the ticket rows in this CSV.") from exc
    if raw.empty:
        raise UploadValidationError("The CSV has no ticket rows.")

    original_rows = len(raw)
    if "id" in raw:
        present_id = raw["id"].notna() & raw["id"].str.strip().ne("")
        raw = pd.concat([raw[present_id].drop_duplicates(subset="id"), raw[~present_id]]).sort_index()
    stamps = pd.to_datetime(raw["created_datetime"], utc=True, errors="coerce", format="mixed")
    stations = raw["police_station"].str.strip()
    valid = stamps.notna() & stations.notna() & stations.ne("")
    clean = pd.DataFrame({
        "police_station": stations[valid].astype(str),
        "date": stamps[valid].dt.tz_convert(C.TZ_IST).dt.tz_localize(None).dt.normalize(),
    })
    if clean.empty:
        raise UploadValidationError("No rows have both a valid UTC ticket timestamp and police station.")
    daily = clean.groupby(["police_station", "date"], as_index=False).size().rename(columns={"size": "n"})
    span_days = int((daily["date"].max() - daily["date"].min()).days) + 1
    if span_days < MIN_HISTORY_DAYS:
        raise UploadValidationError(f"At least {MIN_HISTORY_DAYS} days of ticket history are needed; this file spans {span_days} days.")
    if len(clean) < 100:
        raise UploadValidationError("At least 100 valid ticket rows are needed for a forecast.")
    info = {
        "rows": original_rows,
        "valid_rows": len(clean),
        "excluded_rows": original_rows - len(clean),
        "stations": int(daily["police_station"].nunique()),
        "date_min": str(daily["date"].min().date()),
        "date_max": str(daily["date"].max().date()),
    }
    return daily, info


def _fit(train: pd.DataFrame):
    import lightgbm as lgb

    params = dict(BASE_PARAMS, n_estimators=136, min_child_samples=15)
    model = lgb.LGBMRegressor(**params).fit(train[FEATURES], np.log1p(train["n"]))
    return model


def _predict(model, rows: pd.DataFrame) -> np.ndarray:
    learned = np.clip(np.expm1(model.predict(rows[FEATURES])), 0, None)
    moving = rows["roll7"].fillna(rows["lag7"]).fillna(0).to_numpy(dtype=float)
    return np.clip(0.5 * learned + 0.5 * moving, 0, None)


def forecast_from_daily(daily: pd.DataFrame, metadata: dict) -> UploadForecast:
    grid = build_grid(daily.copy())
    last = grid["date"].max()
    years = range(grid["date"].min().year, (last + pd.Timedelta(days=HORIZON)).year + 1)
    holidays = indian_holidays(years)
    features = make_features(grid, holidays).dropna(subset=["lag14", "roll28"])
    if features.empty:
        raise UploadValidationError("The ticket history is too short after building lag features.")

    residuals = []
    squared_errors = []
    baseline_errors = []
    actual_total = 0.0
    mase_scale_total = 0.0
    stations = sorted(grid["police_station"].unique().tolist())
    for weeks_back in (2, 1):
        cutoff = last - pd.Timedelta(days=7 * weeks_back)
        train = features[features["date"] <= cutoff]
        actual = grid[(grid["date"] > cutoff) & (grid["date"] <= cutoff + pd.Timedelta(days=7))]
        if train.empty or actual.empty:
            continue
        candidate = _fit(train)
        train_grid = grid[grid["date"] <= cutoff].copy()
        weekly_naive = train_grid.groupby("police_station")["n"].shift(7)
        scale = float((train_grid["n"] - weekly_naive).abs().mean())
        working = train_grid.copy()
        baseline_working = train_grid.copy()
        for horizon in range(1, HORIZON + 1):
            target_date = cutoff + pd.Timedelta(days=horizon)
            next_rows = pd.DataFrame({"police_station": stations, "date": target_date, "n": np.nan})
            working = pd.concat([working, next_rows], ignore_index=True)
            baseline_working = pd.concat([baseline_working, next_rows], ignore_index=True)
            next_features = make_features(working, holidays)
            next_features = next_features[next_features["date"] == target_date]
            baseline_features = make_features(baseline_working, holidays)
            baseline_features = baseline_features[baseline_features["date"] == target_date]
            predicted = pd.Series(_predict(candidate, next_features), index=next_features["police_station"])
            baseline = pd.Series(baseline_features["roll7"].fillna(0).to_numpy(dtype=float),
                                 index=baseline_features["police_station"])
            observed = actual[actual["date"] == target_date].set_index("police_station")["n"].reindex(stations)
            if observed.isna().any():
                raise UploadValidationError("The validation dates are incomplete after preparing daily counts.")
            y = observed.to_numpy(dtype=float)
            errors = np.abs(y - predicted.reindex(stations).to_numpy(dtype=float))
            residuals.extend(errors)
            squared_errors.extend(errors ** 2)
            baseline_errors.extend(np.abs(y - baseline.reindex(stations).to_numpy(dtype=float)))
            actual_total += float(y.sum())
            mase_scale_total += scale * len(y)
            working.loc[working["date"] == target_date, "n"] = predicted.reindex(stations).to_numpy(dtype=float)
            baseline_working.loc[baseline_working["date"] == target_date, "n"] = baseline.reindex(stations).to_numpy(dtype=float)
    if not residuals:
        raise UploadValidationError("Could not evaluate the uploaded history. Add more days of tickets.")

    mae = float(np.mean(residuals))
    baseline_mae = float(np.mean(baseline_errors))
    rmse = float(np.sqrt(np.mean(squared_errors)))
    mase = float(sum(residuals) / mase_scale_total) if mase_scale_total else None
    wape = float(100 * sum(residuals) / actual_total) if actual_total else None
    baseline_gain = float(100 * (1 - mae / baseline_mae)) if baseline_mae else None
    radius = float(np.quantile(residuals, 0.8))
    model = _fit(features)
    history = grid[grid["date"] > last - pd.Timedelta(days=30)].copy()
    history = history.rename(columns={"n": "pred"})
    history["p10"] = history["pred"]
    history["p90"] = history["pred"]
    history["baseline"] = history["pred"]
    history["is_future"] = False
    history["horizon"] = 0

    working = grid.copy()
    future_parts = []
    for horizon in range(1, HORIZON + 1):
        target_date = last + pd.Timedelta(days=horizon)
        next_rows = pd.DataFrame({"police_station": stations, "date": target_date, "n": np.nan})
        working = pd.concat([working, next_rows], ignore_index=True)
        next_features = make_features(working, holidays)
        next_features = next_features[next_features["date"] == target_date].copy()
        predicted = _predict(model, next_features)
        width = radius * (1 + 0.08 * (horizon - 1))
        future_parts.append(pd.DataFrame({
            "police_station": next_features["police_station"].to_numpy(),
            "date": target_date,
            "pred": np.round(predicted, 1),
            "p10": np.round(np.maximum(0, predicted - width), 1),
            "p90": np.round(predicted + width, 1),
            "baseline": np.round(next_features["roll7"].fillna(0).to_numpy(dtype=float), 1),
            "is_future": True,
            "horizon": horizon,
        }))
        working.loc[working["date"] == target_date, "n"] = predicted
    future = pd.concat(future_parts, ignore_index=True)
    series = pd.concat([history[future.columns], future], ignore_index=True)
    city = future.groupby("date", as_index=False)[["pred", "p10", "p90"]].sum()
    top = future[future["horizon"] == 1].nlargest(10, "pred")
    metrics = {
        "mae_model": round(mae, 2),
        "mae_baseline": round(baseline_mae, 2),
        "mase": round(mase, 3) if mase is not None else None,
        "rmse": round(rmse, 2),
        "wape_pct": round(wape, 1) if wape is not None else None,
        "baseline_gain_pct": round(baseline_gain, 1) if baseline_gain is not None else None,
        "validation_station_days": len(residuals),
        "interval": "Approximate 80% range from two recursive seven-day validation windows; coverage is not guaranteed.",
        "model": "LightGBM log-count model blended with seven-day moving average",
    }
    return UploadForecast(metadata, metrics, series, city, top)
