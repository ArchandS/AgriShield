# AgriShield Cost Estimate (20 Plots / Nightly Run)

Estimates assume `ap-south-1` (Mumbai) on-demand pricing with **S3 caching** enabled.

| Service | Usage per Nightly Run (20 plots) | Estimated Cost (USD) | Notes |
|---|---|---|---|
| **Open-Meteo API** | 20 forecast requests (cached by lat/lon/day) | $0.00 | Free non-commercial API, no key |
| **AWS Lambda** | ~81 invocations (256 MB, <1s each) | $0.00 | Covered by AWS Free Tier (1M req/mo) |
| **Step Functions** | ~105 state transitions | ~$0.0026 | Free Tier covers 4,000 transitions/mo |
| **DynamoDB (On-Demand)** | ~100 reads, ~20 writes | < $0.001 | Free Tier covers 25 GB & 25 WCU/RCU |
| **S3 (Private Bucket)** | ~20 small JSON/audio objects | < $0.001 | Cached across repeated demo runs |
| **Amazon Bedrock (Claude 3 Haiku)** | 20 calls × (~250 in / 80 out tokens) | ~$0.0033 | Capped via `BEDROCK_MAX_TOKENS=180` |
| **Amazon Translate** | ~20 × 300 chars = 6,000 chars | ~$0.09 (uncached) / ~$0.00 (cached) | Identical alerts hit S3 cache |
| **Amazon Polly** | ~20 × 300 chars = 6,000 chars | ~$0.024 (standard) / ~$0.00 (cached) | Fallback WAV used if `DRY_RUN=true` |
| **Amazon SNS / Connect** | Disabled by default (`ENABLE_REAL_DELIVERY=false`) | $0.00 | Simulator is default |

### Summary
- **`DRY_RUN=true` (recommended for hackathon/testing)**: **~$0.00 / nightly run**.
- **`DRY_RUN=false` (uncached first run, 20 plots)**: **~$0.12** (~$0.01–$0.03 on subsequent cached runs).
- **Monthly (30 nights, `DRY_RUN=false`, cached)**: **< $1.50 / month**.
