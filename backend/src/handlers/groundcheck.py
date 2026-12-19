"""GroundCheck Lambda — S3 ObjectCreated → Rekognition → visibility class → reassessment."""
from __future__ import annotations

import logging
import time
import urllib.parse

import boto3

from dawnready import pipeline, store, vision
from dawnready.util import now_ist

log = logging.getLogger()
log.setLevel(logging.INFO)
_rek = boto3.client("rekognition")


def _process(bucket: str, key: str, request_id: str | None):
    parts = key.split("/")
    if len(parts) != 3 or parts[0] != "photos":
        return
    event_id, obs_id = parts[1], parts[2].rsplit(".", 1)[0]
    obs = None
    for _ in range(5):  # observation row is written just before upload; tolerate eventual consistency
        obs = store.get_observation(event_id, obs_id)
        if obs:
            break
        time.sleep(0.4)
    if not obs:
        log.warning("no observation row for %s", key)
        return
    t0 = time.time()
    try:
        labels = _rek.detect_labels(Image={"S3Object": {"Bucket": bucket, "Name": key}},
                                    Features=["GENERAL_LABELS", "IMAGE_PROPERTIES"], MaxLabels=40,
                                    MinConfidence=55)
        text = _rek.detect_text(Image={"S3Object": {"Bucket": bucket, "Name": key}})
    except Exception as e:  # noqa: BLE001
        log.exception("rekognition failed")
        store.update_observation(event_id, obs["sk"], {"status": "failed", "error": str(e)[:300],
                                                       "visibility_class": "inconclusive"})
        return
    rek_ms = int((time.time() - t0) * 1000)
    v = vision.classify(labels, text)
    store.update_observation(event_id, obs["sk"], {
        "status": "analysed", "analysedAt": now_ist().isoformat(), "rekognitionMs": rek_ms,
        "visibility_class": v["visibility_class"], "confidence": v["confidence"],
        "lower_bound_m": v["lower_bound_m"], "method": v["method"], "evidence": v["evidence"],
        "markers": v["markers"], "fog_labels": v["fog_labels"], "fog_confidence": v["fog_confidence"],
        "cones": v["cones"], "quality": v["quality"], "labels": v["labels"], "retake": v["retake"]})
    who = {"organiser": "Organiser", "reporter": "Trusted reporter", "participant": "Participant"}.get(
        obs.get("uploaderRole"), "Someone")
    store.append_feed(event_id, {"type": "groundcheck",
                                 "text": f"{who} photo checked: visibility {v['visibility_class'].replace('_', ' ')}"
                                         + (f" (markers readable to {v['lower_bound_m']} m)" if v["lower_bound_m"] else "")})
    a = pipeline.run(event_id, "groundcheck", request_id=request_id, function_name="groundcheck")
    if a:
        store.update_observation(event_id, obs["sk"], {"assessmentId": a["assessmentId"], "decision": a["decision"]})


def handler(event, context):
    for rec in event.get("Records", []):
        bucket = rec["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(rec["s3"]["object"]["key"])
        log.info("groundcheck %s/%s", bucket, key)
        _process(bucket, key, getattr(context, "aws_request_id", None))
    return {"ok": True}
