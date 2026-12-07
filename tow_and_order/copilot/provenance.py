"""Server-controlled evidence cards for Copilot intents."""
from __future__ import annotations

from tow_and_order import config as C

SOURCES = {
    "top_zones": ("junction_pcis.parquet", "PCIS ranks places by a weighted, relative impact proxy.", "/prioritize"),
    "rank_at": ("junction_pcis.parquet", "PCIS ranks places by a weighted, relative impact proxy.", "/prioritize"),
    "highest_congestion": ("junction_pcis.parquet", "Highest PCIS means highest estimated parking impact, not measured congestion.", "/prioritize"),
    "where_to_deploy": ("station_pcis.parquet", "Stations are ranked by historical PCIS; patrol units follow a score-based rule.", "/prioritize"),
    "blind_spot_deploy": ("station_pcis.parquet, enforcement_exposure.parquet", "Blind-spot risk combines inverse-exposure ticket weighting with an assumed congestion prior.", "/prioritize"),
    "blind_spot": ("enforcement_exposure.parquet, station_pcis.parquet", "Active ticket-writing devices proxy for exposure; evening congestion is a synthetic prior.", "/prioritize"),
    "offenders_near": ("offenders.parquet", "Counts use anonymized vehicle records. Identifiers are masked in this web view.", "/copilot"),
    "impact_if": ("station_pcis.parquet", "Ticket reduction uses an assumed deterrence elasticity, not a causal estimate.", "/simulator"),
    "lookup_zone": ("junction_pcis.parquet, station_pcis.parquet", "A named place is matched to saved historical aggregates.", "/explore"),
    "overview": ("meta.json, station_pcis.parquet", "City summary aggregates the saved historical records.", "/"),
}


def evidence(plan: dict | None, data_end: str) -> dict:
    intent = (plan or {}).get("intent", "top_zones")
    source, definition, link = SOURCES.get(intent, SOURCES["top_zones"])
    params = (plan or {}).get("params") or {}
    if intent in {"top_zones", "rank_at"}:
        source = {"station": "station_pcis.parquet", "zone": "zones.parquet"}.get(
            params.get("grain"), "junction_pcis.parquet")
    return {"artifacts": source.split(", "), "data_end": data_end,
            "definition": definition, "filters": params, "explore_path": link,
            "limitations": "Historical ticket records reflect enforcement presence. PCIS and blind-spot scores are proxies, not measured traffic delay.",
            "policy_weights": C.PCIS_WEIGHTS if intent in {"top_zones", "rank_at", "highest_congestion", "where_to_deploy", "lookup_zone"} else None}
