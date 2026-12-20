"""Pure, deterministic plot-level frost and rain risk engine.

No AWS imports are allowed in src/core/.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from src.core.confidence import compute_confidence
from src.core.config import CALIBRATION_CONFIG, FROST_CONFIG, RAIN_CONFIG
from src.core.messages import build_combined_message

GENERIC_FALLBACK_RULE: Dict[str, Any] = {
    "crop": "unknown",
    "stage": "general",
    "frost_threshold_c": 3.0,
    "rain_sensitivity": "high",
    "frost_actions": {
        "high": "Cover tender plants before sunset and avoid evening watering.",
        "medium": "Keep covers ready and check low-lying beds at dusk.",
    },
    "rain_actions": {
        "light": "Delay spraying until foliage dries.",
        "heavy": "Clear field drains and postpone spraying.",
        "extreme": "Move people, livestock and tools to high ground; avoid steep slopes and report to your officer.",
    },
    "source": "GENERIC FALLBACK (unknown crop/stage)",
    "verified": False,
}


def find_crop_rule(
    rules: List[Dict[str, Any]], crop: str, stage: str
) -> Tuple[Dict[str, Any], bool]:
    """Return (matching_rule, is_unknown_crop)."""
    crop_norm = (crop or "").strip().lower()
    stage_norm = (stage or "").strip().lower()

    for rule in rules:
        if (
            rule.get("crop", "").lower() == crop_norm
            and rule.get("stage", "").lower() == stage_norm
        ):
            return rule, False

    # Fallback to same crop, any stage
    for rule in rules:
        if rule.get("crop", "").lower() == crop_norm:
            return rule, False

    return GENERIC_FALLBACK_RULE, True


def _parse_hour(time_str: str) -> Optional[int]:
    try:
        dt = datetime.fromisoformat(time_str.replace("Z", "+00:00"))
        return dt.hour
    except Exception:
        return None


def _is_night_hour(hour: Optional[int]) -> bool:
    if hour is None:
        return True
    return hour >= FROST_CONFIG.night_start_hour or hour <= FROST_CONFIG.night_end_hour


def _compute_cold_pocket_correction(
    *,
    is_cold_pocket: bool,
    cloud_cover_pct: float,
    wind_speed_kmh: float,
    precip_mm: float,
) -> Tuple[float, str]:
    """Apply cold-pocket cooling only on clear, calm, dry nights."""
    if not is_cold_pocket:
        return 0.0, "Not a cold-pocket plot (0.0 C)."

    if precip_mm > FROST_CONFIG.rain_suppress_mm:
        return 0.0, f"Rain ({precip_mm:.1f} mm/h) suppressed cold-pocket cooling (0.0 C)."

    if (
        cloud_cover_pct <= FROST_CONFIG.clear_cloud_max_pct
        and wind_speed_kmh <= FROST_CONFIG.calm_wind_max_kmh
    ):
        return (
            FROST_CONFIG.cold_pocket_offset_c,
            f"Clear ({cloud_cover_pct:.0f}% cloud) & calm ({wind_speed_kmh:.1f} km/h wind): full cold-pocket {FROST_CONFIG.cold_pocket_offset_c:.1f} C.",
        )

    if (
        cloud_cover_pct <= FROST_CONFIG.partial_cloud_max_pct
        and wind_speed_kmh <= FROST_CONFIG.breezy_wind_max_kmh
    ):
        partial = round(FROST_CONFIG.cold_pocket_offset_c * 0.5, 2)
        return (
            partial,
            f"Partly cloudy/breezy ({cloud_cover_pct:.0f}% cloud, {wind_speed_kmh:.1f} km/h wind): half cold-pocket {partial:.1f} C.",
        )

    return (
        0.0,
        f"Cloudy/windy ({cloud_cover_pct:.0f}% cloud, {wind_speed_kmh:.1f} km/h wind): cold-pocket suppressed (0.0 C).",
    )


def _format_rain_timing(hourly: List[Dict[str, Any]]) -> str:
    wet_hours = [h for h in hourly if float(h.get("precipitation", 0.0) or 0.0) >= 0.5]
    if not wet_hours:
        return "next 24h"
    peak = max(wet_hours, key=lambda h: float(h.get("precipitation", 0.0) or 0.0))
    hour = _parse_hour(str(peak.get("time", "")))
    if hour is None:
        return "next 24h"
    if 5 <= hour < 12:
        return "tomorrow morning"
    if 12 <= hour < 17:
        return "tomorrow afternoon"
    if 17 <= hour < 21:
        return "tonight/evening"
    return "overnight"


def assess_plot(
    plot: Dict[str, Any],
    forecast: Optional[Dict[str, Any]],
    rules: List[Dict[str, Any]],
    calibration: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Assess frost and rain risk for a single plot.

    Returns a structured dict with frost, rain, flags, confidence, reasoning,
    message_en, generated_at, and forecast_source.
    """
    generated_at = datetime.now(timezone.utc).isoformat()
    crop = str(plot.get("crop", "unknown"))
    stage = str(plot.get("stage", "general"))
    plot_name = str(plot.get("plot_name") or plot.get("plot_id") or "Plot")
    rule, unknown_crop = find_crop_rule(rules, crop, stage)

    cal = calibration or {}
    report_count = int(cal.get("report_count", 0) or 0)
    raw_cal_offset = float(cal.get("offset_c", 0.0) or 0.0)
    applied_cal = (
        raw_cal_offset
        if report_count >= CALIBRATION_CONFIG.min_reports_for_calibration
        else 0.0
    )

    hourly = (forecast or {}).get("hourly") or []
    forecast_source = str((forecast or {}).get("source") or "unavailable")
    forecast_ts = str((forecast or {}).get("fetched_at") or generated_at)
    lead_time_hours = float((forecast or {}).get("lead_time_hours", 12.0) or 12.0)

    flags: List[str] = []
    if unknown_crop:
        flags.append("unknown_crop")

    if not hourly:
        flags.append("missing_forecast")
        confidence = compute_confidence(
            lead_time_hours=lead_time_hours,
            village_report_count=report_count,
            forecast_timestamp=forecast_ts,
            data_source=forecast_source,
            forecast_missing=True,
            unknown_crop=unknown_crop,
        )
        frost = {
            "tier": "Medium",
            "adjusted_min_c": float(rule["frost_threshold_c"]),
            "threshold_c": float(rule["frost_threshold_c"]),
        }
        rain = {
            "tier": "none",
            "total_24h_mm": 0.0,
            "max_hourly_mm": 0.0,
            "max_prob_pct": 0.0,
            "timing": "unknown",
        }
        reasoning = {
            "frost": {
                "note": "Forecast data missing; conservative Medium frost caution issued.",
                "threshold_used_c": float(rule["frost_threshold_c"]),
                "rule_source": rule.get("source"),
            },
            "rain": {"note": "Forecast data missing."},
        }
        return {
            "plot_id": plot.get("plot_id"),
            "farmer_id": plot.get("farmer_id"),
            "village": plot.get("village"),
            "crop": crop,
            "stage": stage,
            "frost": frost,
            "rain": rain,
            "flags": flags,
            "confidence": confidence,
            "reasoning": reasoning,
            "message_en": (
                f"CAUTION ({plot_name}): Weather forecast unavailable. "
                f"Check {crop} plot at dusk and keep frost covers ready. [Low conf]"
            ),
            "generated_at": generated_at,
            "forecast_source": forecast_source,
        }

    # --- FROST ASSESSMENT ---
    night_hours = [h for h in hourly if _is_night_hour(_parse_hour(str(h.get("time", ""))))]
    if not night_hours:
        night_hours = hourly

    coldest = min(night_hours, key=lambda h: float(h.get("temperature_2m", 99.0)))
    forecast_min_c = float(coldest.get("temperature_2m", 10.0))
    cloud_pct = float(coldest.get("cloud_cover", 50.0) or 0.0)
    wind_kmh = float(coldest.get("wind_speed_10m", 5.0) or 0.0)
    dew_point_c = float(coldest.get("dew_point_2m", forecast_min_c - 2.0) or 0.0)
    night_precip = float(coldest.get("precipitation", 0.0) or 0.0)

    plot_elev = float(plot.get("elevation_m", 2000.0))
    grid_elev = float(
        (forecast or {}).get("grid_elevation_m")
        or plot.get("grid_elevation_m")
        or plot_elev
    )
    elev_diff_m = plot_elev - grid_elev
    elev_corr_c = round(
        -(elev_diff_m / 1000.0) * FROST_CONFIG.lapse_rate_c_per_1000m, 2
    )

    cold_pocket_corr_c, cloud_wind_effect = _compute_cold_pocket_correction(
        is_cold_pocket=bool(plot.get("cold_pocket", False)),
        cloud_cover_pct=cloud_pct,
        wind_speed_kmh=wind_kmh,
        precip_mm=night_precip,
    )

    adjusted_min_c = round(
        forecast_min_c + elev_corr_c + cold_pocket_corr_c + applied_cal, 2
    )
    frost_threshold_c = float(rule["frost_threshold_c"])
    humidity_pct = float(coldest.get("relative_humidity_2m", 75.0) or 75.0)

    if adjusted_min_c <= frost_threshold_c:
        frost_tier = "High"
    elif adjusted_min_c <= frost_threshold_c + FROST_CONFIG.medium_margin_c:
        frost_tier = "Medium"
    else:
        frost_tier = "Low"

    # Transparent 0-100 frost risk score (heuristic, NOT a calibrated probability)
    temp_margin = frost_threshold_c - adjusted_min_c
    base_score = 45.0 + temp_margin * 14.0
    if humidity_pct >= 85.0:
        base_score += 8.0
    if wind_kmh <= FROST_CONFIG.calm_wind_max_kmh:
        base_score += 7.0
    if bool(plot.get("cold_pocket", False)) and cold_pocket_corr_c < 0:
        base_score += 10.0
    risk_score = int(max(5, min(98, round(base_score))))

    if risk_score >= 80 or adjusted_min_c <= frost_threshold_c - 1.5:
        risk_category = "CRITICAL"
    elif risk_score >= 60 or frost_tier == "High":
        risk_category = "HIGH"
    elif risk_score >= 35 or frost_tier == "Medium":
        risk_category = "MODERATE"
    else:
        risk_category = "LOW"

    contributing_factors = [
        {
            "factor": "Forecast minimum temperature",
            "value": f"{forecast_min_c:.1f}°C (adjusted {adjusted_min_c:.1f}°C)",
            "impact": "increases" if adjusted_min_c <= frost_threshold_c + 2.0 else "neutral",
            "detail": f"Elevation offset {elev_corr_c:+.2f}°C from {plot_elev:.0f}m vs {grid_elev:.0f}m grid.",
        },
        {
            "factor": "Relative humidity",
            "value": f"{humidity_pct:.0f}%",
            "impact": "increases" if humidity_pct >= 80 else "neutral",
            "detail": "High overnight humidity near dew point increases frost/dew deposition risk."
            if humidity_pct >= 80
            else "Moderate humidity reduces heavy frost formation.",
        },
        {
            "factor": "Wind speed & cloud cover",
            "value": f"{wind_kmh:.1f} km/h, {cloud_pct:.0f}% cloud",
            "impact": "increases"
            if (wind_kmh <= FROST_CONFIG.calm_wind_max_kmh and cloud_pct <= FROST_CONFIG.clear_cloud_max_pct)
            else "decreases",
            "detail": cloud_wind_effect,
        },
        {
            "factor": "Crop & growth stage",
            "value": f"{crop} ({stage})",
            "impact": "increases" if adjusted_min_c <= frost_threshold_c else "neutral",
            "detail": f"Placeholder threshold {frost_threshold_c:.1f}°C ({rule.get('source', 'unverified')}).",
        },
    ]

    frost = {
        "tier": frost_tier,
        "risk_category": risk_category,
        "risk_score": risk_score,
        "adjusted_min_c": adjusted_min_c,
        "threshold_c": frost_threshold_c,
        "humidity_pct": humidity_pct,
        "wind_speed_kmh": wind_kmh,
        "cloud_cover_pct": cloud_pct,
        "contributing_factors": contributing_factors,
    }

    # --- RAIN ASSESSMENT ---
    window_24h = hourly[:24]
    total_24h_mm = round(
        sum(float(h.get("precipitation", 0.0) or 0.0) for h in window_24h), 1
    )
    max_hourly_mm = round(
        max(float(h.get("precipitation", 0.0) or 0.0) for h in window_24h), 1
    )
    probs = [
        float(h.get("precipitation_probability", 0.0) or 0.0)
        for h in window_24h
        if h.get("precipitation_probability") is not None
    ]
    max_prob_pct = round(max(probs), 0) if probs else 100.0

    if (
        total_24h_mm >= RAIN_CONFIG.extreme_min_mm
        or max_hourly_mm >= RAIN_CONFIG.extreme_hourly_mm
    ):
        rain_tier = "extreme"
    elif (
        total_24h_mm >= RAIN_CONFIG.heavy_min_mm
        or max_hourly_mm >= RAIN_CONFIG.heavy_hourly_mm
    ):
        rain_tier = "heavy"
    elif (
        total_24h_mm >= RAIN_CONFIG.light_min_mm
        and max_prob_pct >= RAIN_CONFIG.min_actionable_prob_pct
    ):
        rain_tier = "light"
    else:
        rain_tier = "none"

    slope_deg = float(plot.get("slope_deg", 0.0) or 0.0)
    is_low_lying = bool(plot.get("low_lying", False))
    if is_low_lying and rain_tier in ("heavy", "extreme"):
        flags.append("waterlogging")
    if slope_deg >= RAIN_CONFIG.steep_slope_deg and rain_tier in ("heavy", "extreme"):
        flags.append("erosion_landslide_caution")
    if rain_tier == "extreme":
        flags.append("extreme_safety_alert")

    rain = {
        "tier": rain_tier,
        "total_24h_mm": total_24h_mm,
        "max_hourly_mm": max_hourly_mm,
        "max_prob_pct": max_prob_pct,
        "timing": _format_rain_timing(window_24h),
    }

    confidence = compute_confidence(
        lead_time_hours=lead_time_hours,
        village_report_count=report_count,
        forecast_timestamp=forecast_ts,
        data_source=forecast_source,
        forecast_missing=False,
        unknown_crop=unknown_crop,
    )

    reasoning = {
        "frost": {
            "forecast_min_c": forecast_min_c,
            "min_temp_time": coldest.get("time"),
            "plot_elevation_m": plot_elev,
            "grid_elevation_m": grid_elev,
            "elevation_correction_c": elev_corr_c,
            "cold_pocket_correction_c": cold_pocket_corr_c,
            "cloud_wind_effect": cloud_wind_effect,
            "dew_point_c": dew_point_c,
            "village_calibration_c": applied_cal,
            "adjusted_min_c": adjusted_min_c,
            "threshold_used_c": frost_threshold_c,
            "rule_source": rule.get("source"),
            "rule_verified": bool(rule.get("verified", False)),
        },
        "rain": {
            "total_24h_mm": total_24h_mm,
            "max_hourly_mm": max_hourly_mm,
            "max_prob_pct": max_prob_pct,
            "slope_deg": slope_deg,
            "low_lying": is_low_lying,
            "crop_rain_sensitivity": rule.get("rain_sensitivity"),
            "imd_thresholds_note": "Placeholder thresholds; verify against IMD definitions.",
        },
    }

    message_en = build_combined_message(
        plot_name=plot_name,
        crop=crop,
        frost=frost,
        rain=rain,
        flags=flags,
        confidence=confidence,
        rule=rule,
    )

    return {
        "plot_id": plot.get("plot_id"),
        "farmer_id": plot.get("farmer_id"),
        "village": plot.get("village"),
        "crop": crop,
        "stage": stage,
        "frost": frost,
        "rain": rain,
        "flags": flags,
        "confidence": confidence,
        "reasoning": reasoning,
        "message_en": message_en,
        "generated_at": generated_at,
        "forecast_source": forecast_source,
    }
