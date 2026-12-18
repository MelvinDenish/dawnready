"""Amazon EventBridge Scheduler: one-time readiness checks in Asia/Kolkata."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta

import boto3

from .util import IST, now_ist, parse_iso

GROUP = os.environ.get("SCHEDULE_GROUP", "dawnready")
CHECKPOINTS = [("t-180", 180, "T-3h preview"), ("t-60", 60, "T-60 check"),
               ("t-30", 30, "T-30 decision"), ("t-0", 0, "T-0 confirm")]
_client = None


def _sch():
    global _client
    if _client is None:
        _client = boto3.client("scheduler")
    return _client


def _create(name: str, when: datetime, payload: dict) -> dict:
    local = when.astimezone(IST).replace(tzinfo=None, microsecond=0).isoformat()
    # EventBridge Scheduler context attributes — substituted at invocation time
    payload = {**payload, "scheduleArn": "<aws.scheduler.schedule-arn>",
               "scheduledTime": "<aws.scheduler.scheduled-time>",
               "executionId": "<aws.scheduler.execution-id>"}
    _sch().create_schedule(
        Name=name, GroupName=GROUP,
        ScheduleExpression=f"at({local})", ScheduleExpressionTimezone="Asia/Kolkata",
        FlexibleTimeWindow={"Mode": "OFF"},
        Target={"Arn": os.environ["ASSESS_FUNCTION_ARN"], "RoleArn": os.environ["SCHEDULER_ROLE_ARN"],
                "Input": json.dumps(payload), "RetryPolicy": {"MaximumRetryAttempts": 2}},
        ActionAfterCompletion="DELETE",
        Description=f"DawnReady {payload.get('trigger')} for {payload.get('eventId')}",
    )
    return {"name": name, "at": when.astimezone(IST).isoformat(), "label": payload.get("label"),
            "trigger": payload.get("trigger"),
            "arn": f"arn:aws:scheduler:{os.environ.get('AWS_REGION')}:{os.environ.get('ACCOUNT_ID', '')}:schedule/{GROUP}/{name}"}


def create_checkpoints(event_id: str, start_iso: str) -> list[dict]:
    start, now, out = parse_iso(start_iso), now_ist(), []
    for code, minutes, label in CHECKPOINTS:
        when = start - timedelta(minutes=minutes)
        if when <= now + timedelta(minutes=1):
            continue
        out.append(_create(f"dr-{event_id}-{code}", when,
                           {"eventId": event_id, "trigger": f"scheduled:{code}", "label": label}))
    return out


def create_followup(event_id: str, minutes: int, reason: str) -> dict:
    when = now_ist() + timedelta(minutes=minutes)
    name = f"dr-{event_id}-re-{when.strftime('%H%M')}"
    try:
        return _create(name, when, {"eventId": event_id, "trigger": "scheduled:reassess",
                                    "label": f"Auto-reassess (+{minutes} min) — {reason}"})
    except _sch().exceptions.ConflictException:
        return {"name": name, "at": when.isoformat(), "label": "already scheduled"}


def create_test(event_id: str, minutes: int = 2) -> dict:
    when = now_ist() + timedelta(minutes=minutes)
    return _create(f"dr-{event_id}-test-{when.strftime('%H%M%S')}", when,
                   {"eventId": event_id, "trigger": "scheduled:test", "label": f"Test run (+{minutes} min)"})


def delete_for(event_id: str) -> int:
    n, token = 0, None
    while True:
        kw = {"GroupName": GROUP, "NamePrefix": f"dr-{event_id}-"}
        if token:
            kw["NextToken"] = token
        r = _sch().list_schedules(**kw)
        for s in r.get("Schedules", []):
            try:
                _sch().delete_schedule(Name=s["Name"], GroupName=GROUP)
                n += 1
            except Exception:  # noqa: BLE001
                pass
        token = r.get("NextToken")
        if not token:
            return n


def pending_for(event_id: str) -> list[dict]:
    out, token = [], None
    while True:
        kw = {"GroupName": GROUP, "NamePrefix": f"dr-{event_id}-"}
        if token:
            kw["NextToken"] = token
        r = _sch().list_schedules(**kw)
        for s in r.get("Schedules", []):
            try:
                d = _sch().get_schedule(Name=s["Name"], GroupName=GROUP)
                expr = d["ScheduleExpression"][3:-1]
                payload = json.loads(d["Target"].get("Input") or "{}")
                out.append({"name": s["Name"], "arn": d["Arn"],
                            "at": datetime.fromisoformat(expr).replace(tzinfo=IST).isoformat(),
                            "label": payload.get("label"), "trigger": payload.get("trigger"),
                            "state": d.get("State")})
            except Exception:  # noqa: BLE001
                continue
        token = r.get("NextToken")
        if not token:
            return sorted(out, key=lambda x: x["at"])
