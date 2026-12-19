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
