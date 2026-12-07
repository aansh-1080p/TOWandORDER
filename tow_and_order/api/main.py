"""Read-only API over Tow&Order's precomputed analytics artifacts."""
from __future__ import annotations

import json
import os
import tempfile
import time
import uuid
from contextvars import ContextVar
from datetime import date
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Literal

import pandas as pd
import duckdb
import h3
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from tow_and_order import config as C, scoring
from tow_and_order.copilot import engine as copilot_engine
from tow_and_order.copilot.provenance import evidence
from tow_and_order.evaluation.backtest import run_backtest
from tow_and_order.etl.build_artifacts import main as build_artifacts
from tow_and_order.models.upload_forecast import MAX_UPLOAD_BYTES, UploadValidationError, forecast_from_daily
from tow_and_order.planning.patrol import plan as plan_patrol

app = FastAPI(title="Tow&Order API", version="1.0.0")
_copilot_lock = Lock()
_datasets: dict[str, tuple[tempfile.TemporaryDirectory, float]] = {}
_dataset_lock = Lock()
_active_dataset: ContextVar[str | None] = ContextVar("tow_and_order_dataset", default=None)


def data_dir() -> Path:
    dataset_id = _active_dataset.get()
    if dataset_id is None:
        return C.PROCESSED
    entry = _datasets.get(dataset_id)
    if entry is None:
        raise HTTPException(404, "Uploaded dataset is no longer available. Upload it again.")
    return Path(entry[0].name)


@app.middleware("http")
async def select_dataset(request, call_next):
    dataset_id = request.headers.get("X-Tow-Order-Dataset")
    if dataset_id and dataset_id not in _datasets:
        return JSONResponse({"detail": "Uploaded dataset is no longer available. Upload it again."}, status_code=404)
    token = _active_dataset.set(dataset_id)
    try:
        return await call_next(request)
    finally:
        _active_dataset.reset(token)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000"],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "X-Tow-Order-Dataset"],
)


def frame(name: str) -> pd.DataFrame:
    allowed = {
        "cell_pcis", "station_pcis", "junction_pcis", "forecast", "forecast_city",
        "monthly_trend", "hourly_profile", "violation_mix", "daily_total",
    }
    if name not in allowed:
        raise HTTPException(404, "Unknown dataset")
    return _read_frame(str(data_dir()), name)


@lru_cache(maxsize=96)
def _read_frame(directory: str, name: str) -> pd.DataFrame:
    path = Path(directory) / f"{name}.parquet"
    if not path.exists():
        raise HTTPException(503, f"Missing artifact: {name}")
    return duckdb.read_parquet(str(path)).df()


def records(df: pd.DataFrame) -> list[dict]:
    return json.loads(df.to_json(orient="records", date_format="iso"))


def metadata() -> dict:
    return json.loads((data_dir() / "meta.json").read_text())


def metrics() -> dict:
    path = (data_dir() / "metrics.json") if _active_dataset.get() else (C.MODELS.parent / "metrics.json")
    return json.loads(path.read_text())


@app.get("/api/health")
def health():
    return {"ok": (data_dir() / "cell_pcis.parquet").exists()}


@app.get("/api/overview")
def overview():
    meta = metadata()
    forecast = frame("forecast")
    future = forecast.loc[forecast["is_future"], "date"]
    return {
        "meta": meta,
        "metrics": metrics(),
        "forecast_start": str(future.min().date()),
        "forecast_end": str(future.max().date()),
        "historical": date.fromisoformat(meta["date_max"]) < date.today(),
        "top_stations": records(frame("station_pcis").nlargest(6, "blindspot_risk")[[
            "police_station", "PCIS", "blindspot_risk", "violations", "tier"
        ]]),
        "monthly": records(frame("monthly_trend")),
        "violation_mix": records(frame("violation_mix").head(8)),
    }


@app.get("/api/cells")
def cells(metric: Literal["PCIS", "blindspot_risk"] = "PCIS", limit: int = Query(1200, ge=1, le=50000)):
    df = frame("cell_pcis").nlargest(limit, metric)
    out = records(df[["h3_r9", "lat", "lon", "PCIS", "blindspot_risk", "violations", "tier", "police_station", "junction_name"]])
    for row in out:
        row["polygon"] = [[lon, lat] for lat, lon in h3.cell_to_boundary(row["h3_r9"])]
    return out


@app.get("/api/stations")
def stations():
    df = frame("station_pcis").sort_values("blindspot_risk", ascending=False)
    return records(df[["police_station", "lat", "lon", "PCIS", "blindspot_risk", "gap_score", "violations", "tier", "peak_hour", "reason", "V", "S", "L", "P", "T"]])


@app.get("/api/junctions")
def junctions():
    df = frame("junction_pcis").sort_values("blindspot_risk", ascending=False)
    return records(df[["junction_name", "lat", "lon", "PCIS", "blindspot_risk", "gap_score", "violations", "tier", "peak_hour", "reason", "V", "S", "L", "P", "T"]])


@app.get("/api/forecast")
def forecast(station: str | None = None):
    df = frame("forecast")
    names = sorted(df["police_station"].unique().tolist())
    chosen = station or ("Upparpet" if "Upparpet" in names else names[0])
    if chosen not in names:
        raise HTTPException(404, "Unknown station")
    rows = df[df["police_station"] == chosen].sort_values("date")
    top = df[(df["is_future"]) & (df["horizon"] == 1)].nlargest(10, "pred")
    return {
        "stations": names,
        "selected": chosen,
        "series": records(rows[["date", "pred", "p10", "p90", "baseline", "is_future"]]),
        "top": records(top[["police_station", "date", "pred", "p10", "p90"]]),
        "city": records(frame("forecast_city")),
    }


@app.post("/api/forecast/upload")
async def forecast_upload(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(422, "Upload a CSV file with the ticket dataset schema.")
    try:
        dataset_id, result = await run_in_threadpool(_build_uploaded_dataset, file.file)
    except UploadValidationError as exc:
        raise HTTPException(422, str(exc)) from exc
    finally:
        await file.close()
    return {
        "dataset_id": dataset_id,
        "metadata": result.metadata,
        "metrics": result.metrics,
        "stations": sorted(result.series["police_station"].unique().tolist()),
        "series": records(result.series),
        "top": records(result.top[["police_station", "date", "pred", "p10", "p90"]]),
        "city": records(result.city),
    }


def _build_uploaded_dataset(payload):
    source = BytesIO(payload) if isinstance(payload, bytes) else payload
    source.seek(0, 2)
    size = source.tell()
    source.seek(0)
    if not size or size > MAX_UPLOAD_BYTES:
        raise UploadValidationError("Choose a non-empty CSV up to 150 MB.")
    try:
        raw = pd.read_csv(source, low_memory=False)
    except (UnicodeError, pd.errors.ParserError, pd.errors.EmptyDataError) as exc:
        raise UploadValidationError("The file must be a readable UTF-8 ticket CSV.") from exc
    required = {"id", "created_datetime", "police_station", "violation_type", "latitude", "longitude",
                "location", "junction_name", "vehicle_number", "vehicle_type"}
    missing = required - set(raw.columns)
    if missing:
        raise UploadValidationError(f"Missing required column(s): {', '.join(sorted(missing))}.")
    if len(raw) < 100:
        raise UploadValidationError("At least 100 ticket rows are needed.")
    raw = raw.drop_duplicates(subset="id")
    workspace = tempfile.TemporaryDirectory(prefix="tow_and_order-upload-")
    directory = Path(workspace.name)
    try:
        build_artifacts(raw, output_dir=directory)
        meta = json.loads((directory / "meta.json").read_text())
        if meta["total_violations"] < 100 or meta["n_stations"] < 1:
            raise UploadValidationError("At least 100 valid Bengaluru ticket rows are needed.")
        if (date.fromisoformat(meta["date_max"]) - date.fromisoformat(meta["date_min"])).days < 63:
            raise UploadValidationError("At least 64 days of valid ticket history are needed for the site backtest.")
        daily = pd.read_parquet(directory / "daily_station.parquet")
        info = {"rows": len(raw), "valid_rows": meta["total_violations"],
                "excluded_rows": len(raw) - meta["total_violations"],
                "stations": meta["n_stations"], "date_min": meta["date_min"], "date_max": meta["date_max"]}
        result = forecast_from_daily(daily, info)
        result.series.to_parquet(directory / "forecast.parquet", index=False)
        result.city.to_parquet(directory / "forecast_city.parquet", index=False)
        (directory / "metrics.json").write_text(json.dumps(result.metrics))
        clean = pd.read_parquet(directory / "violations_clean.parquet")
        backtest_data = run_backtest(top_k=min(8, meta["n_stations"]), source=clean)
        (directory / "ranking_backtest.json").write_text(json.dumps(backtest_data))
        with _dataset_lock:
            now = time.time()
            expired = [key for key, (_, created) in _datasets.items() if now - created > 24 * 3600]
            for key in expired:
                old, _ = _datasets.pop(key)
                old.cleanup()
            if expired:
                _read_frame.cache_clear()
                copilot_engine._load_cached.cache_clear()
            dataset_id = uuid.uuid4().hex
            _datasets[dataset_id] = (workspace, now)
        return dataset_id, result
    except Exception:
        workspace.cleanup()
        raise


class ScoreRequest(BaseModel):
    grain: Literal["station", "junction"] = "junction"
    weights: dict[Literal["V", "S", "L", "P", "T"], float] = Field(default_factory=lambda: dict(C.PCIS_WEIGHTS))


@app.post("/api/score")
def score(request: ScoreRequest):
    if set(request.weights) != set("VSLPT") or any(not 0 <= x <= 1 for x in request.weights.values()):
        raise HTTPException(422, "Supply five weights between 0 and 1")
    name = "station_pcis" if request.grain == "station" else "junction_pcis"
    key = "police_station" if request.grain == "station" else "junction_name"
    ranked, norm = scoring.recompute_pcis(frame(name), request.weights)
    return {"weights": norm, "rows": records(ranked.head(20)[[key, "PCIS_live", "PCIS", "violations", "V", "S", "L", "P", "T"]])}


class PatrolRequest(BaseModel):
    teams: int = Field(default=3, ge=1, le=8)
    shift_minutes: int = Field(default=180, ge=60, le=480)
    dwell_minutes: int = Field(default=15, ge=5, le=60)
    metric: Literal["blindspot_risk", "PCIS"] = "blindspot_risk"
    window: Literal["morning", "evening"] = "evening"


@app.post("/api/patrol-plan")
def patrol_plan(request: PatrolRequest):
    start, end, _ = C.PEAK_WINDOWS[request.window]
    if request.shift_minutes > (end - start) * 60:
        raise HTTPException(422, "Shift exceeds the selected visit window")
    return plan_patrol(frame("station_pcis"), **request.model_dump())


@app.get("/api/backtest")
def backtest(top_k: int = Query(8, ge=1, le=20)):
    station_count = int(metadata()["n_stations"])
    top_k = min(top_k, station_count)
    # Default K ships precomputed; custom K is replayed and cached below.
    if top_k == 8 or _active_dataset.get():
        path = data_dir() / "ranking_backtest.json"
        if path.exists():
            saved = json.loads(path.read_text())
            if saved["top_k"] == top_k:
                return {**saved, "station_count": station_count}
    return {**_backtest_for_k(top_k, str(data_dir())), "station_count": station_count}


@lru_cache(maxsize=6)
def _backtest_for_k(top_k: int, directory: str):
    source = pd.read_parquet(Path(directory) / "violations_clean.parquet")
    return run_backtest(top_k=top_k, source=source)


class CopilotRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@app.get("/api/copilot")
def copilot_info():
    evaluation_path = data_dir() / "copilot_evaluation.json"
    suggestions = list(copilot_engine.SUGGESTIONS)
    if _active_dataset.get():
        junctions = frame("junction_pcis")
        stations = frame("station_pcis")
        if not junctions.empty:
            suggestions[1] = f"How many violations in {junctions.nlargest(1, 'violations').iloc[0]['junction_name']}?"
        if not stations.empty:
            suggestions[4] = f"Show chronic offenders near {stations.nlargest(1, 'violations').iloc[0]['police_station']}"
    return {
        "suggestions": suggestions,
        "data_end": metadata()["date_max"],
        "mode": "AI-assisted intent routing" if (os.getenv("ANTHROPIC_API_KEY") or os.getenv("GOOGLE_API_KEY")) else "deterministic intent routing",
        "evaluation": json.loads(evaluation_path.read_text()) if evaluation_path.exists() else None,
    }


@app.post("/api/copilot")
def copilot(request: CopilotRequest):
    # The existing engine keeps request context in a module-level dict. Serialize
    # calls until that context is made request-local, so simultaneous users cannot
    # affect one another's answers.
    with _copilot_lock:
        token = copilot_engine.set_data_dir(data_dir())
        try:
            result = copilot_engine.answer(request.question.strip(), use_ai=True)
        finally:
            copilot_engine.reset_data_dir(token)
    table = result.get("table")
    if table is not None:
        table = table.copy()
        if "vehicle_number" in table.columns:
            table["vehicle_number"] = [f"Vehicle {i + 1}" for i in range(len(table))]
        columns = list(table.columns)
        rows = records(table)
    else:
        columns, rows = [], []
    return {
        "text": result["text"],
        "columns": columns,
        "rows": rows,
        "engine": result["engine"],
        "plan": result.get("plan"),
        "evidence": evidence(result.get("plan"), metadata()["date_max"]),
    }
