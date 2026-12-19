"""AgriShield CLI and local API server.

Usage:
  python -m src.cli run-nightly --mode local [--offline]
  python -m src.cli register --farmer-id F011 --village Ooty --lat 11.41 --lon 76.70 --crop tomato --stage seedling --elevation 2250
  python -m src.cli report --plot-id P001 --text "frost hit my seedlings"
  python -m src.cli serve --port 8000
"""

from __future__ import annotations

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from typing import Any, Dict, List
from urllib.parse import urlparse

from src.adapters import get_settings
from src.lambdas import (
    assess_risk,
    deliver_alert,
    fetch_forecast,
    generate_message,
    get_dashboard,
    register_plot,
    submit_report,
)


def run_nightly(*, mode: str = "local", offline_only: bool = False) -> List[Dict[str, Any]]:
    os.environ["MODE"] = mode
    entry = fetch_forecast.handler({"mode": mode, "offline_only": offline_only})
    plots = entry.get("plots", [])
    results: List[Dict[str, Any]] = []

    for plot in plots:
        step1 = fetch_forecast.handler(
            {"mode": mode, "plot": plot, "offline_only": offline_only}
        )
        step2 = assess_risk.handler({"mode": mode, **step1})
        step3 = generate_message.handler({"mode": mode, **step2})
        alert = deliver_alert.handler({"mode": mode, **step3})
        results.append(alert)

    print(
        f"Nightly run complete ({mode}, offline={offline_only}): "
        f"processed {len(results)} plots."
    )
    for a in results:
        print(
            f"  - {a['plot_id']} ({a['village']}): "
            f"Frost={a['frost_tier']} ({a['payload']['frost']['adjusted_min_c']}C), "
            f"Rain={a['rain_tier']}, Conf={a['confidence_overall']}, "
            f"Status={a['delivery_status']}"
        )
    return results


def _make_handler(mode: str):
    settings = get_settings(mode)

    class AgriShieldHandler(BaseHTTPRequestHandler):
        def _send_json(self, status: int, body_str: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET,POST,OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type")
            self.end_headers()
            self.wfile.write(body_str.encode("utf-8"))

        def do_OPTIONS(self) -> None:  # noqa: N802
            self._send_json(204, "")

        def do_GET(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            if path == "/dashboard":
                res = get_dashboard.handler({})
                self._send_json(res["statusCode"], res["body"])
                return
            if path.startswith("/audio/"):
                fname = Path(path).name
                audio_file = Path(settings.local_data_dir) / "audio" / fname
                if not audio_file.exists():
                    self._send_json(404, json.dumps({"error": "Audio file not found"}))
                    return
                ctype = "audio/wav" if fname.endswith(".wav") else "audio/mpeg"
                data = audio_file.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(data)))
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(data)
                return
            self._send_json(404, json.dumps({"error": "Not found"}))

        def do_POST(self) -> None:  # noqa: N802
            path = urlparse(self.path).path
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"

            if path == "/plots":
                res = register_plot.handler({"body": raw})
                self._send_json(res["statusCode"], res["body"])
                return
            if path == "/reports":
                res = submit_report.handler({"body": raw})
                self._send_json(res["statusCode"], res["body"])
                return
            if path == "/run-nightly":
                alerts = run_nightly(mode=mode, offline_only=True)
                self._send_json(200, json.dumps({"processed": len(alerts)}))
                return
            self._send_json(404, json.dumps({"error": "Not found"}))

        def log_message(self, format: str, *args: Any) -> None:
            return

    return AgriShieldHandler


def serve(host: str, port: int, mode: str) -> None:
    os.environ["MODE"] = mode
    server = ThreadingHTTPServer((host, port), _make_handler(mode))
    print(f"AgriShield local API listening on http://{host}:{port} (mode={mode})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("Shutting down local server.")
        server.server_close()


def main() -> None:
    parser = argparse.ArgumentParser(prog="src.cli", description="AgriShield CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run-nightly", help="Run the nightly advisory pipeline")
    p_run.add_argument("--mode", choices=["local", "aws"], default="local")
    p_run.add_argument("--offline", action="store_true", help="Use cached/sample forecasts only")

    p_reg = sub.add_parser("register", help="Register a farmer plot")
    p_reg.add_argument("--farmer-id", required=True)
    p_reg.add_argument("--farmer-name", default="")
    p_reg.add_argument("--village", required=True)
    p_reg.add_argument("--plot-id", default="")
    p_reg.add_argument("--plot-name", default="")
    p_reg.add_argument("--lat", type=float, required=True)
    p_reg.add_argument("--lon", type=float, required=True)
    p_reg.add_argument("--crop", required=True)
    p_reg.add_argument("--stage", required=True)
    p_reg.add_argument("--elevation", type=float, required=True)
    p_reg.add_argument("--cold-pocket", action="store_true")
    p_reg.add_argument("--low-lying", action="store_true")
    p_reg.add_argument("--slope", type=float, default=5.0)

    p_rep = sub.add_parser("report", help="Submit farmer field feedback")
    p_rep.add_argument("--plot-id", required=True)
    p_rep.add_argument("--event", default="")
    p_rep.add_argument("--text", default="")
    p_rep.add_argument("--loss", default="")

    p_srv = sub.add_parser("serve", help="Start local HTTP API for the dashboard")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8000)
    p_srv.add_argument("--mode", choices=["local", "aws"], default="local")

    args = parser.parse_args()
    if args.command == "run-nightly":
        run_nightly(mode=args.mode, offline_only=args.offline)
    elif args.command == "register":
        payload = {
            "farmer_id": args.farmer_id,
            "farmer_name": args.farmer_name or f"Farmer {args.farmer_id} (Simulated)",
            "village": args.village,
            "plot_id": args.plot_id or None,
            "plot_name": args.plot_name or None,
            "lat": args.lat,
            "lon": args.lon,
            "crop": args.crop,
            "stage": args.stage,
            "elevation_m": args.elevation,
            "cold_pocket": args.cold_pocket,
            "low_lying": args.low_lying,
            "slope_deg": args.slope,
        }
        res = register_plot.handler(payload)
        print(res["body"])
    elif args.command == "report":
        res = submit_report.handler(
            {
                "plot_id": args.plot_id,
                "event": args.event,
                "raw_text": args.text,
                "crop_loss_est": args.loss,
            }
        )
        print(res["body"])
    elif args.command == "serve":
        serve(args.host, args.port, args.mode)


if __name__ == "__main__":
    main()
