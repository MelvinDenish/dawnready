# DawnReady: context for Claude sessions

**Read this first in every new chat.**
- Full plan: [docs/PLAN.md](docs/PLAN.md)
- Original idea doc: [docs/PROPOSAL.md](docs/PROPOSAL.md)

## What this is
DawnReady is our **Winter Hacks 2026** entry (AWS Builder Center × WeMakeDevs). It's an outdoor-event readiness platform for foggy, smoggy Indian winter mornings. It gives one of four decisions: **GREEN / DELAY / STOP / REASSESS**. The decision comes from:
- a deterministic rules engine
- live Open-Meteo weather and air-quality data, with an estimated CPCB NAQI
- an optional ground photo checked by Rekognition
- crowd reports

Around the decision it adds:
- a Bedrock explanation and multilingual announcements
- automatic EventBridge Scheduler checks
- SNS and Polly communication
- a public page that can be shared on WhatsApp

## Hard constraints
- **Deadline:** the form closes at **midnight IST, Sun Dec 20, 2026**. Our own cutoff is **Dec 20, 20:00 IST**. Claude's work is handed to the team by 18:00.
- **Repo:** public repo `MelvinDenish/dawnready`. The repo's history must fall within the event dates (Dec 17–20), so commit often.
- **Submission:** public repo, a YouTube demo **under 3 minutes**, and a writeup covering the problem, the build, where AWS fits, and **the AI tools used** (Claude Code). AWS must be *shown working in the video*.
- **Safety principle:**
  - Bedrock **never decides**. The rules engine decides and Bedrock explains, and its output is rejected if it contradicts the decision.
  - Missing or stale environmental data gives REASSESS, never GREEN. A missing photo is fine: the result is labelled "forecast-only".
  - An unverified (crowd) photo can only add caution.
  - Never suggest masks or breathing exercises as a way to make strenuous exercise safe.
- **No ground volunteer is required.** GroundCheck is an optional confidence booster. A photo can come from the organizer, a trusted reporter link, or the crowd.

## Environment
- **OS and shell:** Windows 11. The Bash tool is Git Bash.
- **Toolchain:** Node 22, Python 3.14 locally. Lambdas run **python3.13** and use only the standard library plus boto3.
- **AWS:**
  - CLI **v1**. **No SAM CLI and no CDK.**
  - IaC is `infra/template.yaml`, using the SAM transform, deployed with `aws cloudformation package` and `aws cloudformation deploy --capabilities CAPABILITY_IAM CAPABILITY_NAMED_IAM CAPABILITY_AUTO_EXPAND` (see `scripts/deploy.sh`).
  - Account 017851678997, IAM user `Melvindenish` (PowerUserAccess + IAMFullAccess), region **ap-south-1**.
- **Bedrock:**
  - The model is set by the env var `BEDROCK_MODEL_ID`.
  - Primary is Claude Haiku via an inference profile, with Amazon Nova Lite as fallback, then deterministic template text as the last resort.

## Layout
- `backend/src/dawnready/`: the pure logic. `aqi`, `profiles`, `rules`, `vision`, `advisory`, `envdata`, `store`, `schedule`, `announce`.
- `backend/src/handlers/`: the Lambda entry points. `api`, `assess`, `groundcheck`, `notifier`, `planner`, `copilot`.
- `backend/tests/`: pytest. Run with `cd backend && python -m pytest`.
- `infra/template.yaml`: Cognito, HTTP API, Lambdas, DynamoDB tables (Events with a stream, Assessments, Observations, CrowdReports, Announcements), S3, scheduler role.
- `frontend/`: React, Vite, TS and Tailwind, hosted on Amplify (manual zip deploy via `scripts/deploy_frontend.sh`).
- `docs/`: PLAN, PROPOSAL, ARCHITECTURE, DEMO_SCRIPT, SAFETY.

## Tasks only the team can do
- the Bedrock use-case form, if Anthropic models are gated
- fog and clear venue photos
- confirming the SNS email subscription
- recording the video and uploading it to YouTube
- Builder Center student verification
- the submission form

## Status log (update as you go)
- 2026-12-18 23:15 IST: Phase 0 started. Docs saved, repo initialised.
- 2026-12-19 00:15 IST — Backend LIVE in ap-south-1 (stack `dawnready`). Verified E2E: create event → 4 EventBridge checkpoints, scheduler fires assess Lambda, Rekognition GroundCheck (synthetic fog photo → DR-25 → STOP + Forecast≠Ground), DynamoDB Stream → notifier → Polly EN/HI + SNS email. Bedrock BLOCKED (account quota 0 / Anthropic form not submitted) → deterministic templates active; flips on automatically once access lands.
  - Deploy: `bash scripts/deploy.sh [AppUrl]` (builds Lambda zip via scripts/build_lambda.py; outputs → scripts/.outputs.json)
  - Smoke: `PYTHONIOENCODING=utf-8 python scripts/smoke.py --photo assets/samples/fog_dr25.jpg`
  - Logs: `python scripts/logs.py <api|assess|groundcheck|notifier> [minutes]`
  - Synthetic test photos: `python scripts/make_samples.py` → assets/samples/{clear_markers,haze_dr100,fog_dr25,dark}.jpg
- 2026-12-19 02:00 IST: Frontend LIVE on Amplify: https://main.d2cmngpdsjbqtz.amplifyapp.com (app d2cmngpdsjbqtz). Demo organiser `demo-organiser@dawnready.app` (password in gitignored scripts/.secrets.json). Demo event `akgd2wdc` (Delhi football, Dec 20 06:00). Re-seed before recording: `python scripts/seed_demo.py && python scripts/deploy_frontend.py`.
  - Bedrock: 2 quota increase requests PENDING (Haiku 4.5 cross-region RPM/TPM, ap-south-1). Template order: in. → global. Haiku → apac Nova Lite → deterministic templates. If still blocked by midday Dec 20, consider `EXTRA_PARAMS="BedrockEnabled=false" bash scripts/deploy.sh <url>`.
  - Docs written: README (submission writeup), docs/ARCHITECTURE.md, docs/SAFETY.md, docs/DEMO_SCRIPT.md.
  - Frontend deploy: `python scripts/deploy_frontend.py` (auto-cancels stuck jobs).
- 2026-12-19 08:30 IST: **Bedrock LIVE** — account quota restored (requests CASE_CLOSED). Nova Pro/Lite work via apac.* profiles; Claude Haiku still needs the Anthropic use-case form (user task). Chain: in.haiku → apac.nova-pro → apac.nova-lite → template. NOTE `cloudformation deploy` reuses old params → deploy.sh now passes BedrockModelIds explicitly. Announcement validator canonicalises the status emoji + rejects contradictions. Daily `dawnready-roll-demo` schedule (12:00 IST) keeps demo events on the next dawn. Event horizon capped at 4 days (CAMS AQ limit).
- Team: **Snowflake** (WeMakeDevs team code 4TB8AS) — Sneha Manikandan (leader, @sneham), Jeikarthik Pandi (@jeikarthik), Melvin Denish L (@melvindenish, the user), Ahamed Vifaaq (@ahamedvifaaq). README Team section filled.
- 2026-12-19 ~13:00 IST: Copilot = guided (draft→Bedrock polish w/ polish_ok) for known intents + open mode (Bedrock answers from full context, grounded_errors() sentence checker, 1 retry, else fallback). Tamil device voice removed (Polly has no Tamil). Legacy feed text migrated (scripts/migrate_feed.py). Security pass: CSP+headers on Amplify (deploy_frontend.py sets them), CORS locked to AppUrl+localhost, API throttling, scheduler IAM scoped, hmac token compare, copilot 150/day quota. See docs/SAFETY.md "Security measures".
