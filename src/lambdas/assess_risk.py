"""Lambda: assess_risk."""

from __future__ import annotations

from typing import Any, Dict

from src.adapters import get_settings
from src.core.risk_engine import assess_plot
from src.lambdas import get_storage


def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings = get_settings(event.get("mode"))
    storage = get_storage(settings)
    plot = event["plot"]
    forecast = event.get("forecast")

    rules_doc = storage.load_crop_rules()
    rules = rules_doc.get("rules", [])
    calibration = storage.get_calibration(str(plot.get("village", "")))

    assessment = assess_plot(plot, forecast, rules, calibration)
    return {"plot": plot, "assessment": assessment}
