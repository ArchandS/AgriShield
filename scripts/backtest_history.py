"""Backtest the AgriShield frost rule against data/history_ooty.csv.

Prints how many cold nights occurred, how many were flagged (High/Medium),
and an honest summary of misses and limitations.
Run: python scripts/backtest_history.py
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
import sys
from typing import Dict, List

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.core.risk_engine import assess_plot

HISTORY_CSV = ROOT / "data" / "history_ooty.csv"
RULES_JSON = ROOT / "data" / "crop_rules.json"


def main() -> None:
    if not HISTORY_CSV.exists():
        print(f"Missing {HISTORY_CSV}", file=sys.stderr)
        sys.exit(1)

    rules = json.loads(RULES_JSON.read_text(encoding="utf-8"))["rules"]

    # Group hourly archive rows by date
    by_date: Dict[str, List[Dict[str, object]]] = {}
    with HISTORY_CSV.open("r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            date_str = row["time"][:10]
            by_date.setdefault(date_str, []).append(
                {
                    "time": row["time"],
                    "temperature_2m": float(row["temperature_2m"]),
                    "dew_point_2m": float(row["dew_point_2m"]),
                    "cloud_cover": float(row["cloud_cover"]),
                    "wind_speed_10m": float(row["wind_speed_10m"]),
                    "precipitation": float(row["precipitation"]),
                    "precipitation_probability": None,
                }
            )

    # Representative Ooty tomato seedling plot at grid elevation (no lapse offset, cold pocket)
    plot = {
        "plot_id": "BACKTEST_OOTY",
        "farmer_id": "BACKTEST",
        "village": "Ooty",
        "plot_name": "Ooty Reference Cold Pocket",
        "crop": "tomato",
        "stage": "seedling",
        "elevation_m": 2240.0,
        "grid_elevation_m": 2240.0,
        "cold_pocket": True,
        "low_lying": True,
        "slope_deg": 4.0,
    }

    cold_threshold_raw = 7.0  # Proxy for cold night at grid level (~4 C in cold pocket)
    total_nights = 0
    cold_nights_grid = 0
    flagged_high = 0
    flagged_medium = 0
    missed_cold_nights = 0

    for date_str, hours in sorted(by_date.items()):
        night_temps = [
            float(h["temperature_2m"])
            for h in hours
            if int(str(h["time"])[11:13]) <= 8 or int(str(h["time"])[11:13]) >= 18
        ]
        if not night_temps:
            continue
        total_nights += 1
        raw_min = min(night_temps)
        is_cold_grid = raw_min <= cold_threshold_raw
        if is_cold_grid:
            cold_nights_grid += 1

        fc = {
            "source": "open-meteo-archive",
            "fetched_at": f"{date_str}T16:00:00+05:30",
            "lead_time_hours": 10.0,
            "grid_elevation_m": 2240.0,
            "hourly": hours,
        }
        res = assess_plot(plot, fc, rules)
        tier = res["frost"]["tier"]
        if tier == "High":
            flagged_high += 1
        elif tier == "Medium":
            flagged_medium += 1

        if is_cold_grid and tier == "Low":
            missed_cold_nights += 1

    print("=== AgriShield Ooty Historical Backtest (Reanalysis Proxy) ===")
    print(f"Nights evaluated          : {total_nights}")
    print(f"Cold grid nights (<=7.0C) : {cold_nights_grid}")
    print(f"Flagged High frost        : {flagged_high}")
    print(f"Flagged Medium frost      : {flagged_medium}")
    print(f"Cold grid nights missed   : {missed_cold_nights}")
    print(
        "\nHonest note: This backtest uses Open-Meteo reanalysis (grid-scale), "
        "not ground-truth field frost observations. It measures rule behavior "
        "on historical weather inputs, not verified crop-damage accuracy."
    )


if __name__ == "__main__":
    main()
