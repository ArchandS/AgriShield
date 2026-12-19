# AgriShield

**Proactive, plot-level frost & rain risk advisory for small hill farmers in Tamil Nadu** (demo region: Ooty, Coonoor, Kotagiri, Kodaikanal, Valparai).

> **Honesty & Safety Notice:** AgriShield is a **decision aid, not a guaranteed forecast**. Crop thresholds in `data/crop_rules.json` are **unverified placeholders** (`verified: false`) and demo farmers/phones are **simulated**.

---

## Features
- **Plot-level microclimate adjustment**: applies elevation lapse-rate (`6.5°C / 1000m`), clear/calm cold-pocket cooling, and village feedback calibration.
- **Combined hazard messaging**: Frost risk first, then Rain timing & drainage/safety actions (~60 words max).
- **Local-first (`MODE=local`)**: runs 100% offline with SQLite, cached Open-Meteo forecasts, template advice, offline Tamil glossary + WAV audio, and a phone simulator.
- **AWS Serverless (`MODE=aws`)**: SAM template with EventBridge (16:00 IST), Step Functions (`Map` over plots), Lambda, API Gateway, DynamoDB (on-demand), S3 (private), Bedrock, Translate, Polly (with fallback), SNS (gated by `ENABLE_REAL_DELIVERY=true`), and a Connect stub.
- **Officer Dashboard**: React + Vite + Tailwind + Leaflet (OpenStreetMap) with hazard toggle, alerts table (EN + TA), feedback/calibration panel with CSV export, and Phone Simulator.

---

## Quick Start (Local Mode — Zero AWS Cost)

1. **Create virtual environment & install Python dependencies**
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
2. **Run unit & adapter tests**
   ```powershell
   .\.venv\Scripts\python.exe -m pytest -v
   ```
3. **Seed the offline Ooty demo & run the nightly pipeline**
   ```powershell
   .\.venv\Scripts\python.exe scripts/seed_demo.py
   .\.venv\Scripts\python.exe -m src.cli run-nightly --mode local --offline
   ```
4. **Start the local API server & React dashboard**
   ```powershell
   # Terminal 1 (Backend API on http://127.0.0.1:8000)
   .\.venv\Scripts\python.exe -m src.cli serve --port 8000

   # Terminal 2 (Dashboard on http://localhost:5173)
   cd dashboard
   npm install
   npm run dev
   ```
5. **Run the Ooty historical frost backtest**
   ```powershell
   .\.venv\Scripts\python.exe scripts/backtest_history.py
   ```

---

## AWS Deployment (SAM + Amplify)

> **Cost Safety:** Keep `DRY_RUN=true` and `ENABLE_REAL_DELIVERY=false` during testing to avoid Bedrock/Translate/Polly/SNS charges. Never commit `.env` or AWS credentials; use `AWS_PROFILE` and `AWS_REGION`.

### 1. Validate, Build & Deploy Backend
```bash
export AWS_PROFILE=default
export AWS_REGION=ap-south-1

sam validate
sam build
sam deploy --guided
```
Manual trigger of the nightly Step Functions workflow:
```bash
aws stepfunctions start-execution --state-machine-arn <StateMachineArn> --input '{}'
```

### 2. Deploy Dashboard to AWS Amplify
1. Push this repo to GitHub/GitLab/CodeCommit.
2. In AWS Amplify Console, connect the repository and set the app root to `dashboard`.
3. Set environment variable `VITE_API_BASE_URL` to the `ApiBaseUrl` output from `sam deploy`.
4. Build settings: `npm ci && npm run build`, output directory `dist`.

---

## Estimated Cost (20 Plots / Nightly Run)
See [docs/cost_estimate.md](docs/cost_estimate.md) for the full breakdown.
- **With `DRY_RUN=true`**: **~$0.00 / night** (within AWS Free Tier for Lambda/DynamoDB/Step Functions).
- **With `DRY_RUN=false` (Bedrock Haiku + Translate + Polly, cached in S3)**: **~$0.01 – $0.03 per nightly run** for 20 plots (excluding optional India DLT SMS/Connect).

---

## Teardown (Delete All AWS Resources)
```bash
# Empty the private S3 bucket first if objects were written, then delete stack:
aws s3 rm s3://<ArtifactsBucketName> --recursive
sam delete --stack-name <your-stack-name>
```
