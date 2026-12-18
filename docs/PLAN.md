# DawnReady: complete build plan for Winter Hacks 2026 (AWS × WeMakeDevs)

## 1. Context
- **Event:** Winter Hacks 2026, run by WeMakeDevs × AWS Builder Center.
  - Theme: winter and the festive season.
  - Dates: Dec 17 to 20. The clock started Dec 17 at 08:00 IST, and the form closes at **midnight IST, Sun Dec 20**.
- **Time left:** it is Dec 18, about 22:45 IST, so roughly 49 hours. **Our cutoff is Dec 20, 20:00 IST.**
- **Rules that shape the plan:**
  - The project must be new code, and repo history must match the event dates (otherwise disqualification).
  - We need a public repo, a YouTube video **under 3 minutes**, and a writeup covering the problem, the build, where AWS fits, and **the AI tools used**.
  - AWS must be *shown working in the video*. Naming it in the writeup is not enough.
- **Judging criteria (unweighted):**
  1. Idea & impact
  2. Built on AWS
  3. Design & usability
  4. Execution ("does it work")
  5. Demo video
- **Goal:** a **competition-winning, fully functional product**, not an MVP. DawnReady turns winter fog and smog into clear operating decisions for outdoor events:
  - GREEN / DELAY / STOP / REASSESS
  - the *best time to start*
  - the *best venue to use*
  - *ready-to-send multilingual announcements*

  Each decision is backed by live data, ground-photo verification and crowd signals, and communicated automatically to participants.
- **Why we can win:** the organisers' own sample ideas ("Fog Mode", "Clear Air Window") are single-feature apps. DawnReady is a complete event-operations system: forecast, ground truth, decision, then communication. It uses about 13 AWS services in an event-driven architecture that the video can show live.
- **Ownership:** Claude builds everything end to end. The user handles only the human-only tasks (section 13).

## 2. Decisions already made
- **Region:** `ap-south-1` (Mumbai).
- **IAM:** Claude attaches `PowerUserAccess` to IAM user `Melvindenish`. Combined with the existing IAMFullAccess, that's enough to create roles.
- **Repo:** public `MelvinDenish/dawnready`, created immediately after approval, with frequent commits.
- **Team and video:** this is a team entry, and the team records the video from `docs/DEMO_SCRIPT.md`, which Claude writes.
- **Environment:**
  - Workspace is empty.
  - Toolchain: Node 22.20, Python 3.14, git, gh (logged in), AWS CLI v1.46.
  - **No SAM CLI or CDK.** We deploy a SAM-transform template with `aws cloudformation package` and `deploy`.

---

## 3. Product: feature set (tiered)

### P0: Core product (must ship, fully working)

| # | Feature | What it does |
|---|---|---|
| F1 | **Organizer accounts** | Amazon Cognito sign-up and sign-in. The dashboard lists all of the organizer's events with live status chips. |
| F2 | **Event creation wizard** | Four steps: (1) basics: name, date, start time, duration; (2) **activity profile**: football, marathon/5K, cycling, trekking, cricket, school PT/sports day, yoga/walkathon, each with intensity; (3) **venue on a map**: search or click, with up to 2 **backup venues**; (4) audience: expected headcount, **sensitive-group mode** for kids, elderly or asthma-prone participants, which tightens the thresholds. |
| F3 | **Environmental intelligence** | Hourly Open-Meteo data per venue: temperature, apparent temperature, RH, dew-point spread (a fog-likelihood proxy), wind, **visibility**, precipitation, PM2.5 and PM10. **CPCB NAQI** is computed from the official breakpoints and shown with its category, dominant pollutant and colour. Every reading carries its source, model, grid distance, timestamp and freshness. |
| F4 | **Deterministic risk engine** | Scores 5 dimensions (Air, Visibility, Weather/Thermal, Activity load, Data confidence) per activity and sensitivity profile. It returns a **decision**, a **readiness score from 0 to 100** (for display only), the **rule trace** (rule ID, threshold, observed value) and a confidence level. Missing or stale data gives REASSESS, never GREEN. A poor photo counts as inconclusive. |
| F5 | **Automated scheduling** | EventBridge Scheduler creates one-time schedules: **T-3h preview**, **T-60 min**, **T-30 min decision** and **T-0 confirm**, in the `Asia/Kolkata` timezone. A DELAY or REASSESS result automatically schedules a **reassessment in 30 minutes**. There's also a "Run test schedule in 2 min" button for the demo. |
| F6 | **GroundCheck: visual verification (optional, see 3.1)** | Anyone who's at the venue can upload a photo: the organizer, a coach, a marshal or an early participant. A guided capture page gives instructions. The photo goes to S3 through a presigned POST. An S3 event triggers Rekognition `DetectLabels` (GENERAL_LABELS + IMAGE_PROPERTIES) and `DetectText`. **The reference-marker ladder:** printable "DR-25 / DR-50 / DR-100 / DR-200 m" signs, plus traffic-cone labels; the furthest readable marker gives a visibility lower bound. Combined with contrast, sharpness and brightness, this gives `clear`, `reduced`, `severely_obscured` or `inconclusive`, with a confidence level. |
| F7 | **Forecast vs. ground discrepancy alert** | When the ground observation disagrees with the forecast (for example, forecast visibility 2 km but ground below 50 m), the result is flagged. The **ground observation wins** for visibility, and the console shows a "Forecast ≠ Ground" badge. |
| F8 | **Bedrock advisory** | The Converse API with a forced tool-use JSON schema returns: a plain-language summary, reasons, an **activity-specific organizer checklist**, a **participant checklist** and a **sensitive-group note**. Output is validated against the schema, and any output that contradicts the rules decision is rejected (falling back to template text). It never prescribes medical or breathing workarounds. |
| F9 | **Public readiness page** | Mobile-first, opened from WhatsApp. It shows a big status, countdown, next reassessment time, reasons, participant checklist, live conditions with freshness, the latest ground photo, and the status timeline. It auto-refreshes every 20 seconds, with share-to-WhatsApp and add-to-calendar. |
| F10 | **Audit trail & history** | Assessments are append-only. Each one stores its inputs, rule trace, decision, advisory, model ID and trigger (scheduler, manual, photo or crowd). Charts show AQI and visibility per assessment. |
| F11 | **Status-change notifications** | A DynamoDB Stream triggers a notifier Lambda that publishes to the event's **SNS topic**. Participants subscribe by email from the public page. The organizer sees each status flip in a live activity feed. |

### 3.1 Is a ground volunteer required? **No.** GroundCheck is an optional confidence booster
- **Without any photo, DawnReady still works fully.** The decision comes from live forecast and air-quality data, the activity profile and crowd reports.
  - The assessment is labelled **"Forecast-only: ground not verified"** with *medium* confidence, and the public page says so.
  - A missing photo **never** triggers REASSESS on its own. Only missing or stale *environmental* data does that.
  - Without a photo, visibility rules use forecast visibility plus the fog-likelihood flag. When the fog flag is on, the result leans conservative: a DELAY rather than a GREEN.
- **When someone does upload a photo,** the ground observation takes priority for visibility, and confidence goes up to *high*. This is also where the "Forecast ≠ Ground" catch comes from.
- **There's no need for a dedicated volunteer.** Three ways a photo arrives:
  1. **The organizer** uploads from their own console. This is the default, and it's what the demo shows.
  2. **Trusted reporter link**, optional. The organizer can share it with a coach or marshal. No login is needed, and these uploads are marked *trusted*.
  3. **Crowd photo request.** When fog is likely, or at T-45, the public page and the SNS email ask "Arriving early? Upload a quick photo of the ground." Participant photos are rate-limited, marked *unverified*, and run through the same quality gate. They can push a status *toward caution*, to DELAY or STOP, but can **never** make it GREEN.
- **Reference markers are optional too.** With no markers in the picture, the vision classifier falls back to Rekognition's image properties (contrast, sharpness, brightness) plus scene labels such as Fog, Mist, Smog and Haze. It then returns `reduced` or `severely_obscured` with lower confidence, or `inconclusive`. Markers simply give a metre-level lower bound.

### P1: Winning differentiators (planned and built after P0 is green)

| # | Feature | What it does |
|---|---|---|
| F12 | **Dawn Window Planner** | Scores each 30-minute slot from 04:00 to 11:00 with the same rules engine on forecast data. It recommends the **best start window**, for example: "Shift to 07:30: PM2.5 falls 38%, fog lifts. Readiness 41 → 78." It's shown as a timeline heat-strip, and the organizer can accept a new time with one click, which reschedules everything. |
| F13 | **Backup-venue ranking** | Scores every venue for the same window, so the organizer can switch venue when the primary one is STOP. |
| F14 | **Multilingual announcement composer** | Bedrock drafts a WhatsApp-ready message in **English, Hindi and Tamil** (extensible) for the current status. The organizer edits it and sends it with one tap through a `wa.me` deep link. The text is also published on the public page. |
| F15 | **Voice announcements** | **Amazon Polly** generates an MP3 of the announcement in English (Indian accent) and Hindi. It plays on the public page for accessibility and ground PA use, and is cached in S3. |
| F16 | **Crowd reports** | Participants and marshals tap quick reports ("Fog worsening", "Improving", "Rain started", "Ground slippery", "Smoke/burning nearby"). Reports have time decay and per-device rate limits, and are supplementary signals only. When they reach a threshold, the system re-runs the assessment and asks for a new GroundCheck. They never turn a status GREEN. |
| F17 | **Organizer override with accountability** | The organizer can mark "Proceed anyway" only on a DELAY result, and must give a reason. The override is logged and shown publicly. **A STOP cannot be overridden silently**; it requires an explicit public acknowledgement banner. |
| F18 | **Ask DawnReady (organizer copilot)** | A chat panel where answers are grounded in the event's latest assessment JSON. It handles questions like "Can we switch to a 5K?" or "What if we start at 8?" When it is asked "what if", it calls the rules engine as a tool, so answers stay consistent with deterministic decisions. |
| F19 | **Printables** | (a) A **QR poster** for the venue gate or notice board that links to the public page. (b) A **Marker kit PDF** with the DR-25/50/100/200 signs and a setup diagram. Both are generated client-side with print CSS. |
| F20 | **Post-event report** | Bedrock summarises the morning: timeline, decisions, conditions and photos. It can be downloaded as a shareable page, for college sports committees and records. |

### P2: Only if time remains
- **F21:** a **CloudWatch dashboard and alarms**, with **X-Ray tracing**, so the video can show the service map.
- **F22:** the **route-level check** for marathon or cycling, which samples conditions at points along a drawn route.
- **F23:** a **PWA install** with offline last-known status.
- **F24:** **Amazon Location Service** maps and geocoding, replacing the default Leaflet/OSM and Open-Meteo geocoding (more AWS surface).

**Cut order if we fall behind:** P2, then F20, F18, F15, F19, then F13. F12 (Dawn Window), F14 (multilingual) and F16 (crowd) are the last P1 items to cut. **Never cut** F5, F6, F8 or F9: they're the demo.

---

## 4. User flows

### 4.1 Organizer (college sports secretary, running-club lead)
1. **Sign up or in.** They land on a hero page explaining the 6 AM problem, with a live demo event, then sign up with Cognito.
2. **Create the event.** In the wizard they enter "Inter-college Football, Dec 20, 06:00, 90 min", choose Football (high intensity), pin JLN Stadium Delhi, add a backup indoor venue, turn sensitive mode on, and submit.
3. **Receive the links.** The confirmation screen shows the **public link, volunteer link, QR poster and marker kit**, plus the scheduled checks (T-3h, T-60, T-30, T-0).
4. **Night-before preview (T-3h or manual).** The console shows a preliminary status. The **Dawn Window** says "Best start 07:30." The organizer can accept the new time or keep it.
5. **T-30 automatic decision.** The Scheduler fires the assessment, and the status becomes, for example, **DELAY**.
   - The console shows the reasons and rule trace, the advisory and checklist, and the forecast-vs-ground state.
   - The activity feed shows "Notified 46 subscribers."
6. **Ground verification.** If the volunteer's photo shows only the DR-25 marker readable, visibility is **severely_obscured**. The decision is re-run and becomes **STOP**, with a discrepancy badge.
7. **Communicate.** The organizer opens the Announcements tab, picks the Hindi and English drafts, and sends them via WhatsApp. The Polly audio is ready for the ground PA.
8. **Reassess.** An automatic follow-up runs at +30 min. The new photo shows DR-100 readable and AQI improving, so the status goes **DELAY**, then **GREEN** at 07:30.
9. **Wrap up.** The organizer generates the post-event report.

### 4.2 Ground reporter (optional: the organizer, a trusted marshal or coach, or any early participant)
1. **Ways in:** the organizer taps "GroundCheck" in their own console, a marshal opens the trusted-reporter link, or a participant taps "Upload a ground photo" on the public page. All of these work on mobile without login, except the organizer's console.
2. A guided screen shows: "Stand at the DR observation point, face the marker line, hold the phone steady."
3. They capture the photo (camera input) and can add a note.
4. Upload progress shows. Within about 5 seconds the result appears: the readable markers are highlighted, a visibility class and confidence are shown, and an "Updated event status" link appears.
5. If the result is inconclusive (dark or blurry), the page asks them to retake the photo with tips.

### 4.3 Participant (player, runner, parent)
1. They tap the WhatsApp link and land on the public page with a **huge status**, countdown and one-line summary.
2. They can switch language (EN, HI, TA) and play the audio announcement.
3. The "What should I do?" checklist includes a note for **sensitive participants** (asthma or kids).
4. They can subscribe by email for status changes (SNS) or add the event to their calendar.
5. At the venue, they can tap a crowd report such as "Fog worsening."
6. The page auto-refreshes, and status changes animate in.

---

## 5. System architecture (AWS)

```mermaid
flowchart LR
  subgraph Client["React app on Amplify Hosting"]
    ORG[Organizer console]:::c
    VOL[Volunteer capture]:::c
    PUB[Public readiness page]:::c
  end
  COG[Cognito User Pool] --> ORG
  ORG & VOL & PUB --> APIGW[API Gateway HTTP API<br/>JWT authorizer for organizer routes]
  APIGW --> API[Lambda: api]
  API --> DDB[(DynamoDB<br/>Events · Assessments · Observations · CrowdReports)]
  API --> SCH[EventBridge Scheduler<br/>one-time at() schedules, Asia/Kolkata]
  API --> S3P[S3 presigned POST]
  SCH --> ASM[Lambda: assess]
  ASM --> OM[Open-Meteo Forecast + Air Quality]
  ASM --> RULES[Rules engine]
  RULES --> BR[Amazon Bedrock<br/>Converse + tool schema]
  ASM --> DDB
  VOL --> S3[(S3 ground-photos)]
  S3 -- ObjectCreated --> GC[Lambda: groundcheck]
  GC --> REK[Amazon Rekognition<br/>DetectLabels + DetectText]
  GC --> DDB
  GC -- invoke --> ASM
  DDB -- Stream: status change --> NOTI[Lambda: notifier]
  NOTI --> SNS[SNS topic per event → email]
  NOTI --> POLLY[Amazon Polly → S3 audio]
  NOTI --> BR
  ALL[All Lambdas] -.-> CW[CloudWatch Logs / Metrics / X-Ray]
  classDef c fill:#fde68a,stroke:#b45309
```

**AWS services and their roles (13):**

| Service | Role |
|---|---|
| **Lambda** | api, assess, groundcheck, notifier, planner, copilot |
| **API Gateway HTTP API** | REST surface, with a JWT authorizer on organizer routes |
| **Cognito** | Organizer authentication |
| **DynamoDB** (+ Streams) | Events, history, observations, crowd reports; the stream drives notifications |
| **EventBridge Scheduler** | Pre-event checks and auto-reassessments |
| **S3** | Ground photos (presigned), Polly audio, reports |
| **Rekognition** | Scene labels, image quality, marker text |
| **Bedrock** | Advisory, multilingual announcements, copilot, report |
| **SNS** | Participant email alerts |
| **Polly** | Voice announcements |
| **Amplify Hosting** | Frontend |
| **CloudWatch / X-Ray** | Logs, metrics, traces, dashboard |
| **IAM / CloudFormation** | Least-privilege roles, single-template IaC |

**Bedrock models:**
- Primary: Claude Haiku 4.5 through the APAC or global inference profile.
- Fallback: Amazon Nova Lite, which doesn't need the use-case form.
- Last resort: deterministic template text.
- The model ID is configured through an environment variable.

---

## 6. Data flows

**DF-1: Create event**
1. The organizer submits the wizard to `POST /events` (Cognito JWT).
2. The api Lambda validates the input and writes `Events` (status `SCHEDULED`, organizer and volunteer tokens).
3. It creates an SNS topic `dawnready-evt-{id}`.
4. It creates 4 Scheduler `at()` schedules, targeting `assess` with `{eventId, trigger}` and `ActionAfterCompletion: DELETE`.
5. It runs an immediate **preview assessment** asynchronously.
6. It returns the event plus the links.

**DF-2: Scheduled or manual assessment (the core pipeline)**
1. The Scheduler, `POST /reassess`, a GroundCheck or the crowd threshold invokes `assess(eventId, trigger)`.
2. `assess` fetches Open-Meteo forecast and air quality for the venue. Both calls run in parallel, with a timeout and one retry.
3. It normalises the data: picks the hour nearest the start time, computes the NAQI sub-indices and freshness, and loads the **latest ground observation from the last 45 minutes** and the **crowd-signal aggregate from the last 30 minutes**.
4. `rules.evaluate(profile, sensitivity, env, ground, crowd)` returns the decision, score, rule trace and confidence.
5. `advisory.generate(...)` calls Bedrock and validates the output. On a mismatch or failure it uses the template.
6. It writes an **Assessment** record (append-only), then updates `Events.status`, `latestAssessmentId` and `nextCheck`.
7. If the result is DELAY or REASSESS and the event hasn't ended, it creates a `+30 min` schedule.
8. If the status changed, the DynamoDB Stream fires DF-4.

**DF-3: GroundCheck**
1. The capture page calls `POST /events/{id}/groundcheck/presign`. It authenticates with the organizer JWT, a trusted-reporter token, or the public path, which is rate-limited and tagged as unverified. It gets back a presigned POST with a 10 MB limit and an image content type.
2. The browser uploads directly to `s3://photos/{eventId}/{obsId}.jpg`.
3. The S3 `ObjectCreated` event triggers the `groundcheck` Lambda, which calls Rekognition DetectLabels (labels + image properties) and DetectText.
4. `vision.classify()` runs a quality gate (brightness, sharpness, contrast). It then matches markers (DR-xx text plus cone labels) and computes the visibility class, confidence and lower-bound metres.
5. It writes the **Observation** and invokes `assess(trigger=groundcheck)`, which goes through DF-2.
6. The volunteer page polls `GET /observations/{obsId}` and shows the result with marker boxes drawn from the Rekognition bounding boxes.

**DF-4: Status change and communication**
1. The DynamoDB Stream on `Events` detects a status change (old ≠ new) and triggers the `notifier`.
2. The notifier calls Bedrock for multilingual announcements (EN, HI, TA). Polly then produces EN and HI MP3s to S3.
3. It publishes to the SNS topic (email subscribers) and appends to the event's activity feed.
4. The public and organizer pages pick up the new status on their next poll.

**DF-5: Public read path**
1. `GET /public/events/{id}` (no auth) returns a sanitised view: status, summary, reasons, participant checklist, readings and freshness, the latest photo (presigned GET), timeline, announcements and audio URLs.
2. It's cached for 15 seconds.

**DF-6: Crowd report**
1. `POST /public/events/{id}/reports` carries a type and a device hash. It's rate-limited to 1 per type per device per 10 minutes, and the record has a 6-hour TTL.
2. The aggregate is weighted by time decay. Crossing the threshold triggers `assess(trigger=crowd)` and an organizer alert asking for a fresh GroundCheck.

**DF-7: Dawn Window and venue planner**
1. `GET /events/{id}/window` fetches the hourly series from 04:00 to 11:00 for every venue.
2. It runs the rules engine per 30-minute slot and returns a slot × venue score grid with the best recommendation.
3. Accepting a new time (`PATCH /events/{id}`) moves `startTime`, deletes the old schedules and creates new ones.

---

## 7. Risk engine specification (deterministic, traceable)
- **AQI:**
  - Compute the NAQI sub-indices for PM2.5 and PM10 from the CPCB breakpoints. The bands are Good, Satisfactory, Moderate, Poor, Very Poor and Severe.
  - The overall AQI is the maximum sub-index, and the dominant pollutant is recorded.
  - It's labelled "Estimated NAQI from modelled PM (CAMS via Open-Meteo); 1-hour values, not a 24-hour official AQI."
- **Activity profiles** are held in config: `profiles.py`. Each holds intensity, duration and visibility thresholds (DELAY and STOP in metres), AQI bands (DELAY and STOP), and a thermal range. These values are illustrative and documented as such, for example:

  | Activity | Vis. DELAY / STOP | AQI DELAY / STOP (std) | Sensitive mode |
  |---|---|---|---|
  | Football (high) | <300 m / <100 m | Poor / Very Poor | one band stricter |
  | Marathon/5K (high, long) | <500 m / <150 m | Moderate+ long duration / Poor | one band stricter |
  | Cycling (road) | <800 m / <200 m | Poor / Very Poor | stricter |
  | Trekking | <200 m / <50 m | Poor / Severe | stricter |
  | Yoga/walk (low) | <100 m / <30 m | Very Poor / Severe | stricter |
- **Precedence:**
  1. Data-confidence failure gives REASSESS.
  2. Any STOP rule gives STOP.
  3. Any DELAY rule gives DELAY.
  4. Otherwise GREEN, worded as "no configured critical risk detected".
- **No ground photo:** this is not an error. Confidence is set to *medium*, the result is labelled "Forecast-only", and the fog flag makes the rules lean conservative.
- **Unverified (crowd) photos:** these can only add caution. They can never move a status toward GREEN.
- **Visibility source priority:** a fresh trusted ground observation, then an unverified one (caution only), then forecast visibility. When the dew-point spread is under 1 °C with RH above 95% and low wind, a fog-likelihood flag is added.
- **Thermal:** an apparent temperature below a profile minimum, or heavy precipitation, adds DELAY.
- **Readiness score** = 100 minus weighted dimension penalties. It's for display only and never drives the decision.
- **Output:** every assessment stores `ruleTrace: [{ruleId, dimension, observed, threshold, effect}]` and `sources: [{name, model, gridDistanceKm, observedAt, ageMin}]`.

---

## 8. Data model (DynamoDB, on-demand)

| Table | Keys | Notable attributes |
|---|---|---|
| `Events` | PK `eventId`; GSI `organizerId`+`startTime` | name, activity, intensity, durationMin, sensitive, venues[{name,lat,lon,primary}], startTime (ISO +05:30), status, score, latestAssessmentId, nextCheck, schedules[], snsTopicArn, volunteerTokenHash, override{by,reason,at}, feed[] (last 50) — **Stream enabled** |
| `Assessments` | PK `eventId`, SK `ts#assessmentId` | trigger, env snapshot, ground ref, crowd agg, decision, score, confidence, ruleTrace, sources, advisory{summary,reasons,orgChecklist,participantChecklist,sensitiveNote}, modelId, latencyMs |
| `Observations` | PK `eventId`, SK `ts#obsId` | s3Key, uploaderRole, quality{brightness,sharpness,contrast}, labels[], markersSeen[], visibilityClass, lowerBoundM, confidence, rekognitionRaw (trimmed) |
| `CrowdReports` | PK `eventId`, SK `ts#id` | type, deviceHash, TTL |
| `Announcements` | PK `eventId`, SK `ts#lang` | status, text, audioKey |

---

## 9. API surface (HTTP API)

| Method | Path | Auth | Purpose |
|---|---|---|---|
| POST | `/events` | Cognito | Create event, schedules, SNS topic, preview |
| GET | `/events` | Cognito | List my events |
| GET / PATCH / DELETE | `/events/{id}` | Cognito | Detail, edit time or venue (reschedules), cancel |
| POST | `/events/{id}/reassess` | Cognito | Manual assessment |
| POST | `/events/{id}/test-schedule` | Cognito | Scheduler run in 2 minutes (demo) |
| GET | `/events/{id}/history` | Cognito | Assessments timeline |
| GET | `/events/{id}/window` | Cognito | Dawn Window and venue grid |
| POST | `/events/{id}/override` | Cognito | DELAY to proceed with a reason; STOP needs an acknowledgement |
| POST | `/events/{id}/announcements` | Cognito | Generate or regenerate multilingual drafts + audio |
| POST | `/events/{id}/copilot` | Cognito | Ask DawnReady |
| GET | `/events/{id}/report` | Cognito | Post-event report |
| POST | `/events/{id}/groundcheck/presign` | Volunteer token | Upload URL |
| GET | `/observations/{eventId}/{obsId}` | Volunteer token | GroundCheck result |
| GET | `/public/events/{id}` | none | Participant view |
| POST | `/public/events/{id}/subscribe` | none | SNS email subscribe |
| POST | `/public/events/{id}/reports` | none (rate-limited) | Crowd report |

---

## 10. Frontend (React + Vite + TypeScript + Tailwind)
- **Design direction:** use the frontend-design and ui-ux-pro-max skills.
  - The "Dawn & Haze" identity uses deep pre-dawn indigo moving to a sunrise amber, with fog-layer gradients.
  - Status colours are accessible (GREEN #16a34a, DELAY #f59e0b, STOP #dc2626, REASSESS slate), and status is always paired with an icon and label.
  - Typography is a distinctive display face plus Inter, and motion is subtle.
  - Layout is mobile-first for the public and volunteer pages, desktop-rich for the console.
- **Pages:**
  - `/` landing page: the problem story, how it works, a live demo event and a CTA.
  - `/login` (Cognito via Amplify UI Authenticator) and `/dashboard` (event cards with status, countdown and next check).
  - `/events/new`: the 4-step wizard with a Leaflet map picker and geocoding search.
  - `/events/:id` console, with these tabs:
    - **Overview**: status hero, score gauge, reasons, rule trace, readings with freshness, forecast-vs-ground badge, checklists
    - **Dawn Window**: heat-strip by venue
    - **GroundCheck**: photo gallery with marker overlays
    - **Crowd**: live tallies
    - **Announcements**: EN/HI/TA editor, WhatsApp send, audio
    - **History**: timeline and charts
    - **Copilot**
    - **AWS Trace**: per assessment, the scheduler name and ARN, trigger, Lambda request ID, S3 key, Rekognition labels, Bedrock model ID and latency, SNS message ID
    - **Settings**: override, links, printables
  - `/v/:id?t=token`: volunteer capture.
  - `/e/:id`: public readiness page.
  - `/e/:id/poster` and `/kit`: print views.
- **Libraries:** react-router, @tanstack/react-query (polling), recharts, leaflet, aws-amplify (auth only), qrcode, lucide-react.

---

## 11. Repo layout
```
dawnready/
  CLAUDE.md                  # context file for future Claude chats (deadline, decisions, commands, status)
  README.md                  # submission writeup: problem, solution, architecture, AWS usage, AI tools used, team, setup
  docs/PROPOSAL.md           # original idea doc (verbatim)
  docs/PLAN.md               # this plan
  docs/ARCHITECTURE.md       # diagrams + data flows
  docs/DEMO_SCRIPT.md        # 2:50 storyboard, narration, shot list, pre-recording checklist
  docs/SAFETY.md             # limitations, disclaimers, why Bedrock never decides
  infra/template.yaml        # SAM-transform CFN: Cognito, HTTP API, 6 Lambdas, 5 tables, buckets, SNS perms, scheduler role
  backend/src/handlers/{api,assess,groundcheck,notifier,planner,copilot}.py
  backend/src/dawnready/{envdata,aqi,profiles,rules,vision,advisory,announce,store,schedule,auth,util}.py
  backend/tests/             # pytest
  frontend/                  # Vite app
  scripts/{deploy.sh,deploy_frontend.sh,smoke.sh,seed_demo.py}
  assets/markers/            # marker kit artwork; sample photos (own/CC with credits)
```

---

## 12. Execution timeline (IST): Claude builds, commits every milestone

| Window | Phase | Deliverables / checkpoint |
|---|---|---|
| Dec 18, 23:00–00:30 | **0. Setup** | Save PROPOSAL, PLAN and CLAUDE.md, plus a memory pointer. Run `git init` and create the public repo. Attach PowerUserAccess. Smoke-test DynamoDB, Rekognition, Scheduler, SNS and Polly, and make a **real Bedrock Converse call** (to discover the model ID). |
| Dec 19, 00:30–06:00 | **1. Engine (TDD)** | `aqi`, `profiles`, `rules`, `vision` and the advisory validator, with a full pytest matrix. `envdata` with live Open-Meteo for Delhi and Chennai. |
| 06:00–11:00 | **2. Infra + pipelines** | The template with all resources, deployed. DF-1, DF-2 and DF-3 work end to end through `smoke.sh`. Scheduler test run is verified in CloudWatch. |
| 11:00–15:00 | **3. Comms + planner backend** | Bedrock advisory, notifier (Stream → SNS + Polly + multilingual), crowd reports, window planner, override, copilot and report endpoints. |
| 15:00 – Dec 20, 03:00 | **4. Frontend** | Design system, then landing, auth, dashboard, wizard, console tabs, volunteer and public pages, printables. Deploy on Amplify. |
| Dec 20, 03:00–09:00 | **5. Integration & QA** | Browser E2E on the deployed URL across the scenario matrix (below). Mobile viewport checks. Fix bugs. Code review and security review passes. |
| 09:00–14:00 | **6. Polish & P2** | UI polish, empty and loading states, CloudWatch dashboard and X-Ray. Seed a polished demo event (Delhi). |
| 14:00–18:00 | **7. Submission assets** | README writeup, ARCHITECTURE, SAFETY, DEMO_SCRIPT (narration + shot list + exact click-path), final commit, repo tidy-up. **Hand off to the team for recording by 18:00.** |
| 18:00–23:00 | **Team** | Record and upload the video, then submit the form, aiming for 22:00. Claude is on standby for fixes. |

**Scenario matrix for QA:**
- Delhi live and Chennai live
- Fog photo (STOP or DELAY) and clear photo with markers
- Dark or blurry photo (inconclusive, never GREEN)
- Open-Meteo down (REASSESS)
- Bedrock failure (template text) and Bedrock returning a contradicting decision (rejected)
- Crowd threshold reached
- DELAY override, and an attempted STOP override
- Accepting a Dawn Window time (reschedules)
- Email subscribe and receive on a status change

---

## 13. User-only tasks (Claude cannot do these)
1. **Bedrock use-case form:** if Anthropic models ask for the one-time form, submit it in the console. Otherwise we run on Nova.
2. **Photos:** provide 2–3 photos of a real ground or road, foggy and clear, ideally taken on a hazy morning on Dec 19 or 20 with printed DR markers. CC-licensed photos with credit are the fallback.
3. **Confirm the SNS email subscription** in your inbox during testing and the demo.
4. **Video:** record it from `docs/DEMO_SCRIPT.md`, keep it under 2:55, upload to YouTube (public or unlisted), and check it in a signed-out browser.
5. **Team admin:** Builder Center student verification for every member (bit.ly/abc-verify), team names for the README, and the submission form.
6. **Optional:** detach PowerUserAccess after judging, and delete the stack.

---

## 14. Demo video storyboard (2:50)

| Time | Scene |
|---|---|
| 0:00–0:20 | Hook: a foggy ground at 5:45 AM. "Organizers find out at the starting line." |
| 0:20–0:45 | Create the event in the wizard: Delhi, football, sensitive mode, backup venue. The links and the 4 scheduled checks appear. |
| 0:45–1:10 | The EventBridge test schedule fires, the console updates live, and the AWS Trace panel shows the Scheduler, Lambda and Bedrock model ID. Show the rule trace and AQI "Very Poor" leading to DELAY. |
| 1:10–1:40 | GroundCheck (optional): the organizer, on arriving, uploads a fog photo. S3 and Rekognition read only DR-25, the "Forecast ≠ Ground" badge appears, and the status goes to **STOP**. |
| 1:40–2:05 | Dawn Window shows "Start 07:30 at backup venue", with one-click accept and the reschedule. |
| 2:05–2:30 | A multilingual announcement goes out over WhatsApp, Polly Hindi audio plays, and the SNS email arrives. |
| 2:30–2:50 | The public page on a phone: crowd report and status timeline, then the architecture slide with 13 AWS services and the close line. |

---

## 15. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Bedrock Claude access gated | Nova Lite fallback, then the template; the model is swappable through an environment variable |
| Live data comes back clean, so no dramatic demo | Delhi in December usually shows Poor or worse. GroundCheck can force STOP from a real photo. A clearly labelled "Scenario simulator" is available in the organizer console only and is tagged in the trace. |
| Cognito slows the frontend | Amplify UI Authenticator drop-in. The fallback is magic-link tokens. |
| SAM transform without the SAM CLI | `aws cloudformation package`/`deploy`; stdlib + boto3 only, so there's no build step |
| Windows path and shell quirks | Bash scripts plus Python helpers; no native builds |
| Time overrun | The strict cut order in section 3, and the P0 checkpoint must be green by Dec 19, 15:00 |
| Safety credibility | SAFETY.md, "decision-support, not a guarantee" in the UI, no masks-as-mitigation, Bedrock never decides |

**Cost:** everything stays within the free tier or a few dollars of the $200 new-account credits (Bedrock Haiku/Nova calls, Polly, Rekognition at about $0.001 per image).

---

## 16. Verification (definition of done)
1. `pytest backend/tests` is green. It covers NAQI breakpoints, all rule precedences, the vision classifier on fixtures, and the advisory validator rejecting a contradicting decision.
2. `scripts/smoke.sh` against the deployed stack:
   - create an event and get a preview assessment
   - reassess
   - test-schedule, and the scheduler fires within 3 minutes (CloudWatch log line plus a new history row)
   - presign, upload a photo, observation, new assessment
   - crowd reports cross the threshold and reassess
   - the status change produces an SNS publish and Polly audio in S3
3. Browser E2E on the Amplify URL: the full organizer → volunteer → participant flow, on desktop and a 390 px mobile viewport.
4. Every one of the 13 AWS services in the README is visible either in the app's AWS Trace panel or in the demo script's shots.
