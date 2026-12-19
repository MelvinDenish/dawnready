"""HTTP API (API Gateway HTTP API → Lambda) for DawnReady.

Organizer routes are protected by a Cognito JWT authorizer (configured in the
template); public routes have no authorizer and expose a sanitised view only.
"""
from __future__ import annotations

import base64
import hmac
import json
import logging
import os
import re
from datetime import timedelta

import boto3
from botocore.config import Config

from dawnready import announce, copilot, pipeline, profiles, schedule, store
from dawnready.util import new_id, new_token, now_ist, parse_iso, sha

log = logging.getLogger()
log.setLevel(logging.INFO)

BUCKET = os.environ.get("BUCKET", "")
APP_URL = os.environ.get("APP_URL", "http://localhost:5173").rstrip("/")
_s3 = boto3.client("s3", config=Config(signature_version="s3v4", s3={"addressing_style": "virtual"}))
_sns = boto3.client("sns")
_geo = None


def _geo_client():
    global _geo
    if _geo is None:
        _geo = boto3.client("geo-places")
    return _geo


def _mask(email: str) -> str:
    user, _, dom = email.partition("@")
    return (user[:2] + "***@" + dom) if dom else "***"


def _subscriptions(topic: str) -> list[dict]:
    out, token = [], None
    while True:
        kw = {"TopicArn": topic, **({"NextToken": token} if token else {})}
        r = _sns.list_subscriptions_by_topic(**kw)
        for x in r.get("Subscriptions", []):
            if x.get("Protocol") == "email":
                arn = x.get("SubscriptionArn", "")
                out.append({"email": x.get("Endpoint", ""),
                            "status": "pending" if arn.startswith("PendingConfirmation") else
                                      "confirmed" if arn.startswith("arn:") else "deleted"})
        token = r.get("NextToken")
        if not token:
            return out

MAX_UPLOAD = 10 * 1024 * 1024
CROWD_TYPES = {"worsening", "improving", "rain", "slippery", "smoke"}
PRIVATE_FIELDS = {"organizerId", "reporterToken", "snsTopicArn", "organizerEmail", "followupAt"}


class HttpError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status, self.message = status, message


def _resp(status: int, body) -> dict:
    return {"statusCode": status, "headers": {"Content-Type": "application/json",
                                              "Cache-Control": "no-store"},
            "body": json.dumps(body, default=str, ensure_ascii=False)}


def _body(event) -> dict:
    raw = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise HttpError(400, "invalid JSON body") from e


def _claims(event) -> dict:
    return ((event.get("requestContext") or {}).get("authorizer") or {}).get("jwt", {}).get("claims", {})


def _owned(event, event_id: str) -> dict:
    ev = store.get_event(event_id)
    if not ev:
        raise HttpError(404, "event not found")
    if ev.get("organizerId") != _claims(event).get("sub"):
        raise HttpError(403, "not your event")
    return ev


def _presign_get(key: str | None, expires: int = 3600) -> str | None:
    if not key:
        return None
    return _s3.generate_presigned_url("get_object", Params={"Bucket": BUCKET, "Key": key}, ExpiresIn=expires)


def _links(ev: dict) -> dict:
    eid = ev["eventId"]
    return {"public": f"{APP_URL}/e/{eid}", "reporter": f"{APP_URL}/v/{eid}?t={ev.get('reporterToken')}",
            "poster": f"{APP_URL}/e/{eid}/poster", "kit": f"{APP_URL}/kit"}


def _client_ip(event) -> str:
    return ((event.get("requestContext") or {}).get("http") or {}).get("sourceIp", "0.0.0.0")


def _device_hash(event, body=None) -> str:
    """Per-device identity = server-observed IP + client device id (shared campus/carrier IPs still work)."""
    dev = str((body or {}).get("deviceId", ""))[:64]
    return sha(f"dawnready|{_client_ip(event)}|{dev}")[:24]


def _ip_hash(event) -> str:
    return sha(f"dawnready-ip|{_client_ip(event)}")[:24]


MAX_DEVICES_PER_IP = 12  # bounds how much one IP can contribute, whatever device ids it invents


def _with_media(ev: dict) -> dict:
    ev = dict(ev)
    ann = ev.get("announcement")
    if ann and ann.get("audio"):
        ann = dict(ann)
        ann["audioUrls"] = {k: _presign_get(v) for k, v in ann["audio"].items() if not k.endswith("_error")}
        ev["announcement"] = ann
    latest = ev.get("latest") or {}
    g = latest.get("ground")
    if g and g.get("s3Key"):
        latest = dict(latest)
        latest["ground"] = {**g, "photoUrl": _presign_get(g["s3Key"])}
        ev["latest"] = latest
    return ev


def _validate_event(b: dict, partial: bool = False) -> dict:
    out = {}
    if not partial or "name" in b:
        name = re.sub(r"[\x00-\x1f\x7f]", " ", str(b.get("name", ""))).strip()
        if not (3 <= len(name) <= 80):
            raise HttpError(400, "name must be 3-80 characters")
        out["name"] = name
    if not partial or "activity" in b:
        if b.get("activity") not in profiles.PROFILES:
            raise HttpError(400, f"activity must be one of {list(profiles.PROFILES)}")
        out["activity"] = b["activity"]
    if "intensity" in b:
        if b["intensity"] not in profiles.INTENSITIES:
            raise HttpError(400, "invalid intensity")
        out["intensity"] = b["intensity"]
    if not partial or "startTime" in b:
        try:
            st = parse_iso(b["startTime"])
        except Exception as e:  # noqa: BLE001
            raise HttpError(400, "startTime must be ISO-8601") from e
        if st < now_ist() - timedelta(hours=12) or st > now_ist() + timedelta(days=4):
            raise HttpError(400, "Pick a start within the next 4 days — that is as far as the air-quality forecast reliably reaches")
        out["startTime"] = st.isoformat()
    if not partial or "venues" in b:
        vs = b.get("venues") or []
        if not (1 <= len(vs) <= 3):
            raise HttpError(400, "provide 1-3 venues (primary first)")
        clean = []
        for v in vs:
            try:
                lat, lon = float(v["lat"]), float(v["lon"])
            except Exception as e:  # noqa: BLE001
                raise HttpError(400, "venue lat/lon required") from e
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise HttpError(400, "venue coordinates out of range")
            clean.append({"name": re.sub(r"[\x00-\x1f\x7f]", " ", str(v.get("name") or "Venue")).strip()[:80] or "Venue",
                          "lat": lat, "lon": lon,
                          "indoor": bool(v.get("indoor"))})
        out["venues"] = clean
    for k, lo, hi in (("durationMin", 15, 600), ("headcount", 1, 100000)):
        if k in b and b[k] is not None:
            try:
                n = int(b[k])
            except Exception as e:  # noqa: BLE001
                raise HttpError(400, f"{k} must be a number") from e
            if not lo <= n <= hi:
                raise HttpError(400, f"{k} out of range")
            out[k] = n
    if "sensitive" in b:
        out["sensitive"] = bool(b["sensitive"])
    return out


# ------------------------------------------------------------------ organizer
def create_event(event, b, ctx=None):
    data = _validate_event(b)
    claims = _claims(event)
    eid = new_id("", 8)
    ev = {"eventId": eid, "organizerId": claims.get("sub"), "organizerEmail": claims.get("email"),
          "intensity": profiles.PROFILES[data["activity"]]["default_intensity"], "durationMin": 90,
          "sensitive": False, **data, "status": "SCHEDULED", "createdAt": now_ist().isoformat(),
          "reporterToken": new_token(), "feed": []}
    try:
        topic = _sns.create_topic(Name=f"dawnready-{eid}", Attributes={"DisplayName": "DawnReady"},
                                  Tags=[{"Key": "app", "Value": "dawnready"}])
        ev["snsTopicArn"] = topic["TopicArn"]
    except Exception as e:  # noqa: BLE001
        log.warning("sns topic failed: %s", e)
    store.put_event(ev)
    if b.get("notifyMe") and claims.get("email") and ev.get("snsTopicArn"):
        try:
            _sns.subscribe(TopicArn=ev["snsTopicArn"], Protocol="email", Endpoint=claims["email"])
        except Exception as e:  # noqa: BLE001
            log.warning("organiser subscribe failed: %s", e)
    try:
        ev["schedules"] = schedule.create_checkpoints(eid, ev["startTime"])
        store.update_event(eid, {"schedules": ev["schedules"]})
    except Exception as e:  # noqa: BLE001
        log.warning("schedules failed: %s", e)
        ev["schedules"] = []
    store.append_feed(eid, {"type": "created", "text": f"Event created; {len(ev['schedules'])} automatic checks scheduled"})
    a = pipeline.run(eid, "preview", request_id=ctx, function_name="api")
    ev = store.get_event(eid)
    return 201, {"event": _with_media(ev), "links": _links(ev), "assessment": a}


def list_events(event, _b, ctx=None):
    sub = _claims(event).get("sub")
    evs = store.list_events_for(sub)
    return 200, {"events": [{k: e.get(k) for k in ("eventId", "name", "activity", "startTime", "status", "score",
                                                    "confidence", "venues", "nextCheck", "updatedAt", "sensitive",
                                                    "groundStatus")} for e in evs]}


def get_event(event, _b, eid, ctx=None):
    ev = _owned(event, eid)
    return 200, {"event": _with_media(ev), "links": _links(ev),
                 "profile": profiles.effective(ev["activity"], ev.get("intensity"), ev.get("sensitive"),
                                               ev.get("durationMin"))}


def patch_event(event, b, eid, ctx=None):
    _owned(event, eid)
    data = _validate_event(b, partial=True)
    if not data:
        raise HttpError(400, "nothing to update")
    store.update_event(eid, data)
    note = []
    if "startTime" in data:
        n = schedule.delete_for(eid)
        sch = schedule.create_checkpoints(eid, data["startTime"])
        store.update_event(eid, {"schedules": sch, "followupAt": None})
        note.append(f"start moved to {parse_iso(data['startTime']).strftime('%I:%M %p').lstrip('0')}, checks rescheduled")
    if "venues" in data:
        note.append(f"primary venue: {data['venues'][0]['name']}")
    store.append_feed(eid, {"type": "edit", "text": "Event updated: " + ("; ".join(note) or "details changed")})
    a = pipeline.run(eid, "manual:edit", request_id=ctx, function_name="api")
    return 200, {"event": _with_media(store.get_event(eid)), "assessment": a}


def cancel_event(event, _b, eid, ctx=None):
    _owned(event, eid)
    n = schedule.delete_for(eid)
    ev = store.update_event(eid, {"status": "CANCELLED", "statusChangedAt": now_ist().isoformat()})
    store.append_feed(eid, {"type": "cancel", "text": "Event cancelled by the organiser"})
    return 200, {"event": ev}


def reassess(event, b, eid, ctx=None):
    _owned(event, eid)
    sim = b.get("simulate") if isinstance(b.get("simulate"), dict) else None
    a = pipeline.run(eid, "simulation" if sim else "manual", request_id=ctx, function_name="api", simulate=sim)
    return 200, {"assessment": a, "event": _with_media(store.get_event(eid))}


def test_schedule(event, b, eid, ctx=None):
    _owned(event, eid)
    minutes = max(1, min(10, int(b.get("minutes") or 2)))
    s = schedule.create_test(eid, minutes)
    store.append_feed(eid, {"type": "schedule", "text": f"Test check scheduled for {parse_iso(s['at']).strftime('%I:%M %p').lstrip('0')}"})
    return 201, {"schedule": s}


def list_schedules(event, _b, eid, ctx=None):
    _owned(event, eid)
    return 200, {"schedules": schedule.pending_for(eid)}


def history(event, _b, eid, ctx=None):
    _owned(event, eid)
    return 200, {"assessments": store.history(eid, 60)}


def window(event, _b, eid, ctx=None):
    ev = _owned(event, eid)
    act = (event.get("queryStringParameters") or {}).get("activity")
    if act and act not in profiles.PROFILES:
        raise HttpError(400, "unknown activity")
    return 200, pipeline.window(ev, activity=act)


def override(event, b, eid, ctx=None):
    ev = _owned(event, eid)
    reason = str(b.get("reason", "")).strip()
    if len(reason) < 10:
        raise HttpError(400, "a reason of at least 10 characters is required")
    status = ev.get("status")
    if status not in ("DELAY", "STOP"):
        raise HttpError(409, f"override only applies to DELAY or STOP (current: {status})")
    if status == "STOP" and not b.get("acknowledgeStop"):
        raise HttpError(409, "STOP cannot be overridden silently — confirm the public acknowledgement")
    ov = {"by": "Organiser", "reason": reason[:400], "at": now_ist().isoformat(),
          "fromStatus": status, "public": True}
    store.update_event(eid, {"override": ov})
    store.append_feed(eid, {"type": "override", "text": f"Organiser chose to proceed despite {pipeline.WORD[status]}: {reason[:120]}"})
    return 200, {"override": ov}


def clear_override(event, _b, eid, ctx=None):
    _owned(event, eid)
    store.update_event(eid, {"override": None})
    store.append_feed(eid, {"type": "override", "text": "Organiser override withdrawn"})
    return 200, {"ok": True}


def announcements(event, b, eid, ctx=None):
    ev = _owned(event, eid)
    hist = store.history(eid, 1)
    if not hist:
        raise HttpError(409, "no assessment yet")
    a = hist[0]
    texts = b.get("texts") if isinstance(b.get("texts"), dict) else None
    if texts:  # organiser-edited drafts → publish as-is
        texts = {k: str(v)[:1200] for k, v in texts.items() if k in announce.LANGS}
        gen = {"texts": texts, "source": "organiser-edited"}
    else:
        gen = announce.generate(ev, a, a.get("advisory") or {}, f"{APP_URL}/e/{eid}", ev.get("nextCheck"))
    audio = (announce.synthesize(gen["texts"], BUCKET, f"media/{eid}/{a['assessmentId']}-{new_id('', 4)}")
             if b.get("audio", True) else {})
    ann = {"status": a["decision"], "texts": gen["texts"], "audio": audio, "source": gen.get("source"),
           "modelId": gen.get("modelId"), "at": now_ist().isoformat(), "assessmentId": a["assessmentId"],
           "bedrockError": gen.get("bedrockError")}
    store.update_event(eid, {"announcement": ann})
    store.append_feed(eid, {"type": "announcement", "text": "Announcement updated" + (" with your edits" if gen.get("source") == "organiser-edited" else "")})
    return 200, {"announcement": _with_media({"announcement": ann})["announcement"]}


def notify(event, _b, eid, ctx=None):
    ev = _owned(event, eid)
    ann = ev.get("announcement")
    if not ann or not ev.get("snsTopicArn"):
        raise HttpError(409, "publish an announcement first")
    msg = "\n\n".join(ann["texts"].get(lang, "") for lang in ("en", "hi", "ta"))
    subj = re.sub(r"[^\x20-\x7E]", "", f"DawnReady: {ev['name']} - {ev['status']}")[:99]
    r = _sns.publish(TopicArn=ev["snsTopicArn"], Subject=subj, Message=msg)
    store.append_feed(eid, {"type": "notify", "snsMessageId": r["MessageId"], "text": "Announcement emailed to subscribers"})
    return 200, {"messageId": r["MessageId"]}


def ask(event, b, eid, ctx=None):
    ev = _owned(event, eid)
    q = str(b.get("question", "")).strip()
    if not q:
        raise HttpError(400, "question required")
    if not store.reserve_quota(eid, "copilot", 1, 150, now_ist().strftime("%Y-%m-%d")):
        raise HttpError(429, "You've asked a lot of questions today. Try again tomorrow, or use the Start window tab.")
    return 200, copilot.ask(ev, q, b.get("history"))


def report(event, _b, eid, ctx=None):
    return 200, copilot.report(_owned(event, eid))


def organizer_observations(event, _b, eid, ctx=None):
    _owned(event, eid)
    obs = store.list_observations(eid, 25)
    for o in obs:
        o["photoUrl"] = _presign_get(o.get("s3Key"))
    return 200, {"observations": obs}


def _presign_photo(eid: str, role: str, trusted: bool, device: str | None, note: str | None, ctype: str,
                  ip_hash: str | None = None) -> dict:
    if ctype not in ("image/jpeg", "image/png"):
        raise HttpError(400, "photo must be JPEG or PNG")
    obs_id = new_id("o", 8)
    ext = "png" if ctype == "image/png" else "jpg"
    key = f"photos/{eid}/{obs_id}.{ext}"
    at = now_ist().isoformat()
    store.put_observation({"eventId": eid, "sk": f"{at}#{obs_id}", "obsId": obs_id, "at": at, "s3Key": key,
                           "uploaderRole": role, "trusted": trusted, "deviceHash": device, "ipHash": ip_hash,
                           "note": (note or "")[:200], "status": "uploading"})
    post = _s3.generate_presigned_post(Bucket=BUCKET, Key=key, Fields={"Content-Type": ctype},
                                       Conditions=[{"Content-Type": ctype}, ["content-length-range", 1, MAX_UPLOAD]],
                                       ExpiresIn=300)
    return {"obsId": obs_id, "upload": post, "s3Key": key}


def organizer_presign(event, b, eid, ctx=None):
    _owned(event, eid)
    return 200, _presign_photo(eid, "organiser", True, None, b.get("note"), b.get("contentType", "image/jpeg"))


def places(event, _b, ctx=None):
    qs = event.get("queryStringParameters") or {}
    q = str(qs.get("q", "")).strip()[:120]
    if len(q) < 3:
        return 200, {"results": []}
    try:
        bias = [float(qs["lon"]), float(qs["lat"])] if qs.get("lat") and qs.get("lon") else [78.9, 22.5]
    except ValueError:
        bias = [78.9, 22.5]
    r = _geo_client().search_text(QueryText=q, BiasPosition=bias, Filter={"IncludeCountries": ["IND"]},
                                  MaxResults=8)
    return 200, {"source": "Amazon Location Service", "results": [
        {"name": i.get("Title", "")[:80], "label": (i.get("Address") or {}).get("Label", "")[:160],
         "lon": i["Position"][0], "lat": i["Position"][1], "type": i.get("PlaceType")}
        for i in r.get("ResultItems", []) if i.get("Position")]}


def list_subscribers(event, _b, eid, ctx=None):
    ev = _owned(event, eid)
    if not ev.get("snsTopicArn"):
        return 200, {"subscribers": [], "confirmed": 0, "pending": 0}
    subs = [x for x in _subscriptions(ev["snsTopicArn"]) if x["status"] != "deleted"]
    return 200, {"subscribers": [{"email": _mask(x["email"]), "status": x["status"]} for x in subs],
                 "confirmed": sum(x["status"] == "confirmed" for x in subs),
                 "pending": sum(x["status"] == "pending" for x in subs)}


def add_subscribers(event, b, eid, ctx=None):
    ev = _owned(event, eid)
    if not ev.get("snsTopicArn"):
        raise HttpError(409, "this event has no notification topic")
    raw = b.get("emails") or []
    if isinstance(raw, str):
        raw = re.split(r"[\s,;]+", raw)
    emails = []
    for e in raw:
        e = str(e).strip().lower()
        if e and re.fullmatch(r"[^@\s]{1,64}@[^@\s]{1,190}\.[a-z]{2,}", e) and e not in emails:
            emails.append(e)
    if not emails:
        raise HttpError(400, "add at least one valid email address")
    if len(emails) > 50:
        raise HttpError(400, "add at most 50 addresses at a time")
    existing = {x["email"].lower() for x in _subscriptions(ev["snsTopicArn"]) if x["status"] != "deleted"}
    invited_today = [r for r in store.recent_crowd(eid, 24 * 60) if r.get("type") == "_invite"]
    recent_hashes = {r.get("emailHash") for r in invited_today}
    new = [e for e in emails if e not in existing and sha(e) not in recent_hashes]
    if new and not store.reserve_quota(eid, "invite", len(new), 200, now_ist().strftime("%Y-%m-%d")):
        raise HttpError(429, "Invitation limit reached for today (200 per event). Share the public page so people can subscribe themselves.")
    for e in new:
        _sns.subscribe(TopicArn=ev["snsTopicArn"], Protocol="email", Endpoint=e)
        at = now_ist().isoformat()
        store.put_crowd({"eventId": eid, "sk": f"{at}#{new_id('', 6)}", "at": at, "type": "_invite",
                         "emailHash": sha(e), "ttl": int((now_ist() + timedelta(hours=26)).timestamp())})
    store.append_feed(eid, {"type": "subscribe", "text": f"Organiser invited {len(new)} email subscriber(s)"})
    return 200, {"invited": len(new), "alreadySubscribed": len(emails) - len(new)}


# ------------------------------------------------------------------ public
def public_event(_event, _b, eid, ctx=None):
    ev = store.get_event(eid)
    if not ev:
        raise HttpError(404, "event not found")
    hist = store.history(eid, 24)
    view = {k: v for k, v in _with_media(ev).items() if k not in PRIVATE_FIELDS}
    if view.get("announcement"):
        view["announcement"] = {k: v for k, v in view["announcement"].items() if k not in ("bedrockError", "audio")}
    latest = view.get("latest") or {}
    if latest.get("advisory"):
        latest["advisory"] = {k: latest["advisory"].get(k) for k in ("summary", "participantChecklist",
                                                                     "sensitiveNote", "source")}
    view["feed"] = [f for f in (ev.get("feed") or []) if f.get("type") in ("assessment", "announcement",
                                                                         "override", "cancel", "edit")][:20]
    view["timeline"] = [{"at": a["at"], "decision": a["decision"], "score": a.get("score"),
                         "trigger": a["trigger"], "aqi": (a.get("env") or {}).get("aqi"),
                         "visibility_m": (a.get("env") or {}).get("visibility_m"),
                         "simulated": a.get("simulated")} for a in hist]
    view["profile"] = {k: profiles.PROFILES[ev["activity"]][k] for k in ("label", "emoji", "why")}
    view["photoRequest"] = bool(latest.get("fogLikely")) or latest.get("decision") in ("DELAY", "REASSESS")
    return 200, {"event": view}


def public_subscribe(event, b, eid, ctx=None):
    ev = store.get_event(eid)
    if not ev or not ev.get("snsTopicArn"):
        raise HttpError(404, "event not found")
    email = str(b.get("email", "")).strip()
    if not re.fullmatch(r"[^@\s]{1,64}@[^@\s]{1,190}\.[A-Za-z]{2,}", email):
        raise HttpError(400, "valid email required")
    dev, iph = _device_hash(event, b), _ip_hash(event)
    recent = [r for r in store.recent_crowd(eid, 30) if r.get("type") == "_subscribe"]
    if (sum(1 for r in recent if r.get("deviceHash") == dev) >= 3
            or sum(1 for r in recent if r.get("ipHash") == iph) >= 20
            or len(recent) >= 300):
        raise HttpError(429, "too many subscription requests — try again later")
    if any(r.get("emailHash") == sha(email.lower()) for r in recent):
        return 200, {"ok": True, "message": "Already requested — check your inbox for the AWS confirmation email."}
    at = now_ist().isoformat()
    store.put_crowd({"eventId": eid, "sk": f"{at}#{new_id('', 6)}", "at": at, "type": "_subscribe",
                     "deviceHash": dev, "ipHash": iph, "emailHash": sha(email.lower()),
                     "ttl": int((now_ist() + timedelta(hours=6)).timestamp())})
    _sns.subscribe(TopicArn=ev["snsTopicArn"], Protocol="email", Endpoint=email)
    return 200, {"ok": True, "message": "Check your inbox and confirm the subscription from AWS Notifications."}


def public_report(event, b, eid, ctx=None):
    ev = store.get_event(eid)
    if not ev:
        raise HttpError(404, "event not found")
    typ = b.get("type")
    if typ not in CROWD_TYPES:
        raise HttpError(400, f"type must be one of {sorted(CROWD_TYPES)}")
    dev, iph = _device_hash(event, b), _ip_hash(event)
    recent = store.recent_crowd(eid, 10)
    if any(r.get("deviceHash") == dev and r.get("type") == typ for r in recent):
        raise HttpError(429, "you already reported this in the last 10 minutes")
    if sum(1 for r in recent if r.get("ipHash") == iph and r.get("type") == typ) >= MAX_DEVICES_PER_IP:
        raise HttpError(429, "too many reports from this network — try again later")
    at = now_ist().isoformat()
    store.put_crowd({"eventId": eid, "sk": f"{at}#{new_id('', 6)}", "at": at, "type": typ, "deviceHash": dev, "ipHash": iph,
                     "ttl": int((now_ist() + timedelta(hours=6)).timestamp())})
    agg = pipeline.crowd_aggregate(eid)
    triggered = None
    thresholds = {"worsening": 3.0, "smoke": 2.0, "slippery": 2.0, "rain": 3.0}
    if typ in thresholds and agg.get(typ, 0) >= thresholds[typ]:
        last = ev.get("lastCrowdTriggerAt")
        if not last or parse_iso(last) < now_ist() - timedelta(minutes=10):
            store.update_event(eid, {"lastCrowdTriggerAt": at})
            a = pipeline.run(eid, "crowd", request_id=ctx, function_name="api")
            triggered = a["decision"] if a else None
            store.append_feed(eid, {"type": "crowd", "text": "Several people reported changing conditions; "
                                                             "conditions rechecked and a fresh ground photo requested"})
    return 201, {"ok": True, "aggregate": agg, "reassessed": triggered}


def public_presign(event, b, eid, ctx=None):
    ev = store.get_event(eid)
    if not ev:
        raise HttpError(404, "event not found")
    token = b.get("token")
    if token and ev.get("reporterToken") and hmac.compare_digest(str(token), ev["reporterToken"]):
        return 200, _presign_photo(eid, "reporter", True, None, b.get("note"), b.get("contentType", "image/jpeg"))
    dev, iph = _device_hash(event, b), _ip_hash(event)
    recent = [o for o in store.list_observations(eid, 25) if parse_iso(o["at"]) > now_ist() - timedelta(minutes=10)]
    if (sum(1 for o in recent if o.get("deviceHash") == dev) >= 2
            or sum(1 for o in recent if o.get("ipHash") == iph) >= 4
            or sum(1 for o in recent if not o.get("trusted")) >= 15):
        raise HttpError(429, "photo limit reached — try again in a few minutes")
    return 200, _presign_photo(eid, "participant", False, dev, b.get("note"), b.get("contentType", "image/jpeg"), iph)


def public_observation(_event, _b, eid, oid, ctx=None):
    o = store.get_observation(eid, oid)
    if not o:
        raise HttpError(404, "observation not found")
    keep = ("obsId", "at", "status", "uploaderRole", "trusted", "visibility_class", "confidence", "lower_bound_m",
            "evidence", "markers", "fog_labels", "quality", "retake", "assessmentId", "decision", "error", "labels",
            "method")
    out = {k: o.get(k) for k in keep}
    out["photoUrl"] = _presign_get(o.get("s3Key"))
    return 200, {"observation": out}


def public_profiles(_e, _b, ctx=None):
    return 200, {"profiles": profiles.catalog()}


# ------------------------------------------------------------------ router
_ID = r"([a-z0-9]+)"
ROUTES = [
    ("GET", r"/public/profiles", public_profiles),
    ("GET", rf"/public/events/{_ID}", public_event),
    ("POST", rf"/public/events/{_ID}/subscribe", public_subscribe),
    ("POST", rf"/public/events/{_ID}/reports", public_report),
    ("POST", rf"/public/events/{_ID}/groundcheck/presign", public_presign),
    ("GET", rf"/public/events/{_ID}/observations/{_ID}", public_observation),
    ("GET", r"/places", places),
    ("POST", r"/events", create_event),
    ("GET", r"/events", list_events),
    ("GET", rf"/events/{_ID}", get_event),
    ("PATCH", rf"/events/{_ID}", patch_event),
    ("DELETE", rf"/events/{_ID}", cancel_event),
    ("POST", rf"/events/{_ID}/reassess", reassess),
    ("POST", rf"/events/{_ID}/test-schedule", test_schedule),
    ("GET", rf"/events/{_ID}/schedules", list_schedules),
    ("GET", rf"/events/{_ID}/history", history),
    ("GET", rf"/events/{_ID}/window", window),
    ("POST", rf"/events/{_ID}/override", override),
    ("DELETE", rf"/events/{_ID}/override", clear_override),
    ("POST", rf"/events/{_ID}/announcements", announcements),
    ("POST", rf"/events/{_ID}/notify", notify),
    ("GET", rf"/events/{_ID}/subscribers", list_subscribers),
    ("POST", rf"/events/{_ID}/subscribers", add_subscribers),
    ("POST", rf"/events/{_ID}/copilot", ask),
    ("GET", rf"/events/{_ID}/report", report),
    ("GET", rf"/events/{_ID}/observations", organizer_observations),
    ("POST", rf"/events/{_ID}/groundcheck/presign", organizer_presign),
]


def handler(event, context):
    method = event.get("requestContext", {}).get("http", {}).get("method", "GET")
    path = event.get("rawPath", "/")
    req_id = getattr(context, "aws_request_id", None)
    try:
        for m, pattern, fn in ROUTES:
            mt = re.fullmatch(pattern, path)
            if m == method and mt:
                if (path.startswith("/events") or path == "/places") and not _claims(event).get("sub"):
                    raise HttpError(401, "sign in required")
                b = _body(event) if method in ("POST", "PATCH") else {}
                status, body = fn(event, b, *mt.groups(), ctx=req_id)
                return _resp(status, body)
        return _resp(404, {"error": f"no route {method} {path}"})
    except HttpError as e:
        return _resp(e.status, {"error": e.message})
    except Exception:  # noqa: BLE001
        log.exception("unhandled")
        return _resp(500, {"error": "Something went wrong on our side. Try again in a moment.",
                           "requestId": req_id})
