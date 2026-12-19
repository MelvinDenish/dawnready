"""Notifier Lambda — DynamoDB Stream on Events. When the readiness status changes:
Bedrock (or template) multilingual announcement → Amazon Polly audio → SNS email to subscribers."""
from __future__ import annotations

import logging
import os
import re

import boto3
from boto3.dynamodb.types import TypeDeserializer

from dawnready import announce, store
from dawnready.util import from_ddb, new_id, now_ist

log = logging.getLogger()
log.setLevel(logging.INFO)
_sns = boto3.client("sns")
_des = TypeDeserializer()
APP_URL = os.environ.get("APP_URL", "").rstrip("/")
BUCKET = os.environ.get("BUCKET", "")


def _img(rec, which):
    raw = rec.get("dynamodb", {}).get(which)
    return from_ddb({k: _des.deserialize(v) for k, v in raw.items()}) if raw else None


def _handle(ev: dict, old_status: str | None):
    eid = ev["eventId"]
    status = ev.get("status")
    hist = store.history(eid, 1)
    if status == "CANCELLED":
        texts = {"en": f"⛔ {ev['name']} has been cancelled by the organiser.",
                 "hi": f"⛔ {ev['name']} आयोजक द्वारा रद्द कर दिया गया है।",
                 "ta": f"⛔ {ev['name']} ஏற்பாட்டாளரால் ரத்து செய்யப்பட்டது."}
        gen, a = {"texts": texts, "source": "template"}, None
    elif not hist:
        return
    else:
        a = hist[0]
        gen = announce.generate(ev, a, a.get("advisory") or {}, f"{APP_URL}/e/{eid}", ev.get("nextCheck"))
    aid = a["assessmentId"] if a else new_id("x", 4)
    audio = announce.synthesize(gen["texts"], BUCKET, f"media/{eid}/{aid}")
    ann = {"status": status, "texts": gen["texts"], "audio": audio, "source": gen.get("source"),
           "modelId": gen.get("modelId"), "at": now_ist().isoformat(), "assessmentId": aid, "auto": True,
           "bedrockError": gen.get("bedrockError")}
    store.update_event(eid, {"announcement": ann})
    sns_id = None
    if ev.get("snsTopicArn"):
        drill = "[DRILL] " if a and a.get("simulated") else ""
        subj = re.sub(r"[^\x20-\x7E]", "", f"{drill}DawnReady: {ev['name']} is now {status}")[:99]
        msg = "\n\n".join(gen["texts"].get(lang, "") for lang in ("en", "hi", "ta"))
        try:
            sns_id = _sns.publish(TopicArn=ev["snsTopicArn"], Subject=subj, Message=msg)["MessageId"]
        except Exception as e:  # noqa: BLE001
            log.warning("sns publish failed: %s", e)
    from dawnready.pipeline import WORD
    parts = [f"Status changed from {WORD.get(old_status, old_status or '—')} to {WORD.get(status, status)}",
             "announcement published in 3 languages"]
    if any(not k.endswith("_error") for k in audio):
        parts.append("audio ready")
    if sns_id:
        parts.append("subscribers emailed")
    store.append_feed(eid, {"type": "notify", "snsMessageId": sns_id, "source": gen.get("source"),
                            "text": "; ".join(parts) + "."})


def handler(event, _context):
    for rec in event.get("Records", []):
        if rec.get("eventName") != "MODIFY":
            continue
        old, new = _img(rec, "OldImage"), _img(rec, "NewImage")
        if not new or not old or old.get("status") == new.get("status"):
            continue
        if old.get("status") is None:
            continue
        log.info("status change %s: %s → %s", new["eventId"], old.get("status"), new.get("status"))
        try:
            _handle(new, old.get("status"))
        except Exception:  # noqa: BLE001
            log.exception("notifier failed for %s", new.get("eventId"))
    return {"ok": True}
