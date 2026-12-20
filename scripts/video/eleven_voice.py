"""Generate the DawnReady voice-over with ElevenLabs (per scene, with timestamps for captions).
Usage: python eleven_voice.py <out_dir> [voice name or id]
Reads the API key from scripts/.secrets.json -> "elevenlabs_api_key" (git-ignored) or ELEVENLABS_API_KEY."""
import base64, json, os, re, sys, urllib.request

OUT = sys.argv[1]
VOICE = sys.argv[2] if len(sys.argv) > 2 else "Sarah"
SECRETS = os.path.join(os.path.dirname(__file__), "..", ".secrets.json")
_S = json.load(open(SECRETS))
KEY = (os.environ.get("ELEVENLABS_API_KEY") or _S.get("elevenlabs_api_key") or _S.get("eleven-labs-api-key") or "").strip()
if not KEY:
    sys.exit("Add your ElevenLabs API key to scripts/.secrets.json as \"elevenlabs_api_key\".")
API = "https://api.elevenlabs.io/v1"

SCENES = {
 1: "It's five forty-five on a winter morning in Delhi. Forty players are on their way to a college final. The ground is buried in fog, and the air isn't fit for ninety minutes of football. Nobody finds out until they arrive. DawnReady fixes that.",
 2: "An organiser sets up the event in under a minute. Pick the activity, search for the exact ground, add an indoor backup, and switch on sensitive-group mode if children or people with asthma are playing. The moment it's saved, DawnReady runs its first check, and Amazon EventBridge Scheduler books the rest: three hours, one hour, and thirty minutes before kick-off.",
 3: "This is live data for tomorrow morning. The air at kick-off is in the Very Poor band, so DawnReady says Stop, and the whole page turns a dusky red. Every reason is spelled out: what crossed the limit, and by how much. The decision comes from clear, written safety rules. A I never makes the call.",
 4: "Each check is a real one-time schedule in EventBridge, set to India time. When it fires, it runs our assessment function on A W S Lambda, and every result is saved to Dynamo D B, so the history is never overwritten.",
 5: "Forecasts miss fog. So the first person at the ground can upload a photo. It goes straight to Amazon S three, and Amazon Rekognition reads our printed distance markers. Here, only the twenty-five metre sign is readable. The ground beats the forecast. DawnReady flags the mismatch, and the event stays on Stop. No photo? DawnReady still decides, and clearly labels it forecast only.",
 6: "Should they move it? The start window scores every hour at every venue, and only suggests a change when it's clearly better. And Ask DawnReady answers questions in plain English, like what to tell the referees, with every answer fact-checked against the forecast.",
 7: "When the status changes, a Dynamo D B stream wakes up our notifier. Amazon Bedrock drafts the announcement in English, Hindi and Tamil. Amazon Polly reads it aloud for the ground's speakers. <break time=\"2.4s\" /> And Amazon S N S emails every subscriber. One tap sends it to WhatsApp.",
 8: "Participants just tap the link. No app, no login. They see what to do, add it to their calendar, report fog getting worse, and get an email the moment anything changes.",
 9: "Built on A W S, from start to finish. DawnReady, by Team Snowflake. Know before the starting line.",
}
if os.environ.get("SCENES_FILE"):
    SCENES = {int(k): v for k, v in json.load(open(os.environ["SCENES_FILE"], encoding="utf-8")).items()}
CAPTION_FIX = [("A Q I", "AQI"), ("A W S", "AWS"), ("Dynamo D B", "DynamoDB"), ("S three", "S3"), ("S N S", "SNS"), ("A I ", "AI ")]


def req(path, body=None):
    r = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                               headers={"xi-api-key": KEY, "Content-Type": "application/json"},
                               method="POST" if body else "GET")
    with urllib.request.urlopen(r, timeout=120) as resp:
        return json.loads(resp.read())


if os.environ.get("ADD_SHARED"):  # "public_owner_id:voice_id:Name" from the Voice Library
    owner, vid, nm = os.environ["ADD_SHARED"].split(":", 2)
    try:
        req(f"/voices/add/{owner}/{vid}", {"new_name": nm})
    except urllib.error.HTTPError as e:
        print("add voice:", e.code, e.read()[:200])
voices = req("/voices")["voices"]
v = next((x for x in voices if x["voice_id"] == VOICE or x["name"].lower().startswith(VOICE.lower())), None)
if not v:
    sys.exit("Voice not found. Available: " + ", ".join(x["name"] for x in voices))
print("voice:", v["name"], v["voice_id"])
os.makedirs(OUT, exist_ok=True)
durations, marks, align = {}, {}, {}
for n, text in sorted(SCENES.items()):
    body = {"text": text, "model_id": "eleven_multilingual_v2",
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.75, "style": 0.12, "use_speaker_boost": True},
            "previous_text": re.sub(r"<[^>]+>", "", SCENES.get(n - 1, "")),
            "next_text": re.sub(r"<[^>]+>", "", SCENES.get(n + 1, ""))}
    r = req(f"/text-to-speech/{v['voice_id']}/with-timestamps?output_format=mp3_44100_128", body)
    open(f"{OUT}/s{n}.mp3", "wb").write(base64.b64decode(r["audio_base64"]))
    al = r.get("normalized_alignment") or r["alignment"]
    chars, starts, ends = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
    text_al = "".join(chars)
    sents, i = [], 0
    for m in re.finditer(r"[^.!?]+[.!?]+", text_al):
        s0 = m.start() + (len(m.group(0)) - len(m.group(0).lstrip()))
        if s0 < len(starts):
            cap = m.group(0).strip()
            for a, b in CAPTION_FIX:
                cap = cap.replace(a, b)
            sents.append({"time": int(starts[s0] * 1000), "value": cap})
    marks[n] = sents
    align[n] = {"chars": chars, "starts": starts}
    durations[n] = round(ends[-1] + 0.15, 2)
    print(f"scene {n}: {durations[n]}s, {len(sents)} sentences")
json.dump(durations, open(f"{OUT}/durations.json", "w"))
json.dump(marks, open(f"{OUT}/marks.json", "w"))
json.dump(align, open(f"{OUT}/alignment.json", "w"))
print("TOTAL", round(sum(durations.values()), 1), "s")
