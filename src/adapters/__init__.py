"""Adapter interfaces, runtime settings, and AWS session helpers."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv

load_dotenv()


def _env_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class RuntimeSettings:
    mode: str = os.getenv("MODE", "local").strip().lower()
    dry_run: bool = _env_bool("DRY_RUN", True)
    enable_real_delivery: bool = _env_bool("ENABLE_REAL_DELIVERY", False)
    aws_profile: str = os.getenv("AWS_PROFILE", "default")
    aws_region: str = os.getenv("AWS_REGION", "ap-south-1")
    bedrock_model_id: str = os.getenv(
        "BEDROCK_MODEL_ID", "anthropic.claude-3-haiku-20240307-v1:0"
    )
    bedrock_max_tokens: int = int(os.getenv("BEDROCK_MAX_TOKENS", "180"))
    s3_bucket: str = os.getenv("S3_BUCKET", "agrishield-artifacts-dev")
    dynamo_prefix: str = os.getenv("DYNAMO_PREFIX", "agrishield_")
    sns_sender_id: str = os.getenv("SNS_SENDER_ID", "AGRISHLD")
    connect_instance_id: str = os.getenv("CONNECT_INSTANCE_ID", "")
    connect_contact_flow_id: str = os.getenv("CONNECT_CONTACT_FLOW_ID", "")
    local_data_dir: Path = Path(
        os.getenv(
            "LOCAL_DATA_DIR",
            "/tmp/agrishield_state" if os.getenv("AWS_LAMBDA_FUNCTION_NAME") else "./local_state",
        )
    )


def get_settings(mode_override: Optional[str] = None) -> RuntimeSettings:
    base = RuntimeSettings()
    if mode_override:
        return RuntimeSettings(mode=mode_override.strip().lower())
    return base


def get_boto3_session(settings: RuntimeSettings) -> Any:
    """Create a boto3 Session using AWS_PROFILE and AWS_REGION (never static keys)."""
    import boto3

    if settings.aws_profile and not os.getenv("AWS_LAMBDA_FUNCTION_NAME"):
        return boto3.Session(
            profile_name=settings.aws_profile, region_name=settings.aws_region
        )
    return boto3.Session(region_name=settings.aws_region)
