"""Rebuild every Tow&Order artifact from the raw CSV, in order.

Usage:  python scripts/build_all.py
Requires the raw CSV in the project root (only needed to rebuild; the app ships
with precomputed artifacts and does not need this).
"""
import runpy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

STEPS = [
    "tow_and_order/etl/build_artifacts.py",
    "tow_and_order/models/train_forecast.py",
    "tow_and_order/reports/figures.py",
    "tow_and_order/reports/make_deck.py",
    "tow_and_order/reports/briefing.py",
]

for step in STEPS:
    print(f"\n{'='*60}\n▶ {step}\n{'='*60}")
    runpy.run_path(str(ROOT / step), run_name="__main__")

print("\n✅ All artifacts rebuilt.")
