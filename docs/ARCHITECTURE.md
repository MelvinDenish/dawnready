# Architecture and data flows

The diagram and the service-by-service roles are in the [README](../README.md#architecture). This page traces what happens on each path.

## DF-1: Create an event (`POST /events`, Cognito JWT)
1. Validate the input, then write `Events` with status `SCHEDULED`, a random trusted-reporter token and an empty feed.
2. Create the SNS topic `dawnready-<eventId>`.
3. Create EventBridge Scheduler one-time schedules at T-3h, T-60, T-30 and T-0: `at()` expressions in `Asia/Kolkata` with `ActionAfterCompletion=DELETE`. The input carries `<aws.scheduler.schedule-arn>` and `<aws.scheduler.execution-id>`, so each assessment records which schedule fired it.
4. Run a preview assessment (DF-2) synchronously and return the event and its links.

## DF-2: Assessment (scheduler, manual, photo, crowd or drill)
1. Fetch Open-Meteo weather and CAMS air quality in parallel (8-second timeout, one retry).
2. Choose the hour nearest the start, or now if the event is under way. Compute the estimated NAQI and the data's age and provenance.
3. Load the newest trusted ground observation (at most 45 minutes old), falling back to an unverified one, plus the decayed crowd aggregate (distinct networks only).
4. `rules.evaluate()` returns the decision, an in-band score, confidence, ground status, the Forecast ≠ Ground discrepancy and the rule trace.
5. `advisory.generate()` calls Bedrock Converse with a forced tool schema, then the validator. If the model is unavailable or rejected, the template is used.
6. Append to `Assessments` and update `Events` (status, latest summary, next check, feed).
7. On Hold or Recheck within 4 hours of the start, create a +30-minute follow-up schedule (Stop: +45 minutes).

## DF-3: GroundCheck
1. `presign`: organiser JWT, trusted-reporter token, or public (rate-limited, *unverified*). This writes an `Observations` row with status `uploading` and returns an S3 presigned POST, limited to JPEG/PNG up to 10 MB with a 5-minute expiry.
2. The browser resizes the photo to 1600 px JPEG and posts it straight to S3.
3. S3 `ObjectCreated` on `photos/` triggers the `groundcheck` Lambda, which calls `DetectLabels` (GENERAL_LABELS + IMAGE_PROPERTIES) and `DetectText`.
4. `vision.classify()` runs: the quality gate, then the marker ladder (DR-25/50/100/200), then the scene fallback. It returns a visibility class, a confidence and the lower-bound metres.
5. The observation is updated and DF-2 runs with trigger `groundcheck`.

## DF-4: Status change communication
The DynamoDB Stream on `Events` (NEW_AND_OLD_IMAGES) triggers the `notifier` when `status` changes:
1. Write the EN/HI/TA announcement (Bedrock or template).
2. Synthesise neural audio with Amazon Polly (Kajal, `en-IN` and `hi-IN`) and save the MP3s to S3.
3. Publish an SNS email (`[DRILL]` prefix for simulations).
4. Add an entry to the activity feed.

## DF-5: Public page (`GET /public/events/{id}`, no auth)
Returns a sanitised view (no organiser identity, reporter token or SNS ARN): status, reasons, participant checklist, readings with provenance, the latest photo (presigned GET), announcement with audio URLs, and the timeline. The page polls every 20 seconds.

## DF-6: Crowd reports (`POST /public/events/{id}/reports`)
- Rate limits: one per device per type per 10 minutes, and at most 12 per network.
- Records carry a 6-hour TTL.
- The aggregate counts each network once, with linear decay over 30 minutes.
- Crossing a threshold (worsening 3, smoke 2, slippery 2, rain 3) triggers DF-2 at most once every 10 minutes.

## DF-7: Start window (`GET /events/{id}/window`)
1. Fetch every venue's series in parallel and run the rules engine for each hour from 04:00 to 11:00. Indoor venues skip the fog, rain and wind rules.
2. Recommend a change only for a better decision, or for 8 or more points within the same band.
3. "Move start" calls `PATCH /events/{id}`, which deletes the old schedules, creates new ones and reassesses.
