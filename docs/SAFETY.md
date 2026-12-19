# Safety, limitations and design principles

DawnReady is a **decision-support tool for event organisers**. It is not a medical device, and it does not guarantee that conditions are safe.

## Principles built into the code

1. **Rules decide, AI explains.**
   - The decision comes only from `backend/src/dawnready/rules.py`, which is deterministic, unit-tested, and lists every rule in the trace.
   - Amazon Bedrock output is validated (`advisory.validate`) and thrown away if it contradicts the decision, softens a Hold or Stop ("go ahead", "safe to play"), or contains unsafe advice (masks or breathing exercises presented as a way to make strenuous exercise acceptable).
2. **Missing data is never safe.** No environmental data, stale data, or no visibility reading (with no ground photo) gives **Recheck**, never Go.
3. **A missing photo is not an error.** Without a ground photo the decision runs on forecast data and is labelled *forecast only, ground not verified*.
4. **Bad photos are not evidence.** Dark photos, and blurry photos without a fog signature, are *inconclusive* and ignored for the decision. The capture page asks for a retake.
5. **Untrusted inputs only add caution.**
   - Participant photos are marked *unverified*. A "severely obscured" participant photo can raise the status to Hold, but can never lower it, and can never cause Go.
   - Crowd reports count each network at most once, decay over 30 minutes, and can only trigger a Hold and a fresh check.
6. **Overrides are visible.** An organiser can proceed against a Hold with a written reason, which is shown on the public page. A Stop needs an explicit public acknowledgement.
7. **Drills are labelled everywhere,** in the console, the public page, the history and the email subject (`[DRILL]`).
8. **"Go" wording.** Go means *no configured critical risk was detected*, never "safe".

## Known limitations

- **Thresholds are illustrative.** The activity limits in `profiles.py` are reasonable operating defaults for a hackathon prototype. They are not clinically validated, and organisations should tune them with medical or sports-safety advice.
- **AQI is an estimate.**
  - PM2.5 and PM10 come from the CAMS model via Open-Meteo, on a grid cell about 3–6 km from the venue.
  - The CPCB breakpoints are applied to *hourly* values; the official NAQI uses 24-hour averages.
  - The app says this wherever AQI is shown.
- **Forecast visibility is coarse.** Model visibility often misses radiation fog. That is exactly why GroundCheck exists, and why the fog-likelihood flag (dew-point spread ≤ 1 °C, RH ≥ 95%, light wind) leans towards Hold.
- **Photo visibility is a lower bound.**
  - The DR marker ladder says "at least N metres", not an exact measurement.
  - Without markers, Rekognition labels and image contrast give only a medium- or low-confidence estimate.
  - One photo represents one viewpoint.
- **Crowd signals can be gamed** by someone with several networks. That is why they can only add caution.
- **Indoor venues** skip fog, rain and wind rules but keep air-quality rules, because indoor air is not necessarily filtered.

## Data sources

- Open-Meteo Forecast API (CC BY 4.0)
- Open-Meteo Air Quality API (Copernicus CAMS)
- Amazon Rekognition, for image analysis only (photos are stored in a private S3 bucket and expire after 60 days)

## Security measures

**Access and identity**
- **Auth:** Amazon Cognito signs organisers in, and an API Gateway JWT authorizer protects every organiser route. Each event is checked for ownership, so organisers can only touch their own events.
- **Public routes:** these return a sanitised view with no organiser identity, reporter token or SNS ARN. They're rate-limited per device and per network (crowd reports, photo uploads, email subscriptions), and API Gateway throttles every route (50 requests/s, burst 100).
- **Trusted reporter link:** a random 144-bit token, compared in constant time.

**Abuse limits**
- **Email:** subscriptions are rate-limited per device and per IP. Organiser invitations are capped at 200 per event per day, using an atomic DynamoDB counter reserved before anything is sent to SNS. Every address must confirm through AWS.
- **Copilot:** capped at 150 questions per event per day.

**Data protection**
- **Uploads:** presigned S3 POSTs are limited to JPEG/PNG up to 10 MB and expire after 5 minutes. The bucket is private, encrypted, and expires objects after 60 days, and photos are served only through 1-hour presigned GETs.
- **Input sanitisation:** control characters are removed from event and venue names, and calendar (.ics) text is escaped to RFC 5545.

**AI output safety**
- **Validation:** Bedrock output is checked by validators.
  - Advisories must match the decision.
  - Announcements get a canonical status prefix, and contradictory text is rejected.
  - The copilot's free answers are fact-checked sentence by sentence: statuses must match the forecast for the time mentioned, no "go ahead" while held, no invented features, no safety promises.

**Browser and network**
- **Security headers:** Content-Security-Policy, HSTS, X-Frame-Options DENY, nosniff, Referrer-Policy and Permissions-Policy, served by Amplify.
- **CORS:** limited to the app's own origin on both the API and the S3 bucket.

**Infrastructure and secrets**
- **IAM:** functions use a single least-privilege policy. Tables, the media bucket, SNS topics (`dawnready-*`), schedules (own group only) and the scheduler pass-role are all scoped.
- **Secrets:** no secrets live in the repository. Test-account passwords live in a git-ignored file and were rotated after an early commit.

**Errors**
- **No leaks:** errors return a generic message and a request ID, while details stay in CloudWatch.
