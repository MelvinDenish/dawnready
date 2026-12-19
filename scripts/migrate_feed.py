"""One-time cleanup: rewrite legacy technical activity-feed entries into plain language for every event."""
import re
import boto3

WORD = {"GREEN": "Go", "DELAY": "Hold", "STOP": "Stop", "REASSESS": "Recheck", "SCHEDULED": "Pending", "CANCELLED": "Cancelled", "—": "—"}
TRIG = {"preview": "First check", "manual": "Manual check", "manual:edit": "Check after your edit", "simulation": "Drill check",
        "groundcheck": "Ground photo check", "crowd": "Check after crowd reports", "Scheduled t-180": "Scheduled check (3 h before)",
        "Scheduled t-60": "Scheduled check (1 h before)", "Scheduled t-30": "Scheduled check (30 min before)",
        "Scheduled t-0": "Scheduled check (at the start)", "Scheduled reassess": "Automatic recheck",
        "Scheduled test": "Test check", "Scheduled roll": "Daily refresh"}
RULES = [
    (r"^(.+?) → (GREEN|DELAY|STOP|REASSESS)(?: \(\d+\))?$", lambda m: f"{TRIG.get(m[1], 'Check')}: {WORD[m[2]]}"),
    (r"^Status (\S+) → (\S+?):.*$", lambda m: f"Status changed from {WORD.get(m[1], m[1])} to {WORD.get(m[2], m[2])}; announcement published."),
    (r"^(\w[\w ]*?) photo analysed by Rekognition → ([a-z ]+?)(?: \(DR-(\d+) readable\))?$",
     lambda m: f"{m[1]} photo checked: visibility {m[2]}" + (f" (markers readable to {m[3]} m)" if m[3] else "")),
    (r"^EventBridge test schedule created for .*$", lambda m: "Test check scheduled"),
    (r"^Announcement published \(.*\)$", lambda m: "Announcement updated"),
    (r"^SNS email sent.*$", lambda m: "Announcement emailed to subscribers"),
    (r"^Event created · (\d+) checks scheduled$", lambda m: f"Event created; {m[1]} automatic checks scheduled"),
    (r"^Demo rolled forward to (.*)$", lambda m: f"Moved to {m[1]}"),
    (r"^Event updated — start moved to ([^;]+);.*$", lambda m: f"Event updated: start moved to {m[1]}, checks rescheduled"),
    (r"^Event updated — (.*)$", lambda m: f"Event updated: {m[1]}"),
    (r"^Crowd threshold reached.*$", lambda m: "Several people reported changing conditions; conditions rechecked and a fresh ground photo requested"),
    (r"^Organiser override on (\w+): (.*)$", lambda m: f"Organiser chose to proceed despite {WORD.get(m[1], m[1])}: {m[2]}"),
    (r"^Event cancelled by organiser.*$", lambda m: "Event cancelled by the organiser"),
    (r"^New participant subscribed to email alerts$", lambda m: "A participant subscribed to email alerts"),
]


def clean(text: str) -> str:
    for pat, fn in RULES:
        m = re.match(pat, text)
        if m:
            return fn(m)
    return text


cf = boto3.client("cloudformation", region_name="ap-south-1")
res = {x["LogicalResourceId"]: x["PhysicalResourceId"] for x in cf.describe_stack_resources(StackName="dawnready")["StackResources"]}
t = boto3.resource("dynamodb", region_name="ap-south-1").Table(res["EventsTable"])
n = 0
for page in t.meta.client.get_paginator("scan").paginate(TableName=res["EventsTable"], ProjectionExpression="eventId, feed"):
    for item in page["Items"]:
        eid = item["eventId"] if isinstance(item["eventId"], str) else item["eventId"]["S"]
        ev = t.get_item(Key={"eventId": eid})["Item"]
        feed = ev.get("feed") or []
        new = [{**f, "text": clean(f.get("text", ""))} for f in feed]
        if new != feed:
            t.update_item(Key={"eventId": eid}, UpdateExpression="SET feed = :f", ExpressionAttributeValues={":f": new})
            n += 1
print("events cleaned:", n)
