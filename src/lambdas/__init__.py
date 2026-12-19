"""Lambda handlers and shared adapter wiring for AgriShield."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional

from src.adapters import RuntimeSettings, get_settings
from src.adapters.advice_bedrock import BedrockAdviceAdapter
from src.adapters.advice_template import TemplateAdviceAdapter
from src.adapters.delivery_connect_stub import ConnectVoiceStubAdapter
from src.adapters.delivery_simulator import SimulatorDeliveryAdapter
from src.adapters.delivery_sns import SNSDeliveryAdapter
from src.adapters.forecast_openmeteo import OpenMeteoForecastAdapter
from src.adapters.storage_dynamo import DynamoStorageAdapter
from src.adapters.storage_local import LocalStorageAdapter
from src.adapters.translate_aws import TranslateAdapter
from src.adapters.voice_polly import PollyVoiceAdapter


def get_storage(settings: Optional[RuntimeSettings] = None) -> Any:
    s = settings or get_settings()
    if s.mode == "aws":
        return DynamoStorageAdapter(s)
    st = LocalStorageAdapter(s.local_data_dir)
    st.ensure_seeded_from_csv()
    return st


def get_advice_adapter(settings: Optional[RuntimeSettings] = None) -> Any:
    s = settings or get_settings()
    if s.mode == "aws" and not s.dry_run:
        return BedrockAdviceAdapter(s)
    return TemplateAdviceAdapter()


def get_delivery_adapter(settings: Optional[RuntimeSettings] = None) -> Any:
    s = settings or get_settings()
    if s.mode == "aws" and s.enable_real_delivery and not s.dry_run:
        return SNSDeliveryAdapter(s)
    return SimulatorDeliveryAdapter(s)


def get_forecast_adapter(settings: Optional[RuntimeSettings] = None) -> OpenMeteoForecastAdapter:
    return OpenMeteoForecastAdapter(settings or get_settings())


def get_translate_adapter(settings: Optional[RuntimeSettings] = None) -> TranslateAdapter:
    return TranslateAdapter(settings or get_settings())


def get_voice_adapter(settings: Optional[RuntimeSettings] = None) -> PollyVoiceAdapter:
    return PollyVoiceAdapter(settings or get_settings())


def get_connect_stub(settings: Optional[RuntimeSettings] = None) -> ConnectVoiceStubAdapter:
    return ConnectVoiceStubAdapter(settings or get_settings())


def api_response(status_code: int, body: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET,POST,OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
        },
        "body": json.dumps(body, ensure_ascii=False),
    }


def parse_api_body(event: Dict[str, Any]) -> Dict[str, Any]:
    body = event.get("body")
    if isinstance(body, dict):
        return body
    if isinstance(body, str) and body.strip():
        return json.loads(body)
    return event
