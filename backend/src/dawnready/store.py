"""DynamoDB data access for DawnReady."""
from __future__ import annotations

import os
from datetime import timedelta

import boto3
from boto3.dynamodb.conditions import Key

from .util import from_ddb, now_ist, to_ddb

_ddb = None


def _t(env_name: str):
    global _ddb
    if _ddb is None:
        _ddb = boto3.resource("dynamodb")
    return _ddb.Table(os.environ[env_name])


def events():
    return _t("EVENTS_TABLE")


def assessments():
    return _t("ASSESSMENTS_TABLE")


def observations():
    return _t("OBSERVATIONS_TABLE")


def crowd():
    return _t("CROWD_TABLE")


# ---------------------------------------------------------------- events
def get_event(event_id: str) -> dict | None:
    item = events().get_item(Key={"eventId": event_id}).get("Item")
    return from_ddb(item) if item else None


def put_event(ev: dict) -> None:
    events().put_item(Item=to_ddb(ev))


def update_event(event_id: str, fields: dict) -> dict:
    names, values, sets = {}, {}, []
    for i, (k, v) in enumerate(fields.items()):
        names[f"#k{i}"] = k
        values[f":v{i}"] = v
        sets.append(f"#k{i} = :v{i}")
    r = events().update_item(Key={"eventId": event_id}, UpdateExpression="SET " + ", ".join(sets),
                             ExpressionAttributeNames=names, ExpressionAttributeValues=to_ddb(values),
                             ReturnValues="ALL_NEW")
    return from_ddb(r["Attributes"])


def append_feed(event_id: str, entry: dict, keep: int = 50) -> None:
    ev = get_event(event_id) or {}
    feed = ([{"at": now_ist().isoformat(), **entry}] + (ev.get("feed") or []))[:keep]
    update_event(event_id, {"feed": feed})


def list_events_for(organizer_id: str) -> list[dict]:
    r = events().query(IndexName="byOrganizer", KeyConditionExpression=Key("organizerId").eq(organizer_id),
                       ScanIndexForward=False)
    return [from_ddb(i) for i in r.get("Items", [])]


# ---------------------------------------------------------------- assessments
def put_assessment(a: dict) -> None:
    assessments().put_item(Item=to_ddb(a))


def history(event_id: str, limit: int = 50) -> list[dict]:
    r = assessments().query(KeyConditionExpression=Key("eventId").eq(event_id),
                            ScanIndexForward=False, Limit=limit)
    return [from_ddb(i) for i in r.get("Items", [])]


# ---------------------------------------------------------------- observations
def put_observation(o: dict) -> None:
    observations().put_item(Item=to_ddb(o))


def get_observation(event_id: str, obs_id: str) -> dict | None:
    r = observations().query(KeyConditionExpression=Key("eventId").eq(event_id), ScanIndexForward=False, Limit=50)
    for i in r.get("Items", []):
        if i.get("obsId") == obs_id:
            return from_ddb(i)
    return None


def update_observation(event_id: str, sk: str, fields: dict) -> None:
    names, values, sets = {}, {}, []
    for i, (k, v) in enumerate(fields.items()):
        names[f"#k{i}"] = k
        values[f":v{i}"] = v
        sets.append(f"#k{i} = :v{i}")
    observations().update_item(Key={"eventId": event_id, "sk": sk}, UpdateExpression="SET " + ", ".join(sets),
                               ExpressionAttributeNames=names, ExpressionAttributeValues=to_ddb(values))


def list_observations(event_id: str, limit: int = 20) -> list[dict]:
    r = observations().query(KeyConditionExpression=Key("eventId").eq(event_id), ScanIndexForward=False, Limit=limit)
    return [from_ddb(i) for i in r.get("Items", [])]


def latest_observations(event_id: str) -> tuple[dict | None, dict | None]:
    """(newest analysed trusted observation, newest analysed unverified observation)."""
    obs = [o for o in list_observations(event_id, 25) if o.get("status") == "analysed"]
    trusted = next((o for o in obs if o.get("trusted")), None)
    unverified = next((o for o in obs if not o.get("trusted")), None)
    return trusted, unverified


# ---------------------------------------------------------------- crowd reports
def put_crowd(r: dict) -> None:
    crowd().put_item(Item=to_ddb(r))


def recent_crowd(event_id: str, minutes: int = 30) -> list[dict]:
    since = (now_ist() - timedelta(minutes=minutes)).isoformat()
    r = crowd().query(KeyConditionExpression=Key("eventId").eq(event_id) & Key("sk").gte(since))
    return [from_ddb(i) for i in r.get("Items", [])]
