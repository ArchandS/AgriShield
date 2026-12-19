"""Lambda: fetch_forecast.

- If invoked without `plot` (Step Functions entry), returns `{"plots": [...]}`.
- If invoked with `plot`, fetches forecast for that plot and returns `{"plot": ..., "forecast": ...}`.
"""

from __future__ import annotations

from typing import Any, Dict

from src.adapters import get_settings
from src.lambdas import get_forecast_adapter, get_storage


def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings = get_settings(event.get("mode"))
    offline_only = bool(event.get("offline_only", False))

    if "plot" not in event:
        storage = get_storage(settings)
        return {"plots": storage.list_plots(), "offline_only": offline_only}

    plot = event["plot"]
    fc_adapter = get_forecast_adapter(settings)
    forecast = fc_adapter.get_forecast(
        float(plot["lat"]),
        float(plot["lon"]),
        offline_only=offline_only,
    )
    return {"plot": plot, "forecast": forecast}
