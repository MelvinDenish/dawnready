# DawnReady demo video: shot list and recording plan

- **Target:** 2:50. **Hard limit:** under 3:00 (check the length YouTube shows).
- **Narration:** the voice-over text is in [VOICEOVER.md](VOICEOVER.md). Scene numbers match.
- **Why AWS must be visible:** judges see only this video, so every AWS service we name must appear working on screen.

## Recommended workflow
1. **Record the screen first, with no talking:** one take per scene, at 1920×1080, with the browser at 100% zoom and bookmarks hidden. OBS Studio (free) or the Xbox Game Bar (Win + Alt + R) both work.
2. **Generate the narration:** one clip per scene in ElevenLabs (settings are in VOICEOVER.md).
3. **Edit:** in CapCut, Clipchamp (built into Windows) or DaVinci Resolve, put each scene's video under its narration clip, trim the video to fit, and add the 2-second Hindi audio in Scene 7.
4. **Optional finishing touches:** soft background music at about −25 dB and on-screen captions. Captions help judges who watch muted.

## Before recording (about 15 minutes)

1. **Sign in:** go to https://main.d2cmngpdsjbqtz.amplifyapp.com/login as `demo-organiser@dawnready.app` (the password is in `scripts/.secrets.json`).
2. **Turn on Technical details:** open the *Inter-College Football Finals* event, then **Share & controls → Technical details** and tick the box. This adds the **AWS trace** tab and the **Run a scheduled check in 2 min** button.
3. **Demo data is current:** a daily 12:00 IST schedule moves the demo events to the next morning, so you don't need to re-seed. Check which status the football event shows (Stop, Hold or Go) and pick the matching alternate lines in VOICEOVER.md.
4. **Email shot:** in **Share & controls → Email alerts**, invite a team inbox and click **Confirm subscription** in the email from AWS Notifications.
5. **Fog photo:** have `assets/samples/fog_dr25.jpg` ready, or a real foggy-ground photo with the printed markers (`/kit`).
6. **AWS console tabs** (region **Asia Pacific (Mumbai) ap-south-1**):
   - **EventBridge → Scheduler → Schedules** (group `dawnready`)
   - **Lambda → dawnready-assess → Monitor → View CloudWatch logs**
   - **S3 → dawnready-media-… → photos/**
   - **CloudWatch → Dashboards → dawnready-ops** (optional B-roll)
7. **Phone view:** a real phone, or Chrome DevTools device mode at 390 px, open on the public page `/e/akgd2wdc`.
8. **About 3 minutes before you record Scene 4:** click **Run a scheduled check in 2 min**, so the schedule fires while you're on camera.

## Shot list

| # | Time | What's on screen | Exact actions |
|---|---|---|---|
| 1 | 0:00–0:18 | Landing page with the snow and the live demo card | Slow scroll from the headline to the live **Stop/Hold** card. A real fog photo or stock clip can open the scene (credit it in the description). |
| 2 | 0:18–0:42 | **Plan an event** wizard | Type a name, choose **Football → High**, search your college name in the venue search and click the result, click **Add a backup venue** and tick **indoors**, then on step 4 tick **sensitive-group mode** and click **Create event and run first check**. Cut as soon as the console appears. |
| 3 | 0:42–1:05 | Demo event console, **Overview** | Show the tinted page and the big status word. Hover over **Why this decision**, then the AQI bar under **Conditions**. |
| 4 | 1:05–1:20 | AWS console | **Scheduler** list showing `dr-akgd2wdc-t-30` and the `-test-` schedule. Cut to the **CloudWatch log** line `assessment … → … (trigger scheduled:test, schedule dr-…)`. Optionally flash the app's **AWS trace** tab. |
| 5 | 1:20–1:48 | **GroundCheck** tab | Choose `fog_dr25.jpg`, click **Upload and check visibility**, and wait for the result card (green box on DR-25, "Severely obscured"). Scroll up to the red **Forecast and ground disagree** banner. Optionally flash the new object in the **S3** console. |
| 6 | 1:48–2:05 | **Start window**, then **Ask DawnReady** | Show the venue × hour grid and recommendation. Switch to Ask DawnReady, type *"What should I tell the referees right now?"*, and let the answer appear. |
| 7 | 2:05–2:28 | **Announce** tab | Click **English → हिन्दी → தமிழ்**, click **Play Hindi** (keep 2 s of audio), click **Send on WhatsApp** (show the WhatsApp share screen), then cut to the team inbox showing the DawnReady email. |
| 8 | 2:28–2:42 | Phone: public page | Scroll the status, **What you should do**, **Add to calendar → Google Calendar**, and tap **Fog getting worse**. |
| 9 | 2:42–2:52 | GitHub README | The architecture diagram, then the **Where AWS fits** table. End on the DawnReady logo or the landing headline. |

## Upload checklist
- [ ] Length under 3:00 in YouTube's player.
- [ ] Visibility **Public** or **Unlisted**, and it opens in an incognito window.
- [ ] Title, for example: "DawnReady: fog and smog readiness for dawn events | Winter Hacks 2026 | Team Snowflake".
- [ ] Description includes the live link, the GitHub repo, "Built for Winter Hacks 2026 (AWS Builder Center × WeMakeDevs)" and credit for any stock footage or music.
- [ ] The YouTube link is pasted at the top of `README.md` and committed **before midnight IST on Dec 20**.
