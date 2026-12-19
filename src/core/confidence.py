"""Confidence scoring for AgriShield frost and rain predictions.

No AWS imports allowed in src/core/.
"""

from __future__ import annotations

from typing import Any, Dict, List


def _score_to_label(score: int) -> str:
    if score >= 70:
        return "High"
    if score >= 45:
        return "Medium"
    return "Low"


def compute_confidence(
    *,
    lead_time_hours: float,
    village_report_count: int,
    forecast_timestamp: str,
    data_source: str,
    forecast_missing: bool = False,
    unknown_crop: bool = False,
) -> Dict[str, Any]:
    """Compute transparent Low/Medium/High confidence for frost and rain.

    Rules:
    - Rain confidence is always lower than frost confidence.
    - Confidence drops as lead time increases.
    - Confidence drops for villages with no feedback (report_count == 0).
    - Missing forecast or unknown crop forces Low confidence.
    """
    reasons: List[str] = []

    if forecast_missing:
        return {
            "overall": "Low",
            "frost": "Low",
            "rain": "Low",
            "lead_time_hours": round(lead_time_hours, 1),
            "forecast_timestamp": forecast_timestamp,
            "data_source": data_source,
            "village_report_count": village_report_count,
            "reasons": ["Forecast data missing or fallback used."],
        }

    frost_score = 80
    # Rain starts 15 points lower than frost because convective hill rain is harder to localize
    rain_score = 65

    if lead_time_hours > 48:
        frost_score -= 30
        rain_score -= 30
        reasons.append("Long lead time (>48h) reduces forecast confidence.")
    elif lead_time_hours > 24:
        frost_score -= 15
        rain_score -= 15
        reasons.append("Moderate lead time (>24h) reduces forecast confidence.")
    else:
        reasons.append("Short lead time (<=24h).")

    if village_report_count <= 0:
        frost_score -= 15
        rain_score -= 15
        reasons.append("No village feedback reports yet (uncalibrated).")
    else:
        reasons.append(f"Village has {village_report_count} feedback report(s).")

    if unknown_crop:
        frost_score -= 25
        rain_score -= 25
        reasons.append("Unknown crop/stage; using conservative generic thresholds.")

    # Enforce rule: rain confidence never exceeds frost confidence
    rain_score = min(rain_score, frost_score - 10)

    frost_label = _score_to_label(frost_score)
    rain_label = _score_to_label(rain_score)
    overall_label = _score_to_label(min(frost_score, rain_score + 5))

    if unknown_crop:
        overall_label = "Low"
        frost_label = "Low"
        rain_label = "Low"

    return {
        "overall": overall_label,
        "frost": frost_label,
        "rain": rain_label,
        "lead_time_hours": round(lead_time_hours, 1),
        "forecast_timestamp": forecast_timestamp,
        "data_source": data_source,
        "village_report_count": village_report_count,
        "reasons": reasons,
    }
