"""Seed the offline AgriShield demo scenario (Section 10).

- Ensures simulated farmers & plots are loaded into local_state/agrishield.db.
- Pre-caches the fixed Ooty demo forecast (7 C min, clear/calm night, heavy afternoon rain)
  for all simulated plots so the demo runs 100% offline.
- Runs the nightly pipeline in local mode to pre-generate Tamil text and WAV audio.

Run: python scripts/seed_demo.py
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.adapters import get_settings
from src.adapters.forecast_openmeteo import (
    OpenMeteoForecastAdapter,
    build_demo_sample_forecast,
)
from src.adapters.storage_local import LocalStorageAdapter
from src.cli import run_nightly


def main() -> None:
    settings = get_settings("local")
    storage = LocalStorageAdapter(settings.local_data_dir)
    storage.ensure_seeded_from_csv()
    plots = storage.list_plots()

    fc_adapter = OpenMeteoForecastAdapter(settings)
    for plot in plots:
        key = fc_adapter._cache_key(float(plot["lat"]), float(plot["lon"]))
        # Ooty 7 C district min, clear & calm overnight, heavy afternoon rain
        sample = build_demo_sample_forecast(
            min_temp_c=7.0 if plot["village"] == "Ooty" else 9.0,
            grid_elevation_m=float(plot["grid_elevation_m"]),
            afternoon_rain_mm=22.0,
        )
        fc_adapter._write_cache(key, sample)

    alerts = run_nightly(mode="local", offline_only=True)
    p001 = next((a for a in alerts if a["plot_id"] == "P001"), None)
    p002 = next((a for a in alerts if a["plot_id"] == "P002"), None)
    print("\n=== Demo Scenario Summary ===")
    if p001:
        print(
            f"P001 (Ooty Low-Lying Cold Pocket): Frost={p001['frost_tier']} "
            f"({p001['payload']['frost']['adjusted_min_c']} C), Rain={p001['rain_tier']}"
        )
        print(f"  EN: {p001['message_en']}")
        print(f"  TA: {p001['message_ta']}")
        print(f"  Audio: {p001['audio_path']}")
    if p002:
        print(
            f"P002 (Ooty Upper Ridge): Frost={p002['frost_tier']} "
            f"({p002['payload']['frost']['adjusted_min_c']} C), Rain={p002['rain_tier']}"
        )


if __name__ == "__main__":
    main()
