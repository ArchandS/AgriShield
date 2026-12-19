"""Lambda: register_plot (POST /plots)."""

from __future__ import annotations

from typing import Any, Dict
import uuid

from src.adapters import get_settings
from src.lambdas import api_response, get_storage, parse_api_body


def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings = get_settings()
    storage = get_storage(settings)
    data = parse_api_body(event)

    required = ("farmer_id", "village", "lat", "lon", "crop", "stage", "elevation_m")
    missing = [k for k in required if k not in data]
    if missing:
        return api_response(400, {"error": f"Missing required fields: {missing}"})

    farmer_id = str(data["farmer_id"])
    farmer = {
        "farmer_id": farmer_id,
        "farmer_name": str(data.get("farmer_name", f"Farmer {farmer_id} (Simulated)")),
        "phone_simulated": str(data.get("phone_simulated", "+919000000999")),
        "village": str(data["village"]),
        "is_simulated": bool(data.get("is_simulated", True)),
    }
    storage.upsert_farmer(farmer)

    plot_id = str(data.get("plot_id") or f"P-{uuid.uuid4().hex[:6].upper()}")
    plot = {
        "plot_id": plot_id,
        "farmer_id": farmer_id,
        "plot_name": str(data.get("plot_name", plot_id)),
        "village": str(data["village"]),
        "lat": float(data["lat"]),
        "lon": float(data["lon"]),
        "crop": str(data["crop"]).lower(),
        "stage": str(data["stage"]).lower(),
        "cold_pocket": bool(data.get("cold_pocket", False)),
        "low_lying": bool(data.get("low_lying", False)),
        "slope_deg": float(data.get("slope_deg", 5.0)),
        "elevation_m": float(data["elevation_m"]),
        "grid_elevation_m": float(data.get("grid_elevation_m", data["elevation_m"])),
        "is_simulated": bool(data.get("is_simulated", True)),
    }
    storage.upsert_plot(plot)
    return api_response(201, {"farmer": farmer, "plot": plot})
