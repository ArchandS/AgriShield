"""Local phone simulator delivery adapter (MODE=local / default safe delivery)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict

from src.adapters import RuntimeSettings


class SimulatorDeliveryAdapter:
    """Writes simulated SMS & voice alerts to local_state/outbox/."""

    def __init__(self, settings: RuntimeSettings) -> None:
        self.outbox_dir = Path(settings.local_data_dir) / "outbox"
        self.outbox_dir.mkdir(parents=True, exist_ok=True)

    def send(
        self,
        *,
        phone: str,
        alert: Dict[str, Any],
    ) -> Dict[str, str]:
        record = {
            "alert_id": alert["alert_id"],
            "plot_id": alert["plot_id"],
            "farmer_id": alert["farmer_id"],
            "phone_simulated": phone,
            "message_en": alert["message_en"],
            "message_ta": alert.get("message_ta", ""),
            "audio_path": alert.get("audio_path", ""),
            "voice_note": alert.get("voice_note", ""),
            "generated_at": alert["generated_at"],
            "channel": "simulator",
            "status": "SIMULATED_DELIVERED",
        }
        out_file = self.outbox_dir / f"{alert['alert_id']}.json"
        out_file.write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return {"status": "SIMULATED_DELIVERED", "channel": "simulator"}
