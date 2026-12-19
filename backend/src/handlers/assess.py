"""Assessment Lambda — invoked by EventBridge Scheduler (and async by other functions)."""
from __future__ import annotations

import json
import logging
import os

from dawnready import pipeline

log = logging.getLogger()
log.setLevel(logging.INFO)


def handler(event, context):
    log.info("assess invoked: %s", json.dumps(event)[:500])
    if event.get("rollDemo"):
        ids = [i.strip() for i in os.environ.get("DEMO_EVENT_IDS", "").split(",") if i.strip()]
        res = pipeline.roll_demo(ids)
        log.info("demo rolled: %s", res)
        return {"ok": True, "rolled": res}
    event_id = event.get("eventId")
    if not event_id:
        return {"ok": False, "error": "eventId required"}
    sched = event.get("scheduleArn")
    sched_name = sched.split("/")[-1] if sched and not sched.startswith("<") else None
    a = pipeline.run(event_id, event.get("trigger", "scheduled"),
                     request_id=getattr(context, "aws_request_id", None),
                     function_name=getattr(context, "function_name", "assess"),
                     schedule_name=sched_name)
    if a:
        log.info("assessment %s for %s → %s (score %s, trigger %s, schedule %s)",
                 a["assessmentId"], event_id, a["decision"], a["score"], a["trigger"], sched_name)
    return {"ok": bool(a), "decision": a["decision"] if a else None}
