"""Assemble DawnReady demo: scene recordings + Polly narration + Hindi Polly clip + burned captions -> MP4."""
import json, os, re, subprocess, sys
import boto3, imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
os.chdir(HERE)
SEG = os.environ.get("SEG_DIR", "seg")
os.makedirs(SEG, exist_ok=True)
VO = os.environ.get("VO_DIR", "vo")
dur = {int(k): v for k, v in json.load(open(f"{VO}/durations.json")).items()}
RAW = os.environ.get("RAW_DIR", "raw")
off = {int(k): v for k, v in json.load(open(f"{RAW}/offsets.json")).items()}
LEAD, GAP = float(os.environ.get("LEAD", 0.25)), float(os.environ.get("GAP", 0.55))
TEMPO = float(os.environ.get("VO_TEMPO", 1.0))
PHONE = int(os.environ.get("PHONE_SCENE", 8))
HINDI = int(os.environ.get("HINDI_SCENE", 7))

SSML = json.load(open("vo/ssml.json")) if os.path.exists("vo/ssml.json") else None


def run(args):
    r = subprocess.run([FF, "-y", "-loglevel", "error", *args], capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-2000:]); raise SystemExit(1)


def length(path):
    e = subprocess.run([FF, "-i", path], capture_output=True, text=True).stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", e).groups()
    return int(h) * 3600 + int(m) * 60 + float(s)


# ---- sentence timings from Polly (same SSML as the narration) for captions
polly = boto3.client("polly", region_name="ap-south-1")
marks = {}
if os.path.exists(f"{VO}/marks.json"):
    marks = {int(k): v for k, v in json.load(open(f"{VO}/marks.json")).items()}
for n in ([] if marks else sorted(dur)):
    ssml = SSML[str(n)]
    r = polly.synthesize_speech(Text=ssml, TextType="ssml", VoiceId="Kajal", LanguageCode="en-IN", Engine="neural",
                                OutputFormat="json", SpeechMarkTypes=["sentence"])
    marks[n] = [json.loads(l) for l in r["AudioStream"].read().decode().splitlines() if l.strip()]

def clean(t):
    t = re.sub(r"<[^>]+>", "", t)
    for a, b in (("A.W.S.", "AWS"), ("A.I.", "AI"), ("Dynamo D.B.", "DynamoDB"), ("S.N.S.", "SNS")):
        t = t.replace(a, b)
    return re.sub(r"\s+", " ", t).strip()

def ts(x):
    h, x = divmod(x, 3600); m, s = divmod(x, 60)
    return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")

# ---- per-scene segments
srt, t0, idx = [], 0.0, 1
segs = []
LAST = max(dur)
for n in sorted(dur):
    D = dur[n] / TEMPO
    T = D + LEAD + GAP + (0.6 if n == LAST else 0)
    src = f"{RAW}/s{n}.webm"
    L = length(src) - off[n]
    f = max(1.0, L / T)
    if f > 2.2:
        f = 2.2
    vf = f"trim=start={off[n]:.3f},setpts=(PTS-STARTPTS)/{f:.4f},tpad=stop_mode=clone:stop_duration={T:.2f},trim=duration={T:.3f},fps=30"
    if n == PHONE:  # phone on a dawn background
        vf = (f"{vf},scale=-2:940:flags=lanczos,pad=iw+28:ih+28:14:14:color=0x10132b[ph];"
              f"[2:v]fps=30,trim=duration={T:.3f}[bg];[bg][ph]overlay=(W-w)/2:(H-h)/2")
    else:
        vf = f"{vf},scale=1920:1080:flags=lanczos"
    vf += f",fade=t=in:st=0:d=0.25,fade=t=out:st={T-0.3:.2f}:d=0.3,format=yuv420p"
    afilter = f"[1:a]atempo={TEMPO},adelay={int(LEAD*1000)}|{int(LEAD*1000)},apad,atrim=duration={T:.3f}"
    voice_file = f"{VO}/s{n}.mp3" if os.path.exists(f"{VO}/s{n}.mp3") else f"{VO}/s{n}.wav"
    inputs = ["-i", src, "-i", voice_file]
    if n == PHONE:
        inputs += ["-loop", "1", "-t", f"{T:.2f}", "-i", "bg.png"]
    if n == HINDI and os.path.exists("vo/hindi.mp3"):
        nxt = next((m for m in marks[n] if any(k in m["value"] for k in ("S.N.S", "SNS", "One tap"))), None)  # sentence after the pause
        at = LEAD + ((nxt["time"] / 1000) / TEMPO - 2.25 if nxt else 9.0)
        inputs += ["-i", "vo/hindi.mp3"]
        afilter = (f"[1:a]atempo={TEMPO},adelay={int(LEAD*1000)}|{int(LEAD*1000)},apad,atrim=duration={T:.3f}[n];"
                   f"[2:a]atrim=0:2.2,afade=t=out:st=1.7:d=0.5,volume=0.9,adelay={int(at*1000)}|{int(at*1000)},apad,atrim=duration={T:.3f}[h];"
                   f"[n][h]amix=inputs=2:normalize=0")
    afilter += ",afade=t=out:st={:.2f}:d=0.25,aresample=48000[a]".format(T - 0.25)
    out = f"{SEG}/s{n}.mp4"
    run([*inputs, "-filter_complex", f"[0:v]{vf}[v];{afilter}", "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-t", f"{T:.3f}", out])
    segs.append(out)
    # captions for this scene
    ms = marks[n]
    for i, m in enumerate(ms):
        text = clean(m["value"])
        if not text:
            continue
        st = t0 + LEAD + m["time"] / 1000 / TEMPO
        en = t0 + LEAD + (ms[i + 1]["time"] / 1000 / TEMPO if i + 1 < len(ms) else D) - 0.05
        if n == HINDI and "Polly" in text:
            en = min(en, st + 3.2)
        srt.append(f"{idx}\n{ts(st)} --> {ts(en)}\n{text}\n"); idx += 1
    print(f"scene {n}: target {T:.1f}s, footage {L:.1f}s, speed x{f:.2f}")
    t0 += T

open(f"{SEG}/captions.srt", "w", encoding="utf-8").write("\n".join(srt))
open(f"{SEG}/concat.txt", "w").write("".join(f"file '{os.path.basename(s)}'\n" for s in segs))
run(["-f", "concat", "-safe", "0", "-i", f"{SEG}/concat.txt", "-c", "copy", f"{SEG}/joined.mp4"])
style = ("FontName=Segoe UI,FontSize=9,Bold=0,PrimaryColour=&H00FFFFFF,OutlineColour=&H00302838,BackColour=&H90000000,"
         "BorderStyle=1,Outline=0.7,Shadow=0.6,MarginV=12,Alignment=2")
run(["-i", f"{SEG}/joined.mp4", "-vf", f"subtitles={SEG}/captions.srt:force_style='{style}'", "-c:v", "libx264", "-preset", "medium",
     "-crf", "20", "-c:a", "copy", "-movflags", "+faststart", OUT])
print("TOTAL", round(t0, 1), "s ->", OUT)
