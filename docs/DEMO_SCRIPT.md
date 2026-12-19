# DawnReady demo video: script and shot list (target 2:45, hard limit under 3:00)

The judges see only the video, so every scene shows AWS doing real work.
- Record the screen at 1920×1080 (or 1366×768), with browser zoom at 100%.
- Record the voice-over separately if that's easier, then trim to fit.

---

## Before recording (about 15 minutes)

1. **Demo data is always fresh.** Every day at 12:00 IST an EventBridge schedule (`dawnready-roll-demo`) moves the two demo events, *Inter-College Football Finals* (Delhi) and *Marina Dawn 5K* (Chennai), to the next morning and reassesses them. You don't need to re-seed. To record your own wizard run, create a new event during recording; don't edit the demo ones.
2. **Turn on technical details.** Open any event, go to **Share & controls → Technical details**, and tick the box. This shows the **AWS trace** tab, rule codes, the raw Rekognition labels and the **Run a scheduled check in 2 min** button. They're hidden from normal organisers, and the setting only applies to this browser.
3. **Sign in** at https://main.d2cmngpdsjbqtz.amplifyapp.com/login as `demo-organiser@dawnready.app`. The password is in `scripts/.secrets.json`. Alternatively, sign up with your own email (the code arrives by email).
4. **Subscribe a team inbox for the email shot.** Either:
   - in the console go to **Share & controls → Email alerts → Send invitations**, or
   - on the public page use **Get updates**.

   Then click **Confirm subscription** in the AWS email. Only confirmed addresses receive alerts.
5. **Have a fog photo ready:**
   - a real foggy-ground photo, ideally with printed DR markers (`/kit`), or
   - `assets/samples/fog_dr25.jpg`
6. **Open these AWS console tabs** in region **ap-south-1 (Mumbai)**:
   - **EventBridge → Scheduler → Schedules**, filtered to schedule group `dawnready`
   - **CloudWatch → Dashboards → `dawnready-ops`**
   - **Lambda → `dawnready-assess` → Monitor → View CloudWatch logs**
   - **S3 → `dawnready-media-…` → `photos/`**
7. **Phone view:** have a phone, or Chrome DevTools device mode at 390 px wide, showing the public page `/e/<eventId>`.
8. **Dry run:** click **Run a scheduled check in 2 min** about 2.5 minutes before you reach that scene, so the schedule fires on camera.

---

## Storyboard

| Time | Screen | Action | Narration |
|---|---|---|---|
| **0:00–0:15** | Landing page, the fog hero | Slow scroll over the hero | "It's 5:45 on a December morning in Delhi. Forty players are on their way to a final, and nobody knows the ground is buried in fog and the air is 'Poor'. DawnReady fixes the six-AM problem." |
| **0:15–0:40** | *Plan an event* wizard | Name the event, pick **Football, high intensity**, type your college name in the search (Amazon Location Service finds it), **add an indoor backup venue**, turn on **sensitive-group mode**, click **Create** | "An organiser adds the venue, the activity and who's playing. Sensitive-group mode tightens the limits for kids or asthma. Creating the event runs a first check and schedules the rest with **Amazon EventBridge Scheduler**: three hours, sixty and thirty minutes before, and at the start." |
| **0:40–1:05** | Console Overview: **Hold** hero, rule trace, readings | Point at the rule trace, then the AQI bar and its source note | "This is live Delhi data for tomorrow morning. Estimated AQI is in the 'Poor' band at kick-off, so the decision is **Hold**. Every reason names the rule, the limit and the data source. Rules decide; AI never does." |
| **1:05–1:20** | AWS console: Scheduler schedules list, then CloudWatch log line | Show the `dr-<id>-t-30` and `-test-` schedules. Cut to the `assess` log line `assessment … → DELAY (trigger scheduled:test, schedule dr-…)` | "Each check is a real one-time EventBridge schedule in IST. It invokes our assessment **Lambda**, which logs which schedule fired it." |
| **1:20–1:50** | **GroundCheck** tab | Upload the fog photo, wait for the result (marker boxes plus "Severely obscured, DR-25 readable"). The hero turns **Stop** and the red "Forecast and ground disagree" banner appears | "The forecast says visibility is fine. The first person at the ground uploads a photo straight to **S3**. **Amazon Rekognition** reads our printed distance markers: only the 25-metre sign is legible. Ground truth beats the forecast, so it's **Stop**. A photo is optional; without one the decision is labelled forecast-only." |
| **1:50–2:05** | **Start window** tab | Show the heat strip (venue × hour) and the recommendation; hover a cell | "Should they move it? The planner runs the same rules for every hour and venue, including the indoor backup, and only recommends a change when it's clearly better." |
| **2:05–2:25** | **Announce** tab | Switch EN, then हिन्दी, then தமிழ். Click **Play Hindi (Polly)**, then **Send on WhatsApp** | "When the status changes, a **DynamoDB Stream** triggers our notifier. It writes the announcement in English, Hindi and Tamil, voices it with **Amazon Polly** for the PA system, and emails every subscriber through **Amazon SNS**." Play 2 seconds of the Hindi audio. |
| **2:25–2:40** | Phone: public page | Show the Stop status, "What you should do", the crowd-report buttons, then flash the email inbox | "Participants just open the link from WhatsApp. No app, no login. They see what to do, can report fog getting worse, and get an email the moment anything changes." |
| **2:40–2:50** | README architecture diagram, or the landing page's *Built on AWS* list | Hold on screen | "Cognito, API Gateway, Lambda, DynamoDB, EventBridge, S3, Rekognition, Bedrock, Polly, SNS, Amplify and CloudWatch. DawnReady: know before the starting line." |

**Bedrock is live (Amazon Nova via the APAC profile).** In the Announce scene:
1. Regenerate the announcement on camera.
2. Show the AWS trace row "Explanation by `<model>` … validated against the rules decision".
3. Say: "**Amazon Bedrock** writes the explanation and translations, and its output is rejected if it ever disagrees with the rules."

Before recording, check the AWS trace tab says "Explanation by `apac.amazon.nova-…`". If it shows the template, Bedrock was throttled. Click **Check now** again, or skip the Bedrock line.

---

## Upload checklist
- [ ] Length under 3:00. Check the YouTube duration, not the editor's.
- [ ] Visibility set to **Public** or **Unlisted**. Open the link in a signed-out or incognito window to confirm.
- [ ] Description includes the live URL, the repo URL and "Built for Winter Hacks 2026 by AWS × WeMakeDevs".
- [ ] Paste the YouTube link into the README (top) and commit.
