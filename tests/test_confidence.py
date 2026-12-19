"""Unit tests for src/core/confidence.py."""

from __future__ import annotations

from src.core.confidence import compute_confidence


def test_rain_confidence_lower_than_frost():
    c = compute_confidence(
        lead_time_hours=12.0,
        village_report_count=5,
        forecast_timestamp="2026-12-20T12:00:00Z",
        data_source="open-meteo",
    )
    order = {"Low": 0, "Medium": 1, "High": 2}
    assert order[c["rain"]] < order[c["frost"]]


def test_confidence_drops_with_long_lead_and_no_feedback():
    short_cal = compute_confidence(
        lead_time_hours=12.0,
        village_report_count=4,
        forecast_timestamp="2026-12-20T12:00:00Z",
        data_source="open-meteo",
    )
    long_uncal = compute_confidence(
        lead_time_hours=60.0,
        village_report_count=0,
        forecast_timestamp="2026-12-20T12:00:00Z",
        data_source="open-meteo",
    )
    assert short_cal["overall"] in ("Medium", "High")
    assert long_uncal["overall"] == "Low"
