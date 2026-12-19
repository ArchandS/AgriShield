"""Amazon SNS SMS delivery adapter (gated behind ENABLE_REAL_DELIVERY=true)."""

from __future__ import annotations

from typing import Any, Dict

from src.adapters import RuntimeSettings, get_boto3_session
from src.adapters.delivery_simulator import SimulatorDeliveryAdapter


class SNSDeliveryAdapter:
    """Sends SMS via Amazon SNS only when MODE=aws, ENABLE_REAL_DELIVERY=true, and DRY_RUN=false."""

    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings
        self.simulator = SimulatorDeliveryAdapter(settings)

    def send(self, *, phone: str, alert: Dict[str, Any]) -> Dict[str, str]:
        if (
            self.settings.mode != "aws"
            or not self.settings.enable_real_delivery
            or self.settings.dry_run
        ):
            return self.simulator.send(phone=phone, alert=alert)

        try:
            session = get_boto3_session(self.settings)
            sns = session.client("sns", region_name=self.settings.aws_region)
            body = alert.get("message_ta") or alert["message_en"]
            sns.publish(
                PhoneNumber=phone,
                Message=body[:160],
                MessageAttributes={
                    "AWS.SNS.SMS.SenderID": {
                        "DataType": "String",
                        "StringValue": self.settings.sns_sender_id,
                    },
                    "AWS.SNS.SMS.SMSType": {
                        "DataType": "String",
                        "StringValue": "Transactional",
                    },
                },
            )
            return {"status": "SENT_SNS", "channel": "sns"}
        except Exception as exc:
            print(f"[SNSDeliveryAdapter] SNS failed ({exc}); falling back to simulator.")
            res = self.simulator.send(phone=phone, alert=alert)
            res["status"] = f"FALLBACK_SIMULATED ({exc})"
            return res
