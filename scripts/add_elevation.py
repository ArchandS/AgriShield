"""Enrich simulated farmer plots with Open-Meteo elevation data.

Falls back gracefully if offline or if --offline is passed.
Run: python scripts/add_elevation.py [--offline]
"""

from __future__ import annotations

import argparse
import csv
from pathlib import Path
import sys
from typing import Dict, List

import requests

ROOT = Path(__file__).resolve().parent.parent
CSV_PATH = ROOT / "data" / "farmers_simulated.csv"
ELEVATION_URL = "https://api.open-meteo.com/v1/elevation"


def fetch_elevation(lat: float, lon: float, timeout: int = 10) -> float:
    resp = requests.get(
        ELEVATION_URL,
        params={"latitude": lat, "longitude": lon},
        timeout=timeout,
    )
    resp.raise_for_status()
    data = resp.json()
    return float(data["elevation"][0])


def main() -> None:
    parser = argparse.ArgumentParser(description="Update plot elevations from Open-Meteo")
    parser.add_argument("--offline", action="store_true", help="Skip network calls")
    args = parser.parse_args()

    if not CSV_PATH.exists():
        print(f"Missing {CSV_PATH}. Run scripts/make_farmers.py first.", file=sys.stderr)
        sys.exit(1)

    with CSV_PATH.open("r", newline="", encoding="utf-8") as f:
        rows: List[Dict[str, str]] = list(csv.DictReader(f))
        fieldnames = list(rows[0].keys()) if rows else []

    if args.offline:
        print(f"Offline mode: kept existing elevations for {len(rows)} plots.")
        return

    updated = 0
    for row in rows:
        try:
            elev = fetch_elevation(float(row["lat"]), float(row["lon"]))
            row["elevation_m"] = f"{elev:.1f}"
            updated += 1
        except Exception as exc:
            print(f"Warning: could not fetch elevation for {row['plot_id']}: {exc}")

    with CSV_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Updated elevations for {updated}/{len(rows)} plots in {CSV_PATH}")


if __name__ == "__main__":
    main()
