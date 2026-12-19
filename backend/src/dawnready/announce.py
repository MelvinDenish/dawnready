"""Multilingual participant announcements (EN / HI / TA) + Amazon Polly audio."""
from __future__ import annotations

import re

from . import llm
from .util import parse_iso

LANGS = {"en": "English", "hi": "Hindi", "ta": "Tamil"}
POLLY_VOICES = {"en": ("Kajal", "en-IN"), "hi": ("Kajal", "hi-IN")}  # Polly has no Tamil voice

_REASON_KEYS = {
    "AIR": {"en": "air quality is too polluted for this activity", "hi": "इस गतिविधि के लिए हवा बहुत प्रदूषित है", "ta": "இந்தச் செயல்பாட்டுக்குக் காற்று மிகவும் மாசடைந்துள்ளது"},
    "VIS": {"en": "fog has reduced visibility", "hi": "कोहरे के कारण दृश्यता कम है", "ta": "மூடுபனியால் பார்வைத் தூரம் குறைந்துள்ளது"},
    "GRD": {"en": "the ground check shows low visibility", "hi": "मैदान की जाँच में दृश्यता कम पाई गई", "ta": "மைதான சோதனையில் பார்வைத் தூரம் குறைவு"},
    "WX-RAIN": {"en": "rain is expected", "hi": "बारिश की संभावना है", "ta": "மழை எதிர்பார்க்கப்படுகிறது"},
    "WX-WIND": {"en": "strong winds are expected", "hi": "तेज़ हवा चलने की संभावना है", "ta": "பலத்த காற்று எதிர்பார்க்கப்படுகிறது"},
    "THM": {"en": "it is very cold", "hi": "बहुत ठंड है", "ta": "கடுமையான குளிர் நிலவுகிறது"},
    "CRD": {"en": "people at the venue report worsening conditions", "hi": "मैदान से खराब स्थिति की रिपोर्ट मिली है", "ta": "மைதானத்தில் இருப்பவர்கள் மோசமான நிலையைத் தெரிவிக்கின்றனர்"},
    "DATA": {"en": "weather data could not be confirmed", "hi": "मौसम डेटा की पुष्टि नहीं हो सकी", "ta": "வானிலைத் தரவை உறுதிப்படுத்த முடியவில்லை"},
}

_TEMPLATES = {
    "en": {
        "GREEN": "✅ {name} is ON for {time}. Conditions at {venue} passed DawnReady's readiness checks. Please arrive on time and warm up gradually.",
        "DELAY": "⏸️ {name}: the {time} start is ON HOLD because {reason}. We will reassess at {next}. Please wait before leaving home.",
        "STOP": "⛔ {name} will NOT start at {time} because {reason}. Please do not travel to {venue}. New timing will be shared soon.",
        "REASSESS": "🔄 {name}: conditions are being re-checked because {reason}. Next update by {next}. Please hold off travelling.",
    },
    "hi": {
        "GREEN": "✅ {name} {time} बजे तय समय पर होगा। {venue} की स्थितियाँ DawnReady की जाँच में ठीक पाई गईं। कृपया समय पर पहुँचें और धीरे-धीरे वार्म-अप करें।",
        "DELAY": "⏸️ {name}: {time} बजे की शुरुआत फ़िलहाल रोकी गई है क्योंकि {reason}। हम {next} बजे फिर से जाँच करेंगे। कृपया घर से निकलने से पहले प्रतीक्षा करें।",
        "STOP": "⛔ {name} {time} बजे शुरू नहीं होगा क्योंकि {reason}। कृपया {venue} की ओर यात्रा न करें। नया समय जल्द बताया जाएगा।",
        "REASSESS": "🔄 {name}: स्थितियों की दोबारा जाँच हो रही है क्योंकि {reason}। अगला अपडेट {next} बजे तक। कृपया अभी यात्रा न करें।",
    },
    "ta": {
        "GREEN": "✅ {name} {time} மணிக்கு திட்டமிட்டபடி நடைபெறும். {venue} நிலைமைகள் DawnReady சோதனைகளில் சரியாக உள்ளன. நேரத்திற்கு வந்து மெதுவாக வார்ம்-அப் செய்யவும்.",
        "DELAY": "⏸️ {name}: {time} தொடக்கம் தற்காலிகமாக நிறுத்தப்பட்டுள்ளது, ஏனெனில் {reason}. {next} மணிக்கு மீண்டும் சரிபார்ப்போம். வீட்டை விட்டுப் புறப்படும் முன் காத்திருக்கவும்.",
        "STOP": "⛔ {name} {time} மணிக்குத் தொடங்காது, ஏனெனில் {reason}. தயவுசெய்து {venue} க்குப் பயணம் செய்ய வேண்டாம். புதிய நேரம் விரைவில் அறிவிக்கப்படும்.",
        "REASSESS": "🔄 {name}: நிலைமைகள் மீண்டும் சரிபார்க்கப்படுகின்றன, ஏனெனில் {reason}. அடுத்த புதுப்பிப்பு {next} மணிக்குள். தயவுசெய்து இப்போது பயணம் செய்ய வேண்டாம்.",
    },
}
_LINK = {"en": "Live status: {link}", "hi": "लाइव स्थिति: {link}", "ta": "நேரடி நிலை: {link}"}
_JOIN = {"en": " and ", "hi": " और ", "ta": "; மேலும் "}


def _reason_keys(result: dict) -> list[str]:
    keys = []
    for t in result.get("ruleTrace", []):
        if t["effect"] not in ("DELAY", "STOP", "REASSESS"):
            continue
        rid = t["ruleId"]
        k = ("AIR" if rid.startswith("AIR") else "GRD" if rid.startswith("GRD")
             else "VIS" if rid.startswith("VIS") else "WX-RAIN" if "RAIN" in rid
             else "WX-WIND" if "WIND" in rid else "THM" if rid.startswith("THM")
             else "CRD" if rid.startswith("CRD") else "DATA")
        if k not in keys:
            keys.append(k)
    return keys[:2] or ["DATA"]


def _fmt_time(iso: str | None) -> str:
    if not iso:
        return "—"
    return parse_iso(iso).strftime("%I:%M %p").lstrip("0")


def template(event: dict, result: dict, link: str, next_check: str | None) -> dict:
    d = result["decision"]
    venue = (event.get("venues") or [{}])[0].get("name", "the venue")
    out = {}
    for lang in LANGS:
        reason = _JOIN[lang].join(_REASON_KEYS[k][lang] for k in _reason_keys(result))
        body = _TEMPLATES[lang][d].format(name=event.get("name", "Event"), time=_fmt_time(event.get("startTime")),
                                          venue=venue, reason=reason, next=_fmt_time(next_check))
        out[lang] = f"{body}\n{_LINK[lang].format(link=link)}"
    return out


EMOJI = {"GREEN": "✅", "DELAY": "⏸️", "STOP": "⛔", "REASSESS": "🔄"}
_STATUS_WORDS = {"GREEN": ["GREEN", "GO"], "DELAY": ["DELAY", "HOLD", "ON HOLD"], "STOP": ["STOP"],
                 "REASSESS": ["REASSESS", "RECHECK"]}
_EMOJI_RE = re.compile(r"^[\s✅⏸️⛔🔄\u2705\u23F8\uFE0F\u26D4\U0001F504]+")
_LABEL_RE = re.compile(r"^(GREEN|DELAY|STOP|REASSESS|GO|HOLD|RECHECK)\s*[:\-–—]\s*", re.IGNORECASE)


def canonicalise(text: str, decision: str) -> str:
    """Drop any status emoji/label the model wrote and prefix the one the rules engine decided."""
    t = _LABEL_RE.sub("", _EMOJI_RE.sub("", text.strip()))
    return f"{EMOJI[decision]} {t}"


def contradicts(text: str, decision: str) -> bool:
    """True if the text names a different decision (e.g. 'GREEN' in a STOP announcement)."""
    up = text.upper()
    if any(e in text for d, e in EMOJI.items() if d != decision):
        return True
    for d, words in _STATUS_WORDS.items():
        if d != decision and any(re.search(rf"\b{w}\b", up) for w in words if w != "GO"):
            return True
    return False


SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["GREEN", "DELAY", "STOP", "REASSESS"]},
        "en": {"type": "string"}, "hi": {"type": "string"}, "ta": {"type": "string"},
    },
    "required": ["decision", "en", "hi", "ta"],
}
SYSTEM = """You write short WhatsApp announcements for participants of an outdoor event in India.
The readiness decision is FINAL and comes from a rules engine — state it clearly, never soften or change it.
Write three versions: English (en), Hindi in Devanagari (hi) and Tamil in Tamil script (ta).
Each: max 3 sentences. Do NOT write any status emoji or status label (DawnReady adds it). Mention the event name,
the planned time, the main reason in plain words, and what participants should do now. Do NOT include the link.
No medical advice; never say masks make exercise safe."""


def generate(event: dict, result: dict, advisory: dict, link: str, next_check: str | None) -> dict:
    base = template(event, result, link, next_check)
    try:
        import json
        ctx = {"event": event.get("name"), "plannedTime": _fmt_time(event.get("startTime")),
               "venue": (event.get("venues") or [{}])[0].get("name"), "decision": result["decision"],
               "reasons": result["reasons"][:3], "nextCheck": _fmt_time(next_check),
               "summary": advisory.get("summary")}
        r = llm.call_tool(SYSTEM, json.dumps(ctx, ensure_ascii=False), "write_announcements", SCHEMA,
                          "Return the three-language announcement.", max_tokens=900)
        out = r["input"]
        d = result["decision"]
        if out.get("decision") != d or any(not out.get(l) for l in LANGS):
            return {"texts": base, "source": "template", "bedrockRejected": "decision mismatch or missing language"}
        texts = {l: canonicalise(out[l], d) for l in LANGS}
        if any(contradicts(texts[l], d) for l in LANGS) or re.search(r"mask|breathing exercise", " ".join(texts.values()), re.I):
            return {"texts": base, "source": "template", "bedrockRejected": "announcement text contradicted the decision"}
        texts = {l: f"{texts[l]}\n{_LINK[l].format(link=link)}" for l in LANGS}
        return {"texts": texts, "source": "bedrock", "modelId": r["modelId"], "latencyMs": r["latencyMs"]}
    except Exception as e:  # noqa: BLE001
        return {"texts": base, "source": "template", "bedrockError": str(e)[:300]}


def synthesize(texts: dict, bucket: str, prefix: str) -> dict:
    """Render EN + HI announcements to MP3 with Amazon Polly; returns {lang: s3Key}."""
    import boto3
    polly = boto3.client("polly")
    s3 = boto3.client("s3")
    keys = {}
    for lang, (voice, code) in POLLY_VOICES.items():
        text = texts.get(lang)
        if not text:
            continue
        spoken = text.split("\n")[0]
        for emo in ("✅", "⏸️", "⛔", "🔄"):
            spoken = spoken.replace(emo, "")
        try:
            audio = polly.synthesize_speech(Text=spoken.strip(), VoiceId=voice, LanguageCode=code,
                                            Engine="neural", OutputFormat="mp3")
            key = f"{prefix}/{lang}.mp3"
            s3.put_object(Bucket=bucket, Key=key, Body=audio["AudioStream"].read(), ContentType="audio/mpeg")
            keys[lang] = key
        except Exception as e:  # noqa: BLE001
            keys[f"{lang}_error"] = str(e)[:200]
    return keys
