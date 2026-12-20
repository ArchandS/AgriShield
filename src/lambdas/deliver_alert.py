"""Lambda: deliver_alert (SNS/simulator + Connect stub + persist alert)."""

from __future__ import annotations

from typing import Any, Dict

from src.adapters import get_settings
from src.lambdas import get_connect_stub, get_delivery_adapter, get_storage


def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings = get_settings(event.get("mode"))
    storage = get_storage(settings)
    plot = event["plot"]
    alert = dict(event["alert"])

    farmer = storage.get_farmer(str(plot["farmer_id"])) or {}
    phone = str(farmer.get("phone_simulated", "+919000000000"))

    # Duplicate notification guard: skip re-sending if same plot & tier already delivered today
    prev = storage.get_latest_alert_for_plot(str(plot["plot_id"]))
    same_day = bool(prev) and str(prev.get("generated_at", ""))[:10] == str(alert.get("generated_at", ""))[:10]
    same_tier = bool(prev) and prev.get("frost_tier") == alert.get("frost_tier") and prev.get("rain_tier") == alert.get("rain_tier")
    if same_day and same_tier and not event.get("force_deliver", False):
        alert["delivery_status"] = "DEDUP_SKIPPED"
        alert["delivery_channel"] = prev.get("delivery_channel", "simulator")
        alert["payload"] = dict(alert.get("payload", {}))
        alert["payload"]["voice_call_status"] = "DEDUP_SKIPPED"
        return alert

    delivery = get_delivery_adapter(settings)
    res = delivery.send(phone=phone, alert=alert)

    # Optional Connect voice stub
    connect_stub = get_connect_stub(settings)
    voice_res = connect_stub.place_voice_call(phone=phone, alert=alert)

    alert["delivery_status"] = res["status"]
    alert["delivery_channel"] = res["channel"]
    alert["payload"] = dict(alert.get("payload", {}))
    alert["payload"]["voice_call_status"] = voice_res["status"]

    storage.save_alert(alert)
    return alert
