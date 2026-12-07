"""Budgeted patrol routing with explicit shift and travel assumptions.

The greedy insertion heuristic is intentionally described as a heuristic. Road
time is estimated from great-circle distance, not from a road graph or live API.
"""
from __future__ import annotations

from math import asin, cos, log1p, radians, sin, sqrt

import pandas as pd

from tow_and_order import config as C

DEPOT = {"name": "Central Bengaluru (assumed depot)", "lat": 12.9716, "lon": 77.5946}
SPEED_KMH = 18.0
CIRCUITY = 1.4
COLORS = ["#ba4d32", "#315f4d", "#a47636", "#66794e", "#8b6177", "#856a49", "#557685", "#a35d55"]


def travel_minutes(a: dict, b: dict) -> float:
    """Approximate road travel from great-circle distance at a fixed speed."""
    lat1, lon1, lat2, lon2 = map(radians, (a["lat"], a["lon"], b["lat"], b["lon"]))
    arc = 2 * asin(sqrt(sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2))
    return 6371 * arc * CIRCUITY / SPEED_KMH * 60


def route_minutes(route: list[int], places: list[dict], dwell: int) -> float:
    points = [DEPOT] + [places[i] for i in route] + [DEPOT]
    return sum(travel_minutes(a, b) for a, b in zip(points, points[1:])) + dwell * len(route)


def _serialize_routes(routes: list[list[int]], places: list[dict], dwell: int, start_hour: int) -> list[dict]:
    out = []
    for team, route in enumerate(routes):
        elapsed = 0.0
        previous = DEPOT
        stops = []
        for index in route:
            place = places[index]
            elapsed += travel_minutes(previous, place)
            clock = round(start_hour * 60 + elapsed)
            stops.append({"name": place["name"], "lat": place["lat"], "lon": place["lon"],
                          "arrival": f"{clock // 60:02d}:{clock % 60:02d}",
                          "score": round(place["score"], 1), "reward": round(place["reward"], 1)})
            elapsed += dwell
            previous = place
        path = ([[DEPOT["lon"], DEPOT["lat"]]] +
                [[s["lon"], s["lat"]] for s in stops] +
                [[DEPOT["lon"], DEPOT["lat"]]]) if stops else []
        out.append({"team": team + 1, "color": COLORS[team], "stops": stops,
                    "minutes": round(route_minutes(route, places, dwell), 1),
                    "path": path})
    return out


def plan(stations: pd.DataFrame, teams: int = 3, shift_minutes: int = 180,
         dwell_minutes: int = 15, metric: str = "blindspot_risk",
         window: str = "evening", candidate_limit: int = 30) -> dict:
    """Compare rank-order dispatch with budgeted prize-per-minute insertion.

    Both strategies use the same candidates and feasibility constraints. A team
    starts and finishes at the assumed depot within the shift. Each stop earns
    reward once, so itineraries cannot double-count coverage.
    """
    if not (1 <= teams <= 8 and 60 <= shift_minutes <= 480 and 5 <= dwell_minutes <= 60):
        raise ValueError("Teams, shift, or visit duration outside supported range")
    if metric not in {"blindspot_risk", "PCIS"}:
        raise ValueError("Unknown ranking metric")
    if window not in C.PEAK_WINDOWS:
        raise ValueError("Unknown visit window")
    start_hour, end_hour, _ = C.PEAK_WINDOWS[window]
    if shift_minutes > (end_hour - start_hour) * 60:
        raise ValueError("Shift must fit within the selected visit window")
    df = stations.dropna(subset=["lat", "lon", "police_station", metric]).copy()
    df = df[(df["lat"].between(12.6, 13.4)) & (df["lon"].between(77.2, 78.0))]
    df["reward"] = df[metric].clip(lower=0) * df["violations"].clip(lower=0).map(log1p)
    df = df.nlargest(candidate_limit, "reward")
    places = [{"name": str(r.police_station), "lat": float(r.lat), "lon": float(r.lon),
               "score": float(getattr(r, metric)), "reward": float(r.reward)}
              for r in df.itertuples()]
    baseline = [[] for _ in range(teams)]
    for index in range(len(places)):
        feasible = [(route_minutes(route + [index], places, dwell_minutes), team)
                    for team, route in enumerate(baseline)
                    if route_minutes(route + [index], places, dwell_minutes) <= shift_minutes]
        if feasible:
            _, team = min(feasible)
            baseline[team].append(index)

    optimized = [route.copy() for route in baseline]

    def shorten(route: list[int]) -> list[int]:
        """2-opt route order, retaining the same stops and reward."""
        route = route.copy()
        improved = True
        while improved:
            improved = False
            old_time = route_minutes(route, places, dwell_minutes)
            for i in range(len(route)):
                for j in range(i + 1, len(route)):
                    candidate = route[:i] + list(reversed(route[i:j + 1])) + route[j + 1:]
                    new_time = route_minutes(candidate, places, dwell_minutes)
                    if new_time + 0.01 < old_time:
                        route, old_time, improved = candidate, new_time, True
        return route

    optimized = [shorten(route) for route in optimized]
    # Improve the feasible rank-order plan by inserting additional stops and
    # exchanging lower-reward stops for higher-reward unvisited ones.
    for _ in range(40):
        chosen = {i for route in optimized for i in route}
        unvisited = set(range(len(places))) - chosen
        best = None
        for incoming in unvisited:
            for team, route in enumerate(optimized):
                for position in range(len(route) + 1):
                    candidate = shorten(route[:position] + [incoming] + route[position:])
                    duration = route_minutes(candidate, places, dwell_minutes)
                    if duration <= shift_minutes:
                        key = (places[incoming]["reward"], -duration)
                        if best is None or key > best[0]:
                            best = (key, team, candidate)
                for outgoing in route:
                    if places[incoming]["reward"] <= places[outgoing]["reward"]:
                        continue
                    candidate = shorten([incoming if x == outgoing else x for x in route])
                    duration = route_minutes(candidate, places, dwell_minutes)
                    if duration <= shift_minutes:
                        key = (places[incoming]["reward"] - places[outgoing]["reward"], -duration)
                        if best is None or key > best[0]:
                            best = (key, team, candidate)
        if best is None:
            break
        _, team, candidate = best
        optimized[team] = candidate

    def summary(routes: list[list[int]]) -> dict:
        chosen = {i for route in routes for i in route}
        total = sum(p["reward"] for p in places)
        covered = sum(places[i]["reward"] for i in chosen)
        return {"coverage_pct": round(100 * covered / total, 1) if total else 0,
                "covered_reward": round(covered, 1), "stops": len(chosen),
                "travel_and_visit_minutes": round(sum(route_minutes(r, places, dwell_minutes) for r in routes), 1)}

    opt_summary, base_summary = summary(optimized), summary(baseline)
    return {"metric": metric, "teams": teams, "shift_minutes": shift_minutes,
            "dwell_minutes": dwell_minutes, "window": window,
            "start_hour": start_hour, "end_hour": end_hour,
            "speed_kmh": SPEED_KMH, "circuity": CIRCUITY, "depot": DEPOT,
            "candidates": len(places), "optimized": opt_summary, "baseline": base_summary,
            "gain_pct_points": round(opt_summary["coverage_pct"] - base_summary["coverage_pct"], 1),
            "routes": _serialize_routes(optimized, places, dwell_minutes, start_hour),
            "travel_model": "Great-circle distance × 1.4 at 18 km/h; no road graph or live traffic."}
