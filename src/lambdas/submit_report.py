"""Lambda: submit_report (POST /reports)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict
import uuid

from src.adapters import get_settings
from src.core.calibration import update_village_calibration
from src.lambdas import api_response, get_advice_adapter, get_storage, parse_api_body


def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings = get_settings()
    storage = get_storage(settings)
    data = parse_api_body(event)

    plot_id = str(data.get("plot_id", "")).strip()
    if not plot_id:
        return api_response(400, {"error": "plot_id is required"})

    plot = storage.get_plot(plot_id)
    if not plot:
        return api_response(404, {"error": f"Plot '{plot_id}' not found"})

    raw_text = str(data.get("raw_text", ""))
    parsed_event = str(data.get("event", "")).strip().lower()
    parser_used = "structured"
    if not parsed_event:
        parsed = get_advice_adapter(settings).parse_report_text(raw_text)
        parsed_event = parsed["event"]
        parser_used = parsed["parser"]

    latest_alert = storage.get_latest_alert_for_plot(plot_id)
    predicted_frost = (latest_alert or {}).get("frost_tier", "Low")

    village = str(plot["village"])
    current_cal = storage.get_calibration(village)
    new_cal = update_village_calibration(
        current_cal,
        village=village,
        predicted_frost_tier=predicted_frost,
        report_event=parsed_event,
    )
    storage.save_calibration(new_cal)

    report = {
        "report_id": f"RPT-{uuid.uuid4().hex[:8].upper()}",
        "plot_id": plot_id,
        "farmer_id": plot.get("farmer_id"),
        "village": village,
        "event": parsed_event,
        "raw_text": raw_text,
        "crop_loss_est": str(data.get("crop_loss_est", "")),
        "is_simulated": bool(data.get("is_simulated", plot.get("is_simulated", True))),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    storage.save_report(report)

    return api_response(
        201,
        {
            "report": report,
            "parser": parser_used,
            "predicted_frost_tier": predicted_frost,
            "calibration": new_cal,
        },
    )
