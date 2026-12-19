"""Local SQLite + JSON storage adapter (MODE=local)."""

from __future__ import annotations

import csv
import json
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_RULES_PATH = ROOT / "data" / "crop_rules.json"
DEFAULT_FARMERS_CSV = ROOT / "data" / "farmers_simulated.csv"


class LocalStorageAdapter:
    """SQLite-backed local storage implementing the AgriShield storage contract."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.data_dir / "agrishield.db"
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS farmers (
                    farmer_id TEXT PRIMARY KEY,
                    farmer_name TEXT NOT NULL,
                    phone_simulated TEXT NOT NULL,
                    village TEXT NOT NULL,
                    is_simulated INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS plots (
                    plot_id TEXT PRIMARY KEY,
                    farmer_id TEXT NOT NULL,
                    plot_name TEXT,
                    village TEXT NOT NULL,
                    lat REAL NOT NULL,
                    lon REAL NOT NULL,
                    crop TEXT NOT NULL,
                    stage TEXT NOT NULL,
                    cold_pocket INTEGER NOT NULL DEFAULT 0,
                    low_lying INTEGER NOT NULL DEFAULT 0,
                    slope_deg REAL NOT NULL DEFAULT 5.0,
                    elevation_m REAL NOT NULL,
                    grid_elevation_m REAL NOT NULL,
                    is_simulated INTEGER NOT NULL DEFAULT 1
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    alert_id TEXT PRIMARY KEY,
                    plot_id TEXT NOT NULL,
                    farmer_id TEXT NOT NULL,
                    village TEXT NOT NULL,
                    frost_tier TEXT NOT NULL,
                    rain_tier TEXT NOT NULL,
                    confidence_overall TEXT NOT NULL,
                    message_en TEXT NOT NULL,
                    message_ta TEXT,
                    audio_path TEXT,
                    voice_note TEXT,
                    delivery_status TEXT NOT NULL,
                    delivery_channel TEXT NOT NULL,
                    is_simulated INTEGER NOT NULL DEFAULT 1,
                    generated_at TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reports (
                    report_id TEXT PRIMARY KEY,
                    plot_id TEXT NOT NULL,
                    farmer_id TEXT,
                    village TEXT NOT NULL,
                    event TEXT NOT NULL,
                    raw_text TEXT,
                    crop_loss_est TEXT,
                    is_simulated INTEGER NOT NULL DEFAULT 1,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS village_calibration (
                    village TEXT PRIMARY KEY,
                    report_count INTEGER NOT NULL DEFAULT 0,
                    raw_offset_c REAL NOT NULL DEFAULT 0.0,
                    offset_c REAL NOT NULL DEFAULT 0.0,
                    last_delta_c REAL NOT NULL DEFAULT 0.0,
                    last_event TEXT,
                    updated_at TEXT
                );
                """
            )

    def ensure_seeded_from_csv(
        self, csv_path: Path = DEFAULT_FARMERS_CSV
    ) -> int:
        """Load simulated farmers/plots from CSV if plots table is empty."""
        if self.list_plots():
            return 0
        if not csv_path.exists():
            return 0
        count = 0
        with csv_path.open("r", newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.upsert_farmer(
                    {
                        "farmer_id": row["farmer_id"],
                        "farmer_name": row["farmer_name"],
                        "phone_simulated": row["phone_simulated"],
                        "village": row["village"],
                        "is_simulated": row.get("is_simulated", "true").lower() == "true",
                    }
                )
                self.upsert_plot(
                    {
                        "plot_id": row["plot_id"],
                        "farmer_id": row["farmer_id"],
                        "plot_name": row.get("plot_name", row["plot_id"]),
                        "village": row["village"],
                        "lat": float(row["lat"]),
                        "lon": float(row["lon"]),
                        "crop": row["crop"],
                        "stage": row["stage"],
                        "cold_pocket": row.get("cold_pocket", "false").lower() == "true",
                        "low_lying": row.get("low_lying", "false").lower() == "true",
                        "slope_deg": float(row.get("slope_deg", 5.0)),
                        "elevation_m": float(row["elevation_m"]),
                        "grid_elevation_m": float(row["grid_elevation_m"]),
                        "is_simulated": row.get("is_simulated", "true").lower() == "true",
                    }
                )
                count += 1
        return count

    def load_crop_rules(self, rules_path: Path = DEFAULT_RULES_PATH) -> Dict[str, Any]:
        return json.loads(rules_path.read_text(encoding="utf-8"))

    def upsert_farmer(self, farmer: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO farmers (farmer_id, farmer_name, phone_simulated, village, is_simulated)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(farmer_id) DO UPDATE SET
                    farmer_name=excluded.farmer_name,
                    phone_simulated=excluded.phone_simulated,
                    village=excluded.village,
                    is_simulated=excluded.is_simulated
                """,
                (
                    farmer["farmer_id"],
                    farmer["farmer_name"],
                    farmer.get("phone_simulated", "+919000000000"),
                    farmer["village"],
                    1 if farmer.get("is_simulated", True) else 0,
                ),
            )

    def get_farmer(self, farmer_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM farmers WHERE farmer_id = ?", (farmer_id,)
            ).fetchone()
            return dict(row) if row else None

    def upsert_plot(self, plot: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO plots (
                    plot_id, farmer_id, plot_name, village, lat, lon, crop, stage,
                    cold_pocket, low_lying, slope_deg, elevation_m, grid_elevation_m, is_simulated
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(plot_id) DO UPDATE SET
                    farmer_id=excluded.farmer_id,
                    plot_name=excluded.plot_name,
                    village=excluded.village,
                    lat=excluded.lat,
                    lon=excluded.lon,
                    crop=excluded.crop,
                    stage=excluded.stage,
                    cold_pocket=excluded.cold_pocket,
                    low_lying=excluded.low_lying,
                    slope_deg=excluded.slope_deg,
                    elevation_m=excluded.elevation_m,
                    grid_elevation_m=excluded.grid_elevation_m,
                    is_simulated=excluded.is_simulated
                """,
                (
                    plot["plot_id"],
                    plot["farmer_id"],
                    plot.get("plot_name", plot["plot_id"]),
                    plot["village"],
                    float(plot["lat"]),
                    float(plot["lon"]),
                    plot["crop"],
                    plot["stage"],
                    1 if plot.get("cold_pocket", False) else 0,
                    1 if plot.get("low_lying", False) else 0,
                    float(plot.get("slope_deg", 5.0)),
                    float(plot["elevation_m"]),
                    float(plot.get("grid_elevation_m", plot["elevation_m"])),
                    1 if plot.get("is_simulated", True) else 0,
                ),
            )

    def list_plots(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM plots ORDER BY plot_id").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["cold_pocket"] = bool(d["cold_pocket"])
                d["low_lying"] = bool(d["low_lying"])
                d["is_simulated"] = bool(d["is_simulated"])
                out.append(d)
            return out

    def get_plot(self, plot_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM plots WHERE plot_id = ?", (plot_id,)
            ).fetchone()
            if not r:
                return None
            d = dict(r)
            d["cold_pocket"] = bool(d["cold_pocket"])
            d["low_lying"] = bool(d["low_lying"])
            d["is_simulated"] = bool(d["is_simulated"])
            return d

    def save_alert(self, alert: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO alerts (
                    alert_id, plot_id, farmer_id, village, frost_tier, rain_tier,
                    confidence_overall, message_en, message_ta, audio_path, voice_note,
                    delivery_status, delivery_channel, is_simulated, generated_at, payload_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alert["alert_id"],
                    alert["plot_id"],
                    alert["farmer_id"],
                    alert["village"],
                    alert["frost_tier"],
                    alert["rain_tier"],
                    alert["confidence_overall"],
                    alert["message_en"],
                    alert.get("message_ta", ""),
                    alert.get("audio_path", ""),
                    alert.get("voice_note", ""),
                    alert["delivery_status"],
                    alert["delivery_channel"],
                    1 if alert.get("is_simulated", True) else 0,
                    alert["generated_at"],
                    json.dumps(alert.get("payload", {})),
                ),
            )

    def list_alerts(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM alerts ORDER BY generated_at DESC LIMIT ?", (limit,)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["is_simulated"] = bool(d["is_simulated"])
                d["payload"] = json.loads(d.pop("payload_json", "{}") or "{}")
                out.append(d)
            return out

    def get_latest_alert_for_plot(self, plot_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM alerts WHERE plot_id = ? ORDER BY generated_at DESC LIMIT 1",
                (plot_id,),
            ).fetchone()
            if not r:
                return None
            d = dict(r)
            d["is_simulated"] = bool(d["is_simulated"])
            d["payload"] = json.loads(d.pop("payload_json", "{}") or "{}")
            return d

    def save_report(self, report: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO reports (
                    report_id, plot_id, farmer_id, village, event, raw_text,
                    crop_loss_est, is_simulated, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report["report_id"],
                    report["plot_id"],
                    report.get("farmer_id"),
                    report["village"],
                    report["event"],
                    report.get("raw_text", ""),
                    report.get("crop_loss_est", ""),
                    1 if report.get("is_simulated", True) else 0,
                    report["created_at"],
                ),
            )

    def list_reports(self, limit: int = 100) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM reports ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["is_simulated"] = bool(d["is_simulated"])
                out.append(d)
            return out

    def get_calibration(self, village: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            r = conn.execute(
                "SELECT * FROM village_calibration WHERE village = ?", (village,)
            ).fetchone()
            return dict(r) if r else None

    def save_calibration(self, cal: Dict[str, Any]) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO village_calibration (
                    village, report_count, raw_offset_c, offset_c,
                    last_delta_c, last_event, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    cal["village"],
                    int(cal["report_count"]),
                    float(cal["raw_offset_c"]),
                    float(cal["offset_c"]),
                    float(cal.get("last_delta_c", 0.0)),
                    cal.get("last_event", ""),
                    cal.get("updated_at", ""),
                ),
            )

    def list_calibrations(self) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM village_calibration ORDER BY village"
            ).fetchall()
            return [dict(r) for r in rows]
