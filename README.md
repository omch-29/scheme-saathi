# Scheme Saathi

Find the scholarships and government schemes you qualify for, in **English, Hindi and Marathi**.
Built for the Techfest 2026-27 Campus to Cloud Hackathon (sponsored by AWS).

Answer 10 simple questions and get a ranked list of schemes with the documents you need, how to apply,
the official link, a read-aloud button, a WhatsApp share button and a calendar reminder.
**No login. No personal data stored.**

## Architecture

```
Browser ──► CloudFront ──┬──► S3 (private bucket, static site)
                         └──► API Gateway (HTTP API) ──► Lambda (Python)
                                                          ├─► Amazon Translate (Hindi / Marathi)
                                                          └─► DynamoDB (two anonymous counters)
```

One CloudFront URL serves both the site and `/api/*`, so there is no CORS setup and the site is HTTPS by default.

## Run it locally (no AWS account needed)

```bash
python3 local_server.py        # open http://localhost:8000
python3 -m unittest discover -s tests -v
```

Locally, results stay in English (translation needs AWS credentials) and the stats counter stays at zero.

## Deploy to AWS

Prereqs: [AWS CLI](https://aws.amazon.com/cli/) and [SAM CLI](https://docs.aws.amazon.com/serverless-application-model/latest/developerguide/install-sam-cli.html), then `aws configure`.

```bash
./deploy.sh                    # defaults: stack scheme-saathi, region ap-south-1 (Mumbai)
```

It prints the live URL at the end. Check `<URL>/api/health` returns `{"ok": true, ...}`.

To remove everything afterwards: empty the bucket, then `sam delete --stack-name scheme-saathi --region ap-south-1`.

## Project layout

| Path | What it is |
|---|---|
| `backend/app.py` | Lambda handler: validation, eligibility engine, translation, stats |
| `backend/schemes.json` | Scheme dataset (rules, documents, links) |
| `frontend/index.html` | Single-page app (no build step) |
| `template.yaml` | AWS SAM template for all infrastructure |
| `tests/test_match.py` | Unit tests for the matching engine |
| `docs/` | Idea brief, build summary, demo script, submission checklist |

## Adding or fixing a scheme

Edit `backend/schemes.json`. Supported rules: `states`, `categories`, `gender`, `min_age`, `max_age`, `levels`,
`max_income`, `requires_minority`, `disability_min`, `requires_technical`, `min_percentage`, `requires_ex_serviceman_ward`.
Anything that cannot be checked automatically goes in `notes`, which are shown as "Check before applying".
Run the tests after editing.

## Important

Scheme rules change every year. Every entry must be verified against its official portal before use.
The app tells users to confirm details on the official site before applying.
