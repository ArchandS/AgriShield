"""Lambda: generate_message (Bedrock/template phrasing + Tamil translation + voice)."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict
import uuid

from src.adapters import get_settings
from src.core.risk_engine import find_crop_rule
from src.lambdas import (
    get_advice_adapter,
    get_storage,
    get_translate_adapter,
    get_voice_adapter,
)


def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings = get_settings(event.get("mode"))
    storage = get_storage(settings)
    plot = event["plot"]
    assessment = event["assessment"]

    rules = storage.load_crop_rules().get("rules", [])
    rule, _ = find_crop_rule(rules, plot.get("crop", ""), plot.get("stage", ""))

    advice_adapter = get_advice_adapter(settings)
    message_en = advice_adapter.phrase_advice(assessment, rule)

    translate_adapter = get_translate_adapter(settings)
    message_ta = translate_adapter.translate_to_tamil(message_en)

    alert_id = f"ALT-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{plot['plot_id']}-{uuid.uuid4().hex[:6]}"
    voice_adapter = get_voice_adapter(settings)
    audio_path, voice_note = voice_adapter.synthesize(
        alert_id=alert_id,
        tamil_text=message_ta,
        english_text=message_en,
        is_high_risk=(assessment["frost"]["tier"] == "High" or assessment["rain"]["tier"] in ("heavy", "extreme")),
    )

    alert = {
        "alert_id": alert_id,
        "plot_id": plot["plot_id"],
        "farmer_id": plot["farmer_id"],
        "village": plot["village"],
        "frost_tier": assessment["frost"]["tier"],
        "rain_tier": assessment["rain"]["tier"],
        "confidence_overall": assessment["confidence"]["overall"],
        "message_en": message_en,
        "message_ta": message_ta,
        "audio_path": audio_path,
        "voice_note": voice_note,
        "is_simulated": bool(plot.get("is_simulated", True)),
        "generated_at": assessment["generated_at"],
        "payload": assessment,
    }
    return {"plot": plot, "alert": alert}
