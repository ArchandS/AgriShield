"""Amazon Connect outbound voice stub (optional, gated behind ENABLE_REAL_DELIVERY=true)."""

from __future__ import annotations

from typing import Any, Dict

from src.adapters import RuntimeSettings, get_boto3_session


class ConnectVoiceStubAdapter:
    """Interface stub for Amazon Connect outbound voice calls."""

    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings

    def place_voice_call(
        self, *, phone: str, alert: Dict[str, Any]
    ) -> Dict[str, str]:
        if self.settings.mode == "local":
            return {
                "status": "SIMULATED_CALL_READY",
                "channel": "connect_simulator",
                "note": "Simulated interactive voice call ready in Phone Simulator (ta-IN speech).",
            }

        if (
            self.settings.mode != "aws"
            or not self.settings.enable_real_delivery
            or self.settings.dry_run
        ):
            return {
                "status": "STUBBED_NOT_CALLED",
                "channel": "connect_stub",
                "note": "Real voice calls disabled (ENABLE_REAL_DELIVERY=false or DRY_RUN=true).",
            }

        if not (
            self.settings.connect_instance_id
            and self.settings.connect_contact_flow_id
        ):
            return {
                "status": "CONNECT_NOT_CONFIGURED",
                "channel": "connect_stub",
                "note": "Set CONNECT_INSTANCE_ID and CONNECT_CONTACT_FLOW_ID to enable.",
            }

        try:
            session = get_boto3_session(self.settings)
            connect = session.client("connect", region_name=self.settings.aws_region)
            connect.describe_instance(InstanceId=self.settings.connect_instance_id)
            return {
                "status": "CONNECT_READY_STUB",
                "channel": "connect_stub",
                "note": "Connect instance verified; outbound contact flow trigger is stubbed for hackathon safety.",
            }
        except Exception as exc:
            return {
                "status": "CONNECT_UNAVAILABLE",
                "channel": "connect_stub",
                "note": f"Connect unavailable in {self.settings.aws_region}: {exc}",
            }
