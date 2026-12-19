"""Open-Meteo forecast adapter with local/S3 caching, retry, and offline fallback."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any, Dict, Optional

import requests

from src.adapters import RuntimeSettings, get_boto3_session

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
HOURLY_FIELDS = [
    "temperature_2m",
    "dew_point_2m",
    "relative_humidity_2m",
    "wind_speed_10m",
    "cloud_cover",
    "precipitation",
    "precipitation_probability",
]


def build_demo_sample_forecast(
    *,
    min_temp_c: float = 7.0,
    grid_elevation_m: float = 2160.0,
    afternoon_rain_mm: float = 22.0,
) -> Dict[str, Any]:
    """Deterministic offline sample forecast matching the Section 10 Ooty demo."""
    now_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    hourly = []
    for hr in range(24):
        if hr in (3, 4, 5):
            temp = min_temp_c
        elif hr < 8 or hr >= 19:
            temp = min_temp_c + 3.0
        else:
            temp = min_temp_c + 8.0

        # Clear & calm overnight, heavy rain tomorrow afternoon (14:00-16:00)
        precip = 0.0
        prob = 10.0
        if hr in (14, 15, 16):
            precip = round(afternoon_rain_mm, 1)
            prob = 85.0

        hourly.append(
            {
                "time": f"{now_date}T{hr:02d}:00",
                "temperature_2m": temp,
                "dew_point_2m": temp - 1.5,
                "relative_humidity_2m": 82.0 if hr < 7 else 68.0,
                "wind_speed_10m": 2.5 if (hr <= 6 or hr >= 18) else 9.0,
                "cloud_cover": 10.0 if (hr <= 6 or hr >= 18) else 75.0,
                "precipitation": precip,
                "precipitation_probability": prob,
            }
        )

    return {
        "source": "cached-demo-sample (offline)",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "lead_time_hours": 10.0,
        "grid_elevation_m": grid_elevation_m,
        "hourly": hourly,
    }


class OpenMeteoForecastAdapter:
    """Fetches hourly forecasts from Open-Meteo with caching & offline fallback."""

    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings
        self.cache_dir = Path(settings.local_data_dir) / "forecast_cache"
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    def _cache_key(self, lat: float, lon: float) -> str:
        day = datetime.now(timezone.utc).strftime("%Y%m%d")
        return f"fc_{lat:.2f}_{lon:.2f}_{day}.json"

    def _read_cache(self, key: str) -> Optional[Dict[str, Any]]:
        local_file = self.cache_dir / key
        if local_file.exists():
            return json.loads(local_file.read_text(encoding="utf-8"))

        if self.settings.mode == "aws" and not self.settings.dry_run:
            try:
                s3 = get_boto3_session(self.settings).client("s3")
                obj = s3.get_object(
                    Bucket=self.settings.s3_bucket, Key=f"forecasts/{key}"
                )
                data = json.loads(obj["Body"].read().decode("utf-8"))
                local_file.write_text(json.dumps(data), encoding="utf-8")
                return data
            except Exception:
                return None
        return None

    def _write_cache(self, key: str, data: Dict[str, Any]) -> None:
        local_file = self.cache_dir / key
        local_file.write_text(json.dumps(data), encoding="utf-8")
        if self.settings.mode == "aws" and not self.settings.dry_run:
            try:
                s3 = get_boto3_session(self.settings).client("s3")
                s3.put_object(
                    Bucket=self.settings.s3_bucket,
                    Key=f"forecasts/{key}",
                    Body=json.dumps(data).encode("utf-8"),
                    ContentType="application/json",
                )
            except Exception:
                pass

    def get_forecast(
        self, lat: float, lon: float, *, offline_only: bool = False
    ) -> Dict[str, Any]:
        key = self._cache_key(lat, lon)
        cached = self._read_cache(key)
        if cached:
            return cached

        if offline_only:
            return build_demo_sample_forecast()

        params = {
            "latitude": lat,
            "longitude": lon,
            "hourly": ",".join(HOURLY_FIELDS),
            "forecast_days": 2,
            "timezone": "Asia/Kolkata",
        }
        last_err: Optional[Exception] = None
        for attempt in range(2):
            try:
                resp = requests.get(FORECAST_URL, params=params, timeout=12)
                resp.raise_for_status()
                raw = resp.json()
                h = raw["hourly"]
                keys = list(h.keys())
                hourly = [
                    dict(zip(keys, vals)) for vals in zip(*(h[k] for k in keys))
                ]
                result = {
                    "source": "open-meteo-forecast",
                    "fetched_at": datetime.now(timezone.utc).isoformat(),
                    "lead_time_hours": 10.0,
                    "grid_elevation_m": float(raw.get("elevation", 2000.0)),
                    "hourly": hourly,
                }
                self._write_cache(key, result)
                return result
            except Exception as exc:
                last_err = exc
                time.sleep(0.5 * (attempt + 1))

        # Fallback to demo sample if network/API fails
        fallback = build_demo_sample_forecast()
        fallback["source"] = f"fallback-sample (open-meteo error: {last_err})"
        return fallback
