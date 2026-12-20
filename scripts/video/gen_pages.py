import sys, json
V = sys.argv[1]
import os
TEMPO, LEAD = float(os.environ.get("TEMPO", 1.05)), 0.15
al = {int(k): v for k, v in json.load(open(os.environ.get("ALIGN", f"{V}/v2/vo/alignment.json"))).items()}
def t(scene, phrase, nth=0):
    text = "".join(al[scene]["chars"]).lower(); i = -1
    for cand in (phrase.lower(), phrase.lower().replace(" ", "")):
        i = -1
        for _ in range(nth + 1):
            i = text.find(cand, i + 1)
        if i >= 0: break
    if i < 0: raise SystemExit(f"missing '{phrase}' in scene {scene}")
    return round(LEAD + al[scene]["starts"][i] / TEMPO, 2)
T = {"users": 0.6, "front": t(7, "React"), "api": t(7, "Amazon API"), "cog": t(7, "Cognito"), "lam": t(7, "four Python"),
     "f1": t(7, "Flow one"), "eb": t(7, "EventBridge"), "assess": t(7, "assess function"), "meteo": t(7, "pulls the forecast"),
     "ddb": t(7, "saves the result"), "f2": t(7, "Flow two"), "s3": t(7, "ground photo"), "rek": t(7, "triggers Rekognition"),
     "f3": t(7, "Flow three"), "stream": t(7, "stream wakes"), "bed": t(7, "Bedrock"), "polly": t(7, "Polly"), "sns": t(7, "S N S"),
     "end": LEAD + al[7]["starts"][-1] / TEMPO}
T["loc"] = T["lam"] + 0.7
FONT = '<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,500..800&family=Instrument+Sans:wght@400..700&display=swap" rel="stylesheet">'
BASE = """html,body{margin:0;width:1600px;height:900px;overflow:hidden;font-family:"Instrument Sans",sans-serif;color:#fff}
body{background:radial-gradient(1100px 520px at 82% 120%,rgba(242,163,58,.28),transparent 60%),radial-gradient(900px 600px at -10% -20%,rgba(90,110,220,.25),transparent 60%),linear-gradient(180deg,#121633 0%,#1f2450 60%,#2c3166 100%)}
h1{font-family:"Bricolage Grotesque";font-weight:800;letter-spacing:-.02em;margin:0}
.in{opacity:0;transform:translateY(10px) scale(.96);animation:in .5s cubic-bezier(.2,.7,.2,1) forwards}
@keyframes in{to{opacity:1;transform:none}}
"""
N = {
 "users": (40, 380, 190, 110, "People", "Organisers &amp; participants, browser or phone", ""),
 "front": (275, 380, 200, 110, "AWS Amplify", "React · TypeScript · Vite front end", ""),
 "api": (520, 380, 200, 110, "Amazon API Gateway", "One HTTP API for the app", ""),
 "cog": (540, 528, 160, 58, "Amazon Cognito", "Organiser sign-in", "sm"),
 "eb": (1100, 150, 210, 80, "EventBridge Scheduler", "Checks at T-3h, 1h, 30m", "f1"),
 "meteo": (1340, 150, 210, 80, "Open-Meteo", "Weather + air quality", "f1 ext"),
 "ddb": (1100, 300, 210, 80, "Amazon DynamoDB", "History + Streams", "f1"),
 "loc": (1340, 300, 210, 80, "Location Service", "Venue search", ""),
 "s3": (1100, 450, 210, 80, "Amazon S3", "Ground photos", "f2"),
 "rek": (1340, 450, 210, 80, "Amazon Rekognition", "Markers &amp; fog", "f2"),
 "bed": (1100, 600, 210, 80, "Amazon Bedrock", "Explains, translates", "f3"),
 "polly": (1340, 600, 210, 80, "Amazon Polly", "Hindi &amp; English audio", "f3"),
 "sns": (1100, 730, 210, 80, "Amazon SNS", "Email alerts", "f3"),
}
CHIPS = [(790, 265, "api", "routes &amp; validation", "lam"), (790, 375, "assess", "forecast + rules", "assess"),
         (790, 485, "groundcheck", "photo analysis", "rek"), (790, 595, "notifier", "alerts &amp; audio", "stream")]
L = [
 ("M230 435 L275 435", "base", "front"), ("M475 435 L520 435", "base", "api"), ("M620 528 L620 490", "base", "cog"),
 ("M720 435 L790 305", "base", "lam"), ("M1000 290 L1080 290 L1080 272 L1445 272 L1445 300", "base", "loc"),
 ("M1100 190 L1040 190 L1040 405 L1000 405", "f1", "eb"), ("M1000 400 L1060 400 L1060 118 L1445 118 L1445 150", "f1", "meteo"),
 ("M1000 420 L1100 345", "f1", "ddb"),
 ("M135 490 L135 845 L1090 845 L1090 515 L1100 515", "f2", "s3"), ("M1100 490 L1000 525", "f2", "rek"), ("M1310 490 L1340 490", "f2", "rek"),
 ("M1100 360 L1000 630", "f3", "stream"), ("M1000 640 L1100 640", "f3", "bed"),
 ("M1000 655 L1080 655 L1080 705 L1325 705 L1325 640 L1340 640", "f3", "polly"), ("M1000 668 L1060 668 L1060 770 L1100 770", "f3", "sns"),
]
COL = {"base": "rgba(255,255,255,.55)", "f1": "#F2A33A", "f2": "#3DD6C6", "f3": "#FF7EB6"}
def dl(x): return f"animation-delay:{x:.2f}s"
nodes = "".join(f'<div class="node in {c}" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px;{dl(T[k])}"><div class="t">{ti}</div><div class="s">{su}</div></div>'
                for k, (x, y, w, h, ti, su, c) in N.items())
chips = "".join(f'<div class="chip in" style="left:{x}px;top:{y}px;{dl(T[rk])}"><div class="t">{nm}</div><div class="s">{su}</div></div>' for x, y, nm, su, rk in CHIPS)
paths, pulses = "", ""
for d, f, k in L:
    paths += f'<path d="{d}" pathLength="1" class="draw" style="stroke:{COL[f]};{dl(T[k])}"/>'
    if f != "base":
        for j in range(2):
            s = T[k] + 0.5 + j * 0.9
            pulses += f'<div class="pulse" style="offset-path:path(\'{d}\');background:{COL[f]};box-shadow:0 0 14px {COL[f]};animation-delay:{s:.2f}s,{s:.2f}s"></div>'
labels = [("f1", "1 · Scheduled checks", T["f1"], T["f2"]), ("f2", "2 · Ground photos", T["f2"], T["f3"]), ("f3", "3 · Status alerts", T["f3"], T["end"] + 5)]
lab = "".join(f'<div class="lbl" style="color:{COL[c]};animation-delay:{a:.2f}s,{b:.2f}s">{txt}</div>' for c, txt, a, b in labels)
arch = f"""<!doctype html><html><head><meta charset="utf-8">{FONT}<style>{BASE}
.head{{position:absolute;left:40px;top:34px}} .kick{{font-size:20px;color:rgba(255,255,255,.7)}} h1{{font-size:54px}}
.sub{{font-size:19px;color:rgba(255,255,255,.75);margin-top:6px}}
.node{{position:absolute;box-sizing:border-box;padding:12px 15px;border-radius:16px;background:rgba(255,255,255,.09);border:1.5px solid rgba(255,255,255,.25);backdrop-filter:blur(3px)}}
.node .t{{font-weight:700;font-size:19px;line-height:1.15}} .node .s{{font-size:14.5px;opacity:.78;margin-top:4px;line-height:1.25}}
.node.sm{{padding:8px 12px}} .node.sm .t{{font-size:16px}} .node.sm .s{{font-size:12.5px}}
.node.f1{{border-color:rgba(242,163,58,.75)}} .node.f2{{border-color:rgba(61,214,198,.75)}} .node.f3{{border-color:rgba(255,126,182,.75)}} .node.ext{{border-style:dashed}}
.lgroup{{position:absolute;left:770px;top:215px;width:250px;height:480px;border-radius:22px;border:2px solid rgba(242,163,58,.9);background:rgba(242,163,58,.08)}}
.lgroup .cap{{position:absolute;top:-34px;left:4px;font-weight:700;font-size:20px;color:#FFD58A}}
.chip{{position:absolute;width:210px;height:80px;box-sizing:border-box;padding:12px 15px;border-radius:14px;background:rgba(18,22,51,.75);border:1px solid rgba(255,255,255,.22)}}
.chip .t{{font-family:ui-monospace,Consolas,monospace;font-size:19px;font-weight:700;color:#FFD58A}} .chip .s{{font-size:14px;opacity:.78;margin-top:4px}}
svg{{position:absolute;left:0;top:0}}
.draw{{fill:none;stroke-width:3;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1;stroke-dashoffset:1;animation:draw .8s ease-out forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.pulse{{position:absolute;left:0;top:0;width:11px;height:11px;border-radius:50%;offset-rotate:0deg;opacity:0;animation:move 1.8s linear infinite,show .01s forwards}}
@keyframes move{{from{{offset-distance:0%}}to{{offset-distance:100%}}}} @keyframes show{{to{{opacity:1}}}}
.lbls{{position:absolute;left:1100px;top:40px;width:450px;height:60px}}
.lbl{{position:absolute;right:0;top:0;font-family:"Bricolage Grotesque";font-weight:800;font-size:34px;opacity:0;animation:lin .4s forwards,lout .4s forwards}}
@keyframes lin{{to{{opacity:1}}}} @keyframes lout{{from{{opacity:1}}to{{opacity:0}}}}
.in,.draw,.pulse,.lbl{{animation-play-state:paused!important}} body.go .in,body.go .draw,body.go .pulse,body.go .lbl{{animation-play-state:running!important}}
</style></head><body>
<div class="head"><div class="kick in" style="{dl(0.1)}">DawnReady</div><h1 class="in" style="{dl(0.2)}">Tech stack &amp; architecture</h1>
<div class="sub in" style="{dl(0.4)}">React · TypeScript · Python · fully serverless on AWS</div></div>
<div class="lbls">{lab}</div>
<svg width="1600" height="900">{paths}</svg>
<div class="lgroup in" style="{dl(T['lam'])}"><div class="cap">AWS Lambda · Python</div></div>
{nodes}{chips}{pulses}
</body></html>"""
open(os.environ.get("OUT_ARCH", f"{V}/v2/arch.html"), "w", encoding="utf-8").write(arch)
U = {"i1": t(10, "First"), "i1b": t(10, "Bedrock once"), "i2": t(10, "Second"), "i3": t(10, "Third"), "i4": t(10, "And finally")}
items = [("i1", "AI explains. Rules decide.", "i1b", "Bedrock once announced “Go” for an event that was a Stop. Now every model answer passes validators that reject contradictions."),
         ("i2", "The ground beats the forecast", "i2", "A photo from the venue catches fog that weather models miss."),
         ("i3", "Missing data never means Go", "i3", "When a source is down, the honest answer is Recheck."),
         ("i4", "Serverless + event-driven", "i4", "13 AWS services, shipped end to end in under three days.")]
cards = "".join(f'<div class="card in" style="{dl(U[k])}"><div class="n">{i+1}</div><div class="h">{h}</div><div class="p in" style="{dl(U[pk] + (0.35 if pk == k else 0))}">{p}</div></div>'
                for i, (k, h, pk, p) in enumerate(items))
learn = f"""<!doctype html><html><head><meta charset="utf-8">{FONT}<style>{BASE}
.wrap{{padding:70px 110px}} .kick{{font-size:24px;color:#FFD58A}} h1{{font-size:68px;margin:4px 0 40px}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:26px}}
.card{{position:relative;padding:28px 30px 30px 100px;border-radius:22px;background:rgba(255,255,255,.08);border:1.5px solid rgba(255,255,255,.2);min-height:150px}}
.card:first-child{{border-color:rgba(242,163,58,.85);background:rgba(242,163,58,.1)}}
.n{{position:absolute;left:30px;top:22px;font-family:"Bricolage Grotesque";font-weight:800;font-size:54px;color:#F2A33A}}
.h{{font-family:"Bricolage Grotesque";font-weight:700;font-size:32px;line-height:1.15}}
.p{{font-size:21px;color:rgba(255,255,255,.85);margin-top:10px;line-height:1.4}}
.next{{margin-top:34px;font-size:22px;color:rgba(255,255,255,.9)}} .next span{{display:inline-block;margin-right:14px;padding:6px 14px;border-radius:999px;background:#F2A33A;color:#1C2142;font-weight:700}}
.in,.draw,.pulse,.lbl{{animation-play-state:paused!important}} body.go .in,body.go .draw,body.go .pulse,body.go .lbl{{animation-play-state:running!important}}
</style></head><body><div class="wrap">
<div class="kick in" style="{dl(0.1)}">Learning &amp; growth</div><h1 class="in" style="{dl(0.2)}">What we learned building DawnReady</h1>
<div class="grid">{cards}</div>
<div class="next in" style="{dl(U['i4'] + 2.2)}"><span>What's next</span> Route-level checks for marathons · official CPCB station data · WhatsApp Business alerts</div>
</div></body></html>"""
open(os.environ.get("OUT_LEARN", f"{V}/v2/learn.html"), "w", encoding="utf-8").write(learn)
print("written", T["end"])
