"""Village-level feedback calibration logic.

No AWS imports allowed in src/core/.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional

from src.core.config import CALIBRATION_CONFIG, CalibrationConfig


def _clamp(value: float, min_val: float, max_val: float) -> float:
    return max(min_val, min(max_val, value))


def update_village_calibration(
    current_state: Optional[Dict[str, Any]],
    *,
    village: str,
    predicted_frost_tier: str,
    report_event: str,
    config: CalibrationConfig = CALIBRATION_CONFIG,
) -> Dict[str, Any]:
    """Update village calibration offset based on a farmer report vs prediction.

    - If frost_hit was reported when predicted Low -> nudge colder (negative).
    - If no_damage was reported when predicted High -> nudge warmer (positive).
    - Total offset is capped within [config.min_offset_c, config.max_offset_c].
    - Active offset remains 0.0 until report_count >= config.min_reports_for_calibration.
    """
    state = dict(current_state or {})
    report_count = int(state.get("report_count", 0) or 0) + 1
    raw_offset = float(state.get("raw_offset_c", 0.0) or 0.0)

    pred_norm = (predicted_frost_tier or "").strip().lower()
    event_norm = (report_event or "").strip().lower()

    delta = 0.0
    if event_norm == "frost_hit" and pred_norm == "low":
        delta = config.cold_nudge_c
    elif event_norm == "no_damage" and pred_norm == "high":
        delta = config.warm_nudge_c

    new_raw = round(_clamp(raw_offset + delta, config.min_offset_c, config.max_offset_c), 2)
    active_offset = (
        new_raw if report_count >= config.min_reports_for_calibration else 0.0
    )

    return {
        "village": village,
        "report_count": report_count,
        "raw_offset_c": new_raw,
        "offset_c": active_offset,
        "last_delta_c": delta,
        "last_event": event_norm,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
