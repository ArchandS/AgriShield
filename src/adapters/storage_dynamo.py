"""DynamoDB storage adapter (MODE=aws)."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.adapters import RuntimeSettings, get_boto3_session

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_RULES_PATH = ROOT / "data" / "crop_rules.json"


def _to_dynamo(obj: Any) -> Any:
    if isinstance(obj, float):
        return Decimal(str(obj))
    if isinstance(obj, dict):
        return {k: _to_dynamo(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_to_dynamo(v) for v in obj]
    return obj


def _from_dynamo(obj: Any) -> Any:
    if isinstance(obj, Decimal):
        return float(obj) if obj % 1 else int(obj)
    if isinstance(obj, dict):
        return {k: _from_dynamo(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_from_dynamo(v) for v in obj]
    return obj


class DynamoStorageAdapter:
    """DynamoDB-backed storage implementing the same interface as LocalStorageAdapter."""

    def __init__(self, settings: RuntimeSettings) -> None:
        self.settings = settings
        session = get_boto3_session(settings)
        self.ddb = session.resource("dynamodb")
        p = settings.dynamo_prefix
        self.t_farmers = self.ddb.Table(f"{p}Farmers")
        self.t_plots = self.ddb.Table(f"{p}Plots")
        self.t_rules = self.ddb.Table(f"{p}CropRules")
        self.t_alerts = self.ddb.Table(f"{p}Alerts")
        self.t_reports = self.ddb.Table(f"{p}Reports")
        self.t_cal = self.ddb.Table(f"{p}VillageCalibration")

    def load_crop_rules(self, rules_path: Path = DEFAULT_RULES_PATH) -> Dict[str, Any]:
        resp = self.t_rules.scan()
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        if items:
            return {"_meta": {"verified": all(i.get("verified") for i in items)}, "rules": items}
        return json.loads(rules_path.read_text(encoding="utf-8"))

    def upsert_farmer(self, farmer: Dict[str, Any]) -> None:
        self.t_farmers.put_item(Item=_to_dynamo(farmer))

    def get_farmer(self, farmer_id: str) -> Optional[Dict[str, Any]]:
        resp = self.t_farmers.get_item(Key={"farmer_id": farmer_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def upsert_plot(self, plot: Dict[str, Any]) -> None:
        self.t_plots.put_item(Item=_to_dynamo(plot))

    def list_plots(self) -> List[Dict[str, Any]]:
        resp = self.t_plots.scan()
        return [_from_dynamo(i) for i in resp.get("Items", [])]

    def get_plot(self, plot_id: str) -> Optional[Dict[str, Any]]:
        resp = self.t_plots.get_item(Key={"plot_id": plot_id})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def save_alert(self, alert: Dict[str, Any]) -> None:
        self.t_alerts.put_item(Item=_to_dynamo(alert))

    def list_alerts(self, limit: int = 100) -> List[Dict[str, Any]]:
        resp = self.t_alerts.scan(Limit=limit)
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        return sorted(items, key=lambda x: x.get("generated_at", ""), reverse=True)[:limit]

    def get_latest_alert_for_plot(self, plot_id: str) -> Optional[Dict[str, Any]]:
        alerts = [a for a in self.list_alerts(limit=200) if a.get("plot_id") == plot_id]
        return alerts[0] if alerts else None

    def save_report(self, report: Dict[str, Any]) -> None:
        self.t_reports.put_item(Item=_to_dynamo(report))

    def list_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        resp = self.t_reports.scan(Limit=limit)
        items = [_from_dynamo(i) for i in resp.get("Items", [])]
        return sorted(items, key=lambda x: x.get("created_at", ""), reverse=True)[:limit]

    def get_calibration(self, village: str) -> Optional[Dict[str, Any]]:
        resp = self.t_cal.get_item(Key={"village": village})
        item = resp.get("Item")
        return _from_dynamo(item) if item else None

    def save_calibration(self, cal: Dict[str, Any]) -> None:
        self.t_cal.put_item(Item=_to_dynamo(cal))

    def list_calibrations(self) -> List[Dict[str, Any]]:
        resp = self.t_cal.scan()
        return [_from_dynamo(i) for i in resp.get("Items", [])]
