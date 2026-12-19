# DawnReady

**Know before the starting line.** DawnReady tells the organisers of dawn outdoor events (college matches, 5K runs, cycling rides, treks, school sports days) whether to **Go, Hold or Stop** on foggy, smoggy winter mornings, and tells every participant before they leave home.

- **Live app:** https://main.d2cmngpdsjbqtz.amplifyapp.com
- **Live demo event (public page):** https://main.d2cmngpdsjbqtz.amplifyapp.com/e/akgd2wdc
- **Demo video:** _add YouTube link_

Built for **Winter Hacks 2026** (AWS Builder Center × WeMakeDevs), Dec 17–20, 2026.

---

## The problem

In North Indian winters, the hours between 5:30 and 7:00 AM have the densest fog and the worst air of the day. That is also when college tournaments, running clubs and trekking groups like to start.

- Organisers check a weather app and an AQI app, guess, and post in WhatsApp groups.
- Often they find out at the venue, after 40 people have already travelled there, that visibility is 50 m or the air is "Very Poor".

The gap is not data. It is **turning data into a timely, activity-specific decision and getting that decision to everyone**.

## What DawnReady does

| | |
|---|---|
| **Decides** | A transparent rules engine scores the venue's forecast against limits for the activity: a marathon is held to stricter air limits than a yoga session, and a cricket match to stricter visibility than a trek. "Sensitive-group mode" (children, asthma) tightens every limit. Every decision shows exactly which limit was crossed, by how much, and from which data source. |
| **Verifies on the ground (optional)** | Anyone at the venue can upload a photo: the organiser, a trusted marshal, or an early participant. **Amazon Rekognition** reads printed **DR-25 / DR-50 / DR-100 / DR-200** distance markers and fog/smog labels. The furthest readable marker gives a metre-level lower bound on visibility. When forecast and ground disagree, the ground wins and the console flags **"Forecast ≠ Ground"**. With no photo, the decision still runs and is labelled *forecast only*. |
| **Runs itself** | **EventBridge Scheduler** runs checks at T-3h, T-60, T-30 and T-0 in IST. A Hold automatically schedules a recheck every 30 minutes in the run-up to the start. |
| **Finds a better plan** | The **Start window** planner scores every hour from 4 to 11 AM at every venue (including indoor backups) and recommends a better start only when it is meaningfully better. One click moves the start and reschedules every check. |
| **Communicates** | A live mobile status page for WhatsApp groups. Announcements in **English, Hindi and Tamil**, with **Amazon Polly** audio for the ground PA. **Amazon SNS** email alerts on every status change. A QR poster for the gate and an add-to-calendar file. |
| **Listens to the crowd** | Participants tap "fog getting worse", "ground slippery" or "smoke nearby". Reports from several different networks trigger a fresh check. Crowd reports can only add caution and never turn the status to Go. |
| **Stays accountable** | Organiser overrides need a written reason and are shown publicly; a Stop cannot be overridden silently. Every assessment is kept, never overwritten. There is a post-event report and a drill mode for rehearsals, labelled as drills everywhere. |

## Rules decide. AI explains.

Safety decisions must be traceable, so **Amazon Bedrock never makes the decision.**

- The deterministic engine ([`backend/src/dawnready/rules.py`](backend/src/dawnready/rules.py)) decides.
- Bedrock (the Converse API with a forced tool-use JSON schema) writes the plain-language explanation, checklists, multilingual announcements and the "Ask DawnReady" copilot answers.
- Every model response is validated. It is **rejected** if the decision differs from the rules engine's, or if it contains unsafe advice (for example "masks make it safe" or breathing exercises).
- A deterministic template then takes over. Missing data is never treated as safe: it gives **Recheck**, never Go.

> **Models:**
> - Bedrock runs through APAC cross-region inference profiles, in this order: **Claude Haiku 4.5**, then **Amazon Nova Pro**, then **Amazon Nova Lite**, then a deterministic template.
> - On our new AWS account the Anthropic use-case approval was still pending during the hackathon, so the live app is currently served by **Amazon Nova Pro and Nova Lite**.
> - The AWS Trace panel shows which model, or the template, wrote each explanation.
> - The validator also strips any status emoji or label the model writes and rejects text that names a different decision. During testing it caught a model announcing "✅ GREEN" for a STOP.

## Architecture

```mermaid
flowchart LR
  subgraph Web["React app on AWS Amplify Hosting"]
    ORG[Organiser console]
    PUB[Public status page]
    CAP[Ground photo capture]
  end
  COG[Amazon Cognito] --> ORG
  ORG & PUB & CAP --> APIGW[API Gateway HTTP API<br/>JWT authorizer]
  APIGW --> API[Lambda: api]
  API --> DDB[(DynamoDB<br/>Events · Assessments · Observations · Crowd)]
  API --> SCH[EventBridge Scheduler<br/>one-time checks, Asia/Kolkata]
  SCH --> ASM[Lambda: assess]
  ASM --> OM[Open-Meteo weather + CAMS air quality]
  ASM --> RULES{{Rules engine}}
  RULES --> BR[Amazon Bedrock<br/>explain · translate]
  ASM --> DDB
  CAP -- presigned POST --> S3[(Amazon S3)]
  S3 -- ObjectCreated --> GC[Lambda: groundcheck]
  GC --> REK[Amazon Rekognition<br/>DetectLabels + DetectText]
  GC --> ASM
  DDB -- Stream: status changed --> NOTI[Lambda: notifier]
  NOTI --> POL[Amazon Polly] --> S3
  NOTI --> SNS[Amazon SNS email]
  API & ASM & GC & NOTI -.-> CW[CloudWatch Logs · Dashboard · X-Ray]
```

### Where AWS fits

| Service | What it does in DawnReady |
|---|---|
| **AWS Lambda** (4 functions, Python 3.13, arm64) | `api` (HTTP routes), `assess` (data, rules, advisory), `groundcheck` (S3 to Rekognition to reassess), `notifier` (status changes to Polly and SNS) |
| **Amazon API Gateway** (HTTP API) | REST API. A Cognito JWT authorizer protects organiser routes; public routes are rate-limited |
| **Amazon Cognito** | Organiser sign-up and sign-in |
| **Amazon DynamoDB** + **Streams** | Events, append-only assessment history, photo observations, crowd reports (TTL). A stream on Events drives notifications |
| **Amazon EventBridge Scheduler** | One-time `at()` checks per event in `Asia/Kolkata`, auto-rechecks, and the "check in 2 min" demo button. Schedules delete themselves after running |
| **Amazon S3** | Ground photos (browser uploads via presigned POST, size and type enforced) and Polly audio |
| **Amazon Rekognition** | `DetectLabels` (scene + image quality) and `DetectText` (DR marker ladder) for visibility classification |
| **Amazon Bedrock** | Explanations, checklists, EN/HI/TA announcements, copilot, post-event report, all validated against the rules |
| **Amazon Polly** | Neural Hindi and Indian-English audio announcements. Polly has no Tamil voice, so Tamil plays through the device's own text-to-speech where it is installed (common on Android) |
| **Amazon SNS** | One topic per event. The organiser can opt in at creation, invite participant emails from the console (with a confirmed or pending list), and participants can subscribe themselves on the public page. Every address confirms once through the AWS email |
| **Amazon Location Service** | Venue search in the wizard (Places `SearchText`, India-biased): finds stadiums, colleges, parks and grounds, not just cities |
| **AWS Amplify Hosting** | Serves the React app |
| **Amazon CloudWatch + AWS X-Ray** | Logs, the `dawnready-ops` dashboard, an error alarm, and traces on every function |
| **AWS CloudFormation** (SAM transform) | The whole backend is one template: [`infra/template.yaml`](infra/template.yaml) |

## Using it

1. **Organiser:** sign up, then **Plan an event**. The four steps are: name and time; activity and intensity; venue on a map plus up to 2 backups (mark indoor ones); headcount and sensitive-group mode.
2. DawnReady runs a first check immediately and schedules the rest. Share the **public link** or **QR poster**, and give the **trusted reporter link** to a marshal if you have one.
3. On the morning, watch the console, upload a ground photo if anyone is at the venue, and send the announcement to your WhatsApp groups.
4. **Participants** need no account. They open the link and see the status, reasons and what to do, can listen in Hindi, subscribe by email, or report conditions.

## Run and deploy it yourself

You need an AWS account (Lambda, DynamoDB, Scheduler, Rekognition, SNS, Polly, Cognito, Amplify; Bedrock optional), AWS CLI, Python 3.12+ with `boto3`, and Node 22+. The SAM CLI is not required.

```bash
bash scripts/deploy.sh                       # backend stack → scripts/.outputs.json
python scripts/gen_frontend_config.py        # writes frontend/src/aws-config.json
python scripts/deploy_frontend.py            # builds + deploys to Amplify Hosting
bash scripts/deploy.sh https://<your-amplify-url>   # point share links at the site
cd frontend && npm install && npm run dev    # local UI against the deployed API
cd backend && python -m pytest               # 37 engine + safety tests
python scripts/smoke.py --photo assets/samples/fog_dr25.jpg   # live end-to-end check
```

`scripts/smoke.py` and `scripts/seed_demo.py` read test-account passwords from the environment (`DR_SMOKE_PASSWORD`, `DR_DEMO_PASSWORD`) or a git-ignored `scripts/.secrets.json`.

## Data and honesty

- **Weather:** Open-Meteo forecast (best-match model blend): temperature, apparent temperature, humidity, dew point, wind, rain and visibility.
- **Air quality:** Open-Meteo Air Quality (CAMS) PM2.5 and PM10. DawnReady computes an **estimated India NAQI** with the CPCB breakpoints and labels it as modelled hourly data, not an official 24-hour station AQI.
- **Provenance:** every reading shows its source, grid-point distance and age.
- **Visibility is a proxy:** fog visibility from photos is a lower bound from markers, or a scene-based estimate with stated confidence. Dark or blurry photos are *inconclusive* and are never treated as evidence of good conditions.
- **Thresholds:** these are illustrative operating defaults for decision support, not medical limits. See [docs/SAFETY.md](docs/SAFETY.md).

## Repository map

```
backend/src/dawnready/   rules engine, NAQI, profiles, vision, Open-Meteo client, advisory, announcements, scheduler, planner, copilot
backend/src/handlers/    Lambda entry points: api, assess, groundcheck, notifier
backend/tests/           pytest (engine, NAQI, vision classifier, safety rules)
infra/template.yaml      the whole AWS stack
frontend/                React + Vite + TypeScript + Tailwind
scripts/                 deploy, smoke test, demo seed, synthetic test photos
docs/                    PLAN, ARCHITECTURE, SAFETY, DEMO_SCRIPT, original PROPOSAL
```

## AI tools used

As the hackathon rules require, we declare that this project was built with **Claude Code** (Anthropic's agentic coding tool), which we used for planning, implementation, testing and documentation, under the team's direction and review. Inside the product, **Amazon Bedrock** is the generative-AI service, used only for explanations and translations.

## Team Snowflake

| Member | WeMakeDevs |
|---|---|
| Sneha Manikandan (team leader) | @sneham |
| Jeikarthik Pandi | @jeikarthik |
| Melvin Denish L | @melvindenish |
| Ahamed Vifaaq | @ahamedvifaaq |

## Licence

MIT. Map tiles © OpenStreetMap contributors. Weather and air-quality data from Open-Meteo (CC BY 4.0) and Copernicus CAMS.
