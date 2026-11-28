# Build Summary: Scheme Saathi

## AWS services used, and why

| Service | Role | Why this choice |
|---|---|---|
| **Amazon S3** | Hosts the static website in a private bucket | Cheap, durable, no server to manage |
| **Amazon CloudFront** | HTTPS front door for the site and `/api/*` | One URL for everything, fast delivery across India, no CORS setup, bucket stays private via Origin Access Control |
| **Amazon API Gateway (HTTP API)** | Public API: `POST /api/match`, `GET /api/stats`, `GET /api/health` | Lowest-cost API option, native Lambda integration |
| **AWS Lambda (Python 3.12)** | Eligibility engine, validation, translation calls | Pay-per-request, scales to zero, fits the Free Tier |
| **Amazon Translate** | Translates results into Hindi and Marathi | Real machine translation instead of hard-coding every sentence; new schemes are translated automatically |
| **Amazon DynamoDB (on-demand)** | Two anonymous counters (checks run, schemes matched) | Serverless and near-free; shows impact without storing personal data |
| **AWS CloudFormation / SAM** | Entire stack defined in `template.yaml` | Reproducible one-command deploy (`./deploy.sh`) |
| **IAM** | Least-privilege role for Lambda | Only `translate:TranslateText` and access to the one table |

## Key design decisions

1. **Rule engine instead of an LLM for eligibility.** Eligibility must be predictable and explainable; the rules are
   transparent and unit-tested (12 tests). Machine translation is used only for wording, never for deciding who qualifies.
2. **Unknown is not "no".** If a user leaves a field blank the scheme is shown as "Add details to confirm" instead of being hidden.
3. **No personal data stored.** Requests are processed in memory; DynamoDB holds only counters.
4. **Same-origin API through CloudFront.** The frontend calls `/api/...`, so no environment-specific URLs are baked into the code.
5. **Batched translation and caching.** Strings are sent to Translate in batches and cached per Lambda container to keep latency and cost low.
6. **Zero-build frontend.** One HTML file with vanilla JavaScript loads fast on low-end phones.
7. **Browser-side voice and calendar.** Read-aloud uses the browser's speech synthesis; reminders are generated as `.ics` files, so there is no extra backend cost.

## Free Tier fit

Lambda, API Gateway, DynamoDB, S3, CloudFront and Translate all have Free Tier allowances that are far above what a hackathon demo needs.
Set an AWS Budget alert (for example Rs 100) as a safety net.

## Development process

- Identified the problem from everyday campus experience and the hackathon theme of scholarships and government portals.
- Curated a starter dataset of 18 central and Maharashtra schemes, each with rules, documents, how-to-apply steps and an official link.
- Built and unit-tested the matching engine locally, then the API handler and a local server.
- Built the three-language frontend with read-aloud, WhatsApp share and calendar reminders.
- Wrote the SAM template and deployed it to the Mumbai region (ap-south-1).

## Known limitations

- Dataset is a starter set; each entry must be re-verified against its official portal and expanded.
- Rules are simplified (for example, percentile cut-offs and seat limits are shown as notes, not checked).
- Translation is machine-generated; scheme names are shown in English too so users can search the official portal.
