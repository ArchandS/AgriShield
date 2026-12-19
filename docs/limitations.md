# AgriShield Limitations & Pre-Rollout Checklist

AgriShield is a hackathon prototype and **decision aid, not a guaranteed forecast**. Before any real-world rollout to farmers in Tamil Nadu, the following gaps must be addressed:

1. **Simulated Farmers, Plots & Delivery**
   - All farmer names, phone numbers (`+9190000001XX`), and plot boundaries in `data/farmers_simulated.csv` are synthetic.
   - Default delivery uses `delivery_simulator.py` (local JSON outbox + WAV chime).

2. **Unverified Agronomy Thresholds (`verified: false`)**
   - `data/crop_rules.json` contains **placeholder** frost thresholds and action texts (`verified: false`).
   - All crop/stage thresholds and advice strings must be reviewed and signed off by TNAU / Nilgiris Horticulture & UPASI agronomists before operational use.
   - Rain category thresholds in `src/core/config.py` must be verified against current India Meteorological Department (IMD) definitions.

3. **Tamil Voice (Amazon Polly) Availability & Quality**
   - Standard Amazon Polly `ta-IN` neural/standard voice availability varies by AWS region and may be unavailable in some accounts/regions.
   - When `ta-IN` is unavailable, `voice_polly.py` falls back to an `en-IN` voice or a local WAV chime while keeping Tamil text in SMS. Native Tamil TTS quality (e.g., testing `ta-IN` voices or regional TTS partners) must be validated with local farmers.

4. **India SMS Regulatory Compliance (TRAI DLT)**
   - Sending real SMS in India via Amazon SNS requires **TRAI DLT** entity registration, sender ID approval, and pre-approved Tamil/English message templates. Dynamic LLM-phrased messages cannot be sent directly over DLT without matching registered template variables.

5. **Plot-Level Forecast Accuracy**
   - Open-Meteo provides gridded NWP forecasts (~1–11 km resolution). Lapse-rate (`6.5°C / 1000m`) and cold-pocket (`-3.0°C`) adjustments are heuristic approximations and do not replace local AWS/automatic weather station sensors or field-verified microclimate calibration.
   - `scripts/backtest_history.py` evaluates rule behavior against gridded Open-Meteo reanalysis, **not** ground-truth field frost observations.
