# DawnReady demo: voice-over script (for ElevenLabs or any text-to-speech tool)

- **Length:** about 440 words, roughly 2 minutes 50 seconds at a natural pace.
- **Spelling:** the text below is already spelled for text-to-speech. Acronyms are written the way they should be spoken ("S three", "Dynamo D B"), and numbers are written out.
- **Workflow:** paste one scene at a time and generate it as its own clip. Short clips are easier to line up with the screen recording, and you can re-generate one line without redoing the rest.

## Voice settings (ElevenLabs)

- **Voice:** a warm, clear voice with an Indian English accent if you can find one, otherwise any calm narrator voice. Avoid "trailer" or very dramatic voices.
- **Model:** Multilingual v2, or the newest high-quality model you have free credits for.
- **Stability:** about 45%. Lower sounds more expressive, higher sounds flatter.
- **Similarity:** about 75%.
- **Style exaggeration:** 0–15%.
- **Speed:** 1.0. If the total runs past 2:55, use 1.05.
- **Free alternatives:** ElevenLabs' free tier (about 10,000 characters a month, enough for 3–4 full takes), Microsoft Edge "Read aloud" with an Indian English voice such as Neerja (record it with OBS), or TTSMaker / Narakeet free tiers.
- **Pauses:** each blank line between paragraphs gives a natural pause. If your tool supports SSML break tags, you can add `<break time="0.5s" />` where you want a longer gap.

## Pronunciation check (listen for these)

| Word | Should sound like |
|---|---|
| DawnReady | "DAWN-reddy" (two words run together) |
| Talkatora | "tal-ka-TOH-ra" |
| Rekognition | same as "recognition" |
| EventBridge | "event bridge" |
| Polly | "polly" |

If the tool says something oddly, spell it out phonetically in the text for that clip only.

---

## Scene 1 — The problem (0:00–0:18)

It's five forty-five on a winter morning in Delhi.

Forty players are on their way to a college final. The ground is buried in fog, and the air isn't fit for ninety minutes of football.

Nobody finds out until they arrive. DawnReady fixes that.

## Scene 2 — Creating an event (0:18–0:42)

An organiser sets up the event in under a minute. Pick the activity, search for the exact ground, add an indoor backup, and switch on sensitive-group mode if children or people with asthma are playing.

The moment it's saved, DawnReady runs its first check, and Amazon EventBridge Scheduler books the rest: three hours, one hour, and thirty minutes before kick-off.

## Scene 3 — The decision (0:42–1:05)

This is live data for tomorrow morning.

The air at kick-off is in the Poor band, so DawnReady says Stop, and the whole page turns a dusky red.

Every reason is spelled out: what crossed the limit, and by how much. The decision comes from clear, written safety rules. A I never makes the call.

## Scene 4 — AWS doing the work (1:05–1:20)

Each check is a real one-time schedule in EventBridge, set to India time.

When it fires, it runs our assessment function on A W S Lambda, and every result is saved to Dynamo D B, so the history is never overwritten.

## Scene 5 — Checking the ground (1:20–1:48)

Forecasts miss fog. So the first person at the ground can upload a photo.

It goes straight to Amazon S three, and Amazon Rekognition reads our printed distance markers. Here, only the twenty-five metre sign is readable.

The ground beats the forecast. DawnReady flags the mismatch, and the event stays on Stop.

No photo? DawnReady still decides, and clearly labels it forecast only.

## Scene 6 — Planning and asking (1:48–2:05)

Should they move it? The start window scores every hour at every venue, and only suggests a change when it's clearly better.

And Ask DawnReady answers questions in plain English, like what to tell the referees, with every answer fact-checked against the forecast.

## Scene 7 — Telling everyone (2:05–2:28)

When the status changes, a Dynamo D B stream wakes up our notifier.

Amazon Bedrock drafts the announcement in English, Hindi and Tamil. Amazon Polly reads it aloud for the ground's speakers. And Amazon S N S emails every subscriber.

One tap sends it to WhatsApp.

*(Leave about 2 seconds of silence here for the Hindi audio clip.)*

## Scene 8 — The participant's view (2:28–2:42)

Participants just tap the link. No app, no login.

They see what to do, add it to their calendar, report fog getting worse, and get an email the moment anything changes.

## Scene 9 — Close (2:42–2:52)

Built on A W S, from start to finish.

DawnReady, by Team Snowflake. Know before the starting line.

---

## Alternate lines (use if the live status is different on recording day)

The demo event uses real forecasts, so the status may not be Stop when you record. Swap in the matching line.

**Scene 3, if it shows Hold:**
> The air at kick-off is borderline for a high-intensity match, so DawnReady says Hold, and the page turns a warm amber.

**Scene 3, if it shows Go:**
> Right now the forecast looks fine, so DawnReady says Go. But forecasts miss things, so let's check the ground.

**Scene 5, if the photo changes Go or Hold into Stop:**
> The ground beats the forecast. Visibility is far worse than predicted, so DawnReady switches the event to Stop.

## Plain text for one-click generation

If you'd rather generate everything in one go, paste this block. It's the same text without headings.

It's five forty-five on a winter morning in Delhi. Forty players are on their way to a college final. The ground is buried in fog, and the air isn't fit for ninety minutes of football. Nobody finds out until they arrive. DawnReady fixes that.

An organiser sets up the event in under a minute. Pick the activity, search for the exact ground, add an indoor backup, and switch on sensitive-group mode if children or people with asthma are playing. The moment it's saved, DawnReady runs its first check, and Amazon EventBridge Scheduler books the rest: three hours, one hour, and thirty minutes before kick-off.

This is live data for tomorrow morning. The air at kick-off is in the Poor band, so DawnReady says Stop, and the whole page turns a dusky red. Every reason is spelled out: what crossed the limit, and by how much. The decision comes from clear, written safety rules. A I never makes the call.

Each check is a real one-time schedule in EventBridge, set to India time. When it fires, it runs our assessment function on A W S Lambda, and every result is saved to Dynamo D B, so the history is never overwritten.

Forecasts miss fog. So the first person at the ground can upload a photo. It goes straight to Amazon S three, and Amazon Rekognition reads our printed distance markers. Here, only the twenty-five metre sign is readable. The ground beats the forecast. DawnReady flags the mismatch, and the event stays on Stop. No photo? DawnReady still decides, and clearly labels it forecast only.

Should they move it? The start window scores every hour at every venue, and only suggests a change when it's clearly better. And Ask DawnReady answers questions in plain English, like what to tell the referees, with every answer fact-checked against the forecast.

When the status changes, a Dynamo D B stream wakes up our notifier. Amazon Bedrock drafts the announcement in English, Hindi and Tamil. Amazon Polly reads it aloud for the ground's speakers. And Amazon S N S emails every subscriber. One tap sends it to WhatsApp.

Participants just tap the link. No app, no login. They see what to do, add it to their calendar, report fog getting worse, and get an email the moment anything changes.

Built on A W S, from start to finish. DawnReady, by Team Snowflake. Know before the starting line.
