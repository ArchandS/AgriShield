# AgriShield Architecture

## Overview
AgriShield separates **pure agronomy & risk logic** (`src/core/`, zero AWS imports) from **pluggable adapters** (`src/adapters/`) and **thin Lambda/CLI orchestrators** (`src/lambdas/`, `src/cli.py`).

```text
EventBridge (16:00 IST) / CLI
        │
        ▼
Step Functions (NightlyAdvisoryStateMachine)
  ├── ListPlots (fetch_forecast without plot)
  └── Map (MaxConcurrency=5 over plots)
        ├── FetchPlotForecast (Open-Meteo + S3/local cache)
        ├── AssessRisk (pure Python risk_engine + CropRules + VillageCalibration)
        ├── GenerateMessage (Bedrock/Template + Translate + Polly/WAV fallback)
        └── DeliverAlert (Simulator default, or SNS if ENABLE_REAL_DELIVERY=true)

API Gateway / Local HTTP Server
  ├── POST /plots      -> register_plot
  ├── POST /reports    -> submit_report (Bedrock/keyword parse + calibration)
  └── GET  /dashboard  -> get_dashboard -> React + Leaflet Dashboard
```

## Design Principles
- **Local-first**: `MODE=local` uses SQLite (`local_state/agrishield.db`), file caches, and a JSON/WAV outbox so the entire pipeline runs with zero AWS account.
- **Cost-safe**: `DRY_RUN=true` skips all paid AWS calls; S3 caches forecasts, Tamil translations, and audio files.
- **Transparent**: Every risk dict exposes `forecast_min_c`, `elevation_correction_c`, `cold_pocket_correction_c`, `cloud_wind_effect`, `village_calibration_c`, `threshold_used_c`, and `confidence`.
