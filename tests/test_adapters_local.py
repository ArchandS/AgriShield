"""Smoke tests for local adapters (no AWS account or network required)."""

from __future__ import annotations

from pathlib import Path

from src.adapters import RuntimeSettings
from src.adapters.delivery_simulator import SimulatorDeliveryAdapter
from src.adapters.forecast_openmeteo import OpenMeteoForecastAdapter
from src.adapters.storage_local import LocalStorageAdapter
from src.adapters.translate_aws import TranslateAdapter
from src.adapters.voice_polly import PollyVoiceAdapter
from src.core.risk_engine import assess_plot


def test_local_adapters_end_to_end(tmp_path: Path):
    settings = RuntimeSettings(mode="local", dry_run=True, local_data_dir=tmp_path)
    storage = LocalStorageAdapter(tmp_path)
    seeded = storage.ensure_seeded_from_csv()
    assert seeded >= 10

    plots = storage.list_plots()
    rules = storage.load_crop_rules()["rules"]
    fc_adapter = OpenMeteoForecastAdapter(settings)
    fc = fc_adapter.get_forecast(plots[0]["lat"], plots[0]["lon"], offline_only=True)

    assessment = assess_plot(plots[0], fc, rules)
    tr = TranslateAdapter(settings)
    ta = tr.translate_to_tamil(assessment["message_en"])
    assert len(ta) > 0

    polly = PollyVoiceAdapter(settings)
    audio_path, note = polly.synthesize(
        alert_id="A_TEST",
        tamil_text=ta,
        english_text=assessment["message_en"],
        is_high_risk=(assessment["frost"]["tier"] == "High"),
    )
    assert Path(audio_path).exists()
    assert "FALLBACK" in note or "Cached" in note

    alert = {
        "alert_id": "A_TEST",
        "plot_id": plots[0]["plot_id"],
        "farmer_id": plots[0]["farmer_id"],
        "village": plots[0]["village"],
        "frost_tier": assessment["frost"]["tier"],
        "rain_tier": assessment["rain"]["tier"],
        "confidence_overall": assessment["confidence"]["overall"],
        "message_en": assessment["message_en"],
        "message_ta": ta,
        "audio_path": audio_path,
        "voice_note": note,
        "generated_at": assessment["generated_at"],
        "payload": assessment,
    }
    sim = SimulatorDeliveryAdapter(settings)
    d = sim.send(phone="+919000000101", alert=alert)
    assert d["status"] == "SIMULATED_DELIVERED"
    alert["delivery_status"] = d["status"]
    alert["delivery_channel"] = d["channel"]
    storage.save_alert(alert)
    assert len(storage.list_alerts()) == 1
