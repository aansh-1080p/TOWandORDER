"""Curated, deterministic Copilot intent and arithmetic checks.

Run with `python -m scripts.evaluate_copilot`. This is a small regression set,
not a broad natural-language benchmark.
"""
from __future__ import annotations

import json

import pandas as pd

from tow_and_order import config as C
from tow_and_order.copilot import engine
from tow_and_order.copilot.provenance import evidence

CASES = [
    ("Show the top 10 illegal parking zones", "top_zones"),
    ("Which is the highest congestion hotspot?", "highest_congestion"),
    ("Where should we deploy this evening?", "where_to_deploy"),
    ("Where should we deploy in the evening blind spot?", "blind_spot_deploy"),
    ("Explain the evening enforcement blind spot", "blind_spot"),
    ("What happens if we increase enforcement by 20%?", "impact_if"),
    ("Show chronic offenders near Shivajinagar", "offenders_near"),
    ("How many violations in KR Market Junction?", "lookup_zone"),
    ("Give me a city overview", "overview"),
    ("Show the 3rd highest impact junction", "rank_at"),
]


def evaluate() -> dict:
    checks = []
    meta = json.loads((C.PROCESSED / "meta.json").read_text())
    junctions = pd.read_parquet(C.PROCESSED / "junction_pcis.parquet")
    for question, expected in CASES:
        reply = engine.answer(question, use_ai=False)
        actual = reply["plan"]["intent"]
        card = evidence(reply["plan"], meta["date_max"])
        checks.append({"question": question, "expected": expected, "actual": actual,
                       "passed": actual == expected and bool(card["artifacts"]) and
                                 card["data_end"] == meta["date_max"]})
    top = engine.answer(CASES[0][0], use_ai=False)["table"].iloc[0]
    expected_top = junctions.nlargest(1, "PCIS").iloc[0]
    numeric_ok = (top["junction_name"] == expected_top["junction_name"] and
                  abs(float(top["PCIS"]) - float(expected_top["PCIS"])) < 1e-9 and
                  int(top["violations"]) == int(expected_top["violations"]))
    result = {"cases": len(checks), "passed": sum(x["passed"] for x in checks),
              "intent_accuracy": round(sum(x["passed"] for x in checks) / len(checks), 3),
              "top_result_matches_artifact": bool(numeric_ok), "details": checks,
              "scope": "Curated deterministic routing and one artifact-value check; not a general AI accuracy estimate."}
    return result


if __name__ == "__main__":
    result = evaluate()
    output = C.PROCESSED / "copilot_evaluation.json"
    output.write_text(json.dumps(result, indent=2))
    print(f"{result['passed']}/{result['cases']} curated intents; artifact check: {result['top_result_matches_artifact']}")
    raise SystemExit(0 if result["passed"] == result["cases"] and result["top_result_matches_artifact"] else 1)
