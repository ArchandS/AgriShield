"""Unit tests for src/core/calibration.py."""

from __future__ import annotations

from src.core.calibration import update_village_calibration
from src.core.config import CalibrationConfig


def test_calibration_requires_min_reports_and_respects_cap():
    cfg = CalibrationConfig(
        min_reports_for_calibration=3,
        cold_nudge_c=-0.5,
        warm_nudge_c=0.3,
        min_offset_c=-1.5,
        max_offset_c=1.0,
    )

    state = None
    # Report 1 & 2: raw_offset updates, but active offset stays 0.0
    state = update_village_calibration(
        state, village="Ooty", predicted_frost_tier="Low", report_event="frost_hit", config=cfg
    )
    assert state["report_count"] == 1
    assert state["offset_c"] == 0.0

    state = update_village_calibration(
        state, village="Ooty", predicted_frost_tier="Low", report_event="frost_hit", config=cfg
    )
    assert state["report_count"] == 2
    assert state["offset_c"] == 0.0

    # Report 3: reaches minimum reports -> active offset becomes -1.5
    state = update_village_calibration(
        state, village="Ooty", predicted_frost_tier="Low", report_event="frost_hit", config=cfg
    )
    assert state["report_count"] == 3
    assert state["offset_c"] == -1.5

    # Report 4: capped at min_offset_c = -1.5
    state = update_village_calibration(
        state, village="Ooty", predicted_frost_tier="Low", report_event="frost_hit", config=cfg
    )
    assert state["offset_c"] == -1.5
