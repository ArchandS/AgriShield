"""Unit tests for src/core/risk_engine.py."""

from __future__ import annotations

import json
from pathlib import Path

from src.core.risk_engine import assess_plot

RULES = json.loads(
    (Path(__file__).resolve().parent.parent / "data" / "crop_rules.json").read_text(
        encoding="utf-8"
    )
)["rules"]


def _make_forecast(
    *,
    min_temp_c: float = 7.0,
    cloud_cover: float = 10.0,
    wind_speed: float = 3.0,
    grid_elev: float = 2160.0,
    precip_hourly: float = 0.0,
    prob: float = 20.0,
    rain_hour: int = 14,
) -> dict:
    hourly = []
    for hr in range(24):
        temp = min_temp_c if hr == 4 else min_temp_c + 6.0
        precip = precip_hourly if hr == rain_hour else 0.0
        hourly.append(
            {
                "time": f"2026-12-20T{hr:02d}:00",
                "temperature_2m": temp,
                "dew_point_2m": temp - 1.5,
                "cloud_cover": cloud_cover,
                "wind_speed_10m": wind_speed,
                "precipitation": precip,
                "precipitation_probability": prob if precip > 0 else 10.0,
            }
        )
    return {
        "source": "open-meteo-test",
        "fetched_at": "2026-12-20T12:00:00+05:30",
        "lead_time_hours": 12.0,
        "grid_elevation_m": grid_elev,
        "hourly": hourly,
    }


def test_clear_cold_calm_low_lying_high_frost():
    plot = {
        "plot_id": "P001",
        "farmer_id": "F001",
        "village": "Ooty",
        "plot_name": "Valley Bottom Nursery",
        "crop": "tomato",
        "stage": "seedling",
        "elevation_m": 2470.0,
        "grid_elevation_m": 2160.0,
        "cold_pocket": True,
        "low_lying": True,
        "slope_deg": 4.0,
    }
    fc = _make_forecast(min_temp_c=7.0, cloud_cover=10.0, wind_speed=3.0)
    res = assess_plot(plot, fc, RULES)

    assert res["frost"]["tier"] == "High"
    # 7.0 - 2.015 (lapse) - 3.0 (cold pocket) ~= 1.98 C
    assert res["frost"]["adjusted_min_c"] <= 2.5
    assert res["reasoning"]["frost"]["cold_pocket_correction_c"] == -3.0
    assert res["reasoning"]["frost"]["threshold_used_c"] == 4.0


def test_cloudy_night_lowers_frost_risk():
    plot = {
        "plot_id": "P001",
        "farmer_id": "F001",
        "village": "Ooty",
        "crop": "tomato",
        "stage": "seedling",
        "elevation_m": 2470.0,
        "grid_elevation_m": 2160.0,
        "cold_pocket": True,
        "low_lying": True,
        "slope_deg": 4.0,
    }
    fc = _make_forecast(min_temp_c=7.0, cloud_cover=90.0, wind_speed=3.0)
    res = assess_plot(plot, fc, RULES)

    assert res["reasoning"]["frost"]["cold_pocket_correction_c"] == 0.0
    assert res["frost"]["tier"] == "Medium"  # ~4.98 C vs 4.0 threshold -> Medium


def test_windy_night_suppresses_cold_pocket():
    plot = {
        "plot_id": "P001",
        "farmer_id": "F001",
        "village": "Ooty",
        "crop": "tomato",
        "stage": "seedling",
        "elevation_m": 2470.0,
        "grid_elevation_m": 2160.0,
        "cold_pocket": True,
        "low_lying": False,
        "slope_deg": 4.0,
    }
    fc = _make_forecast(min_temp_c=7.0, cloud_cover=10.0, wind_speed=24.0)
    res = assess_plot(plot, fc, RULES)

    assert res["reasoning"]["frost"]["cold_pocket_correction_c"] == 0.0
    assert "Cloudy/windy" in res["reasoning"]["frost"]["cloud_wind_effect"]


def test_steep_slope_heavy_rain():
    plot = {
        "plot_id": "P004",
        "farmer_id": "F003",
        "village": "Coonoor",
        "crop": "tea",
        "stage": "vegetative",
        "elevation_m": 1890.0,
        "grid_elevation_m": 1820.0,
        "cold_pocket": False,
        "low_lying": False,
        "slope_deg": 22.0,
    }
    # 20 mm in 1 hour triggers heavy hourly (>=15mm)
    fc = _make_forecast(min_temp_c=12.0, precip_hourly=20.0, prob=85.0, rain_hour=15)
    res = assess_plot(plot, fc, RULES)

    assert res["rain"]["tier"] == "heavy"
    assert "erosion_landslide_caution" in res["flags"]
    assert "RAIN HEAVY" in res["message_en"]


def test_extreme_rain_safety_first_message():
    plot = {
        "plot_id": "P010",
        "farmer_id": "F009",
        "village": "Valparai",
        "plot_name": "Sholayar Steep Estate",
        "crop": "tea",
        "stage": "vegetative",
        "elevation_m": 1240.0,
        "grid_elevation_m": 1190.0,
        "cold_pocket": False,
        "low_lying": False,
        "slope_deg": 28.0,
    }
    fc = _make_forecast(min_temp_c=14.0, precip_hourly=40.0, prob=95.0, rain_hour=14)
    res = assess_plot(plot, fc, RULES)

    assert res["rain"]["tier"] == "extreme"
    assert "extreme_safety_alert" in res["flags"]
    assert "SAFETY ALERT" in res["message_en"]
    assert "high ground" in res["message_en"].lower()


def test_missing_forecast_fallback():
    plot = {
        "plot_id": "P001",
        "farmer_id": "F001",
        "village": "Ooty",
        "crop": "tomato",
        "stage": "seedling",
        "elevation_m": 2200.0,
    }
    res = assess_plot(plot, None, RULES)

    assert "missing_forecast" in res["flags"]
    assert res["confidence"]["overall"] == "Low"
    assert "unavailable" in res["message_en"].lower()


def test_unknown_crop_fallback():
    plot = {
        "plot_id": "P999",
        "farmer_id": "F999",
        "village": "Ooty",
        "crop": "avocado",
        "stage": "sapling",
        "elevation_m": 2200.0,
        "grid_elevation_m": 2160.0,
        "cold_pocket": False,
    }
    fc = _make_forecast(min_temp_c=6.0)
    res = assess_plot(plot, fc, RULES)

    assert "unknown_crop" in res["flags"]
    assert res["confidence"]["overall"] == "Low"
    assert "GENERIC FALLBACK" in res["reasoning"]["frost"]["rule_source"]


def test_farmer_with_two_plots_different_risk():
    fc = _make_forecast(min_temp_c=7.0, cloud_cover=10.0, wind_speed=2.0)
    low_plot = {
        "plot_id": "P001",
        "farmer_id": "F001",
        "village": "Ooty",
        "plot_name": "Valley Bottom Nursery",
        "crop": "tomato",
        "stage": "seedling",
        "elevation_m": 2470.0,
        "grid_elevation_m": 2160.0,
        "cold_pocket": True,
        "low_lying": True,
        "slope_deg": 4.0,
    }
    upper_plot = {
        "plot_id": "P002",
        "farmer_id": "F001",
        "village": "Ooty",
        "plot_name": "Upper Ridge Plot",
        "crop": "tomato",
        "stage": "seedling",
        "elevation_m": 2080.0,
        "grid_elevation_m": 2160.0,
        "cold_pocket": False,
        "low_lying": False,
        "slope_deg": 10.0,
    }
    r1 = assess_plot(low_plot, fc, RULES)
    r2 = assess_plot(upper_plot, fc, RULES)

    assert r1["farmer_id"] == r2["farmer_id"] == "F001"
    assert r1["frost"]["tier"] == "High"
    assert r2["frost"]["tier"] == "Low"
