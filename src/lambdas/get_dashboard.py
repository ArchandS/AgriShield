"""Lambda: get_dashboard (GET /dashboard)."""

from __future__ import annotations

from typing import Any, Dict

from src.adapters import get_settings
from src.lambdas import api_response, get_storage


def handler(event: Dict[str, Any], context: Any = None) -> Dict[str, Any]:
    settings = get_settings()
    storage = get_storage(settings)

    plots = storage.list_plots()
    alerts = storage.list_alerts(limit=100)
    reports = storage.list_reports(limit=100)
    calibrations = storage.list_calibrations()
    rules_doc = storage.load_crop_rules()
    rules = rules_doc.get("rules", [])
    agronomy_verified = bool(rules) and all(bool(r.get("verified", False)) for r in rules)

    # Latest alert per plot
    latest_by_plot: Dict[str, Dict[str, Any]] = {}
    for a in alerts:
        pid = a["plot_id"]
        if pid not in latest_by_plot:
            latest_by_plot[pid] = a

    enriched_plots = []
    for p in plots:
        la = latest_by_plot.get(p["plot_id"])
        enriched_plots.append(
            {
                **p,
                "latest_alert": la,
            }
        )

    return api_response(
        200,
        {
            "mode": settings.mode,
            "dry_run": settings.dry_run,
            "banners": {
                "simulated_data": any(p.get("is_simulated", True) for p in plots),
                "unverified_agronomy": not agronomy_verified,
                "decision_aid_disclaimer": "Decision aid, not a guaranteed forecast. Verify locally before high-stakes action.",
            },
            "plots": enriched_plots,
            "alerts": alerts,
            "reports": reports,
            "calibrations": calibrations,
        },
    )
