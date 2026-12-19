"""Amazon Bedrock advice phrasing & report parsing adapter (MODE=aws).

Enforces:
- Region & model availability check before invoking.
- DRY_RUN=true skips all paid Bedrock calls.
- Prompt strictly forbids inventing thresholds, chemicals, or doses.
- Falls back to TemplateAdviceAdapter on any error or when DRY_RUN=true.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from src.adapters import RuntimeSettings, get_boto3_session
from src.adapters.advice_template import TemplateAdviceAdapter


class BedrockAdviceAdapter:
    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings
        self.fallback = TemplateAdviceAdapter()
        self._checked = False

    def _check_availability(self) -> Optional[str]:
        """Verify Bedrock and configured model are available in AWS_REGION."""
        try:
            session = get_boto3_session(self.settings)
            bedrock = session.client("bedrock", region_name=self.settings.aws_region)
            models = bedrock.list_foundation_models().get("modelSummaries", [])
            ids = {m.get("modelId") for m in models}
            if self.settings.bedrock_model_id not in ids:
                return (
                    f"Bedrock model '{self.settings.bedrock_model_id}' is not available "
                    f"in region '{self.settings.aws_region}'."
                )
            return None
        except Exception as exc:
            return (
                f"Bedrock availability check failed in '{self.settings.aws_region}': {exc}"
            )

    def phrase_advice(
        self, assessment: Dict[str, Any], rule: Dict[str, Any]
    ) -> str:
        if self.settings.mode != "aws" or self.settings.dry_run:
            return self.fallback.phrase_advice(assessment, rule)

        if not self._checked:
            err = self._check_availability()
            self._checked = True
            if err:
                print(f"[BedrockAdviceAdapter] {err} Falling back to template.")
                return self.fallback.phrase_advice(assessment, rule)

        allowed_actions = {
            "frost_actions": rule.get("frost_actions", {}),
            "rain_actions": rule.get("rain_actions", {}),
        }
        prompt = (
            "You are an agricultural alert formatter for Tamil Nadu hill farmers.\n"
            "STRICT RULES:\n"
            "1. Use ONLY the allowed actions below. NEVER invent thresholds, chemicals, or doses.\n"
            "2. Put FROST advice first, then RAIN advice with timing.\n"
            "3. Keep the output under 55 words in plain English.\n"
            "4. Include the lead time and confidence label.\n\n"
            f"Assessment: frost={assessment['frost']}, rain={assessment['rain']}, "
            f"flags={assessment['flags']}, confidence={assessment['confidence']['overall']}, "
            f"lead_hours={assessment['confidence']['lead_time_hours']}\n"
            f"Allowed actions JSON: {json.dumps(allowed_actions)}\n"
            "Write only the final SMS text."
        )
        try:
            session = get_boto3_session(self.settings)
            rt = session.client("bedrock-runtime", region_name=self.settings.aws_region)
            body = json.dumps(
                {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": min(self.settings.bedrock_max_tokens, 200),
                    "temperature": 0.1,
                    "messages": [{"role": "user", "content": prompt}],
                }
            )
            resp = rt.invoke_model(
                modelId=self.settings.bedrock_model_id,
                body=body,
                contentType="application/json",
                accept="application/json",
            )
            payload = json.loads(resp["body"].read().decode("utf-8"))
            text = payload["content"][0]["text"].strip()
            return text or self.fallback.phrase_advice(assessment, rule)
        except Exception as exc:
            print(f"[BedrockAdviceAdapter] Invoke failed ({exc}); using template fallback.")
            return self.fallback.phrase_advice(assessment, rule)

    def parse_report_text(self, raw_text: str) -> Dict[str, str]:
        if self.settings.mode != "aws" or self.settings.dry_run:
            return self.fallback.parse_report_text(raw_text)

        err = self._check_availability()
        if err:
            print(f"[BedrockAdviceAdapter] {err} Falling back to keyword parser.")
            return self.fallback.parse_report_text(raw_text)

        prompt = (
            "Classify this farmer field report into one event from "
            "[frost_hit, waterlogging, no_damage, other]. "
            "Reply with JSON only: {\"event\": \"...\"}\n"
            f"Report: {raw_text}"
        )
        try:
            session = get_boto3_session(self.settings)
            rt = session.client("bedrock-runtime", region_name=self.settings.aws_region)
            body = json.dumps(
                {
                    "anthropic_version": "bedrock-2023-05-31",
                    "max_tokens": 60,
                    "temperature": 0.0,
                    "messages": [{"role": "user", "content": prompt}],
                }
            )
            resp = rt.invoke_model(
                modelId=self.settings.bedrock_model_id,
                body=body,
                contentType="application/json",
                accept="application/json",
            )
            payload = json.loads(resp["body"].read().decode("utf-8"))
            parsed = json.loads(payload["content"][0]["text"].strip())
            ev = str(parsed.get("event", "other"))
            if ev not in ("frost_hit", "waterlogging", "no_damage", "other"):
                ev = "other"
            return {"event": ev, "parser": "bedrock"}
        except Exception:
            return self.fallback.parse_report_text(raw_text)
