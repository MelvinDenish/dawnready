# Demo video generator

Produces `demo/DawnReady_demo.mp4`, which is git-ignored.

**How it's made:**
- **Footage:** Playwright drives the live site in Chrome and records each scene.
- **Narration:** Amazon Polly (Kajal, Indian English, neural) reads [docs/VOICEOVER.md](../../docs/VOICEOVER.md).
- **Hindi clip:** the event's real Hindi Polly announcement is mixed into scene 7.
- **Captions:** burned in, timed from Polly sentence marks.

## Steps (from a scratch folder holding `vo/` and `raw/`)
1. **Tools:** run `npm i playwright && npx playwright install ffmpeg` and `pip install imageio-ffmpeg pillow boto3`.
2. **Narration:** generate `vo/s1.mp3` … `vo/s9.mp3`, plus `vo/durations.json` and `vo/ssml.json`, with Polly.
3. **Hindi clip:** download the event's Hindi announcement audio to `vo/hindi.mp3`.
4. **Record:** run `node record.mjs <path-to-secrets.json> <path-to-fog-photo.jpg> [scene list]`.
5. **Assemble:** run `python assemble.py <output.mp4>`.

## Using another voice (for example ElevenLabs)
1. Replace `vo/sN.mp3` with your clips.
2. Update `vo/durations.json`.
3. Re-run both scripts.

Captions use Polly's timings, so regenerate them, or drop the subtitles step, if your voice paces differently.
