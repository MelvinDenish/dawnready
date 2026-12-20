# Winter Hacks 2026: DawnReady submission pack

| Required | Status |
|---|---|
| Public repository | ✅ https://github.com/MelvinDenish/dawnready (public; history Dec 18–20) |
| Demo video, under 3 minutes, on YouTube | 🎬 Files are ready in `demo/` (all 2:32–2:43). Upload one, set it to Public or Unlisted, and test it signed out |
| Short writeup: the problem, the build, where AWS fits | ✅ Below. Paste it into the form |
| Submit on the hackathon form, once per team, before the deadline | ⏳ Team leader (Sneha) submits before **midnight IST, Dec 20** |

Live app: https://main.d2cmngpdsjbqtz.amplifyapp.com · Live demo event: https://main.d2cmngpdsjbqtz.amplifyapp.com/e/akgd2wdc

---

## Writeup (paste into the form)

**DawnReady: know before the starting line.**

**The problem.** In North Indian winters, the hours before 7 AM bring the densest fog and the worst air of the day, which is exactly when college matches, 5K runs and treks start. Organisers juggle a weather app, an AQI app and WhatsApp groups, and often discover poor visibility or unhealthy air only after everyone has travelled to the ground.

**What we built.** DawnReady turns those conditions into one clear decision for an outdoor event: **Go, Hold or Stop**, with the reason spelled out.
- **Create an event:** an organiser creates the event (activity, intensity, exact venue, indoor backup, sensitive-group mode).
- **Decision:** transparent, activity-specific safety rules evaluate live weather and air-quality forecasts for the venue. AI never makes the call.
- **Ground photo:** anyone at the ground can upload a photo. Printed distance markers are read from it, and when the forecast and the ground disagree, the ground wins.
- **Planning:** a start-window planner scores every hour at every venue, and "Ask DawnReady" answers organiser questions, with every answer fact-checked against the forecast.
- **Announcements:** each decision goes out in English, Hindi and Tamil, with audio. Organisers share it to WhatsApp and email subscribers. Participants get a no-login status page they can add to their calendar and report conditions from.

**Where AWS fits** (all visible in the video):
- **Amazon EventBridge Scheduler:** one-time checks at 3 h, 1 h and 30 min before the start, in India time. The video shows a real schedule firing.
- **AWS Lambda:** runs every check, the photo analysis and the notifications.
- **Amazon DynamoDB (with Streams):** keeps the full assessment history; a status change triggers the notifier.
- **Amazon S3 + Amazon Rekognition:** photo upload, plus reading the distance markers (DetectText) and fog (DetectLabels).
- **Amazon Bedrock:** writes the explanations and the three-language announcements. Every output is validated against the rules decision and rejected if it disagrees.
- **Amazon Polly:** English and Hindi audio for the ground's speakers.
- **Amazon SNS:** email alerts.
- **Amazon Location Service:** venue search.
- **Amazon API Gateway, Amazon Cognito and AWS Amplify Hosting:** the API, organiser sign-in, and the live site.

**AI tools used.** The app was built with **Claude Code** (Anthropic), used for planning, implementation, testing and documentation, under our direction and review. Inside the product, **Amazon Bedrock** (Amazon Nova) explains decisions and translates announcements. **Demo video:** the screen recording was scripted with Playwright. The narration voice was generated with ElevenLabs (Matilda).

**Team Snowflake:** Sneha Manikandan (lead), Jeikarthik Pandi, Melvin Denish L, Ahamed Vifaaq.

---

## YouTube upload

- **File:**
  - **Recommended:** `demo/DawnReady_demo_v2.mp4` (2:52, ElevenLabs Matilda voice). It follows the form's structure: about the project, tech stack and architecture, how we use AWS, and learning and growth.
  - **Older cuts:** `DawnReady_demo_myvoice.mp4`, `DawnReady_demo_elevenlabs.mp4` and `DawnReady_demo.mp4`. None of them has the architecture or learnings sections.
- **Title:** `DawnReady: fog & smog readiness for dawn outdoor events | Winter Hacks 2026 | Team Snowflake`
- **Visibility:** Public or Unlisted. *Not* Private.
- **Description:**

```
DawnReady tells organisers of early-morning outdoor events — college matches, 5K runs, treks — whether to Go, Hold or Stop on foggy, smoggy winter mornings, and tells every participant before they leave home.

Live app: https://main.d2cmngpdsjbqtz.amplifyapp.com
Code: https://github.com/MelvinDenish/dawnready

Built on AWS: EventBridge Scheduler, Lambda, DynamoDB Streams, S3, Rekognition, Bedrock, Polly, SNS, Location Service, API Gateway, Cognito, Amplify.
Built for Winter Hacks 2026 (AWS Builder Center × WeMakeDevs) by Team Snowflake.
Weather and air-quality data: Open-Meteo.

0:00 About DawnReady
0:20 Creating an event
0:31 The Go / Hold / Stop decision
0:47 Checking the ground
0:59 Start window & Ask DawnReady
1:15 Tech stack & architecture
1:52 How we use AWS (live trace)
2:06 Announcements (Bedrock, Polly)
2:20 Learning & growth
2:46 Close
```

The chapter times above match `DawnReady_demo_v2.mp4`.

## Final checklist

- [ ] Video uploaded. Open the link in an **incognito window**: it plays, and the length shown is under 3:00.
- [ ] Paste the YouTube link at the top of `README.md` (replace `_add YouTube link_`), then commit and push **before midnight IST**.
- [ ] Every team member has **verified student status on AWS Builder Center**.
- [ ] **Sneha (team leader)** submits the form once, with the repo URL, the YouTube URL and the writeup above.
- [ ] After submitting, don't push code changes past the deadline.
