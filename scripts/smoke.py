"""End-to-end smoke test against the deployed DawnReady stack.
Usage: python scripts/smoke.py [--photo path.jpg] [--keep]"""
import argparse, json, os, sys, time, urllib.request, uuid, mimetypes
from datetime import datetime, timedelta, timezone

import boto3

OUT = {o["OutputKey"]: o["OutputValue"] for o in json.load(open(os.path.join(os.path.dirname(__file__), ".outputs.json")))}
API, POOL, CLIENT, REGION = OUT["ApiUrl"], OUT["UserPoolId"], OUT["UserPoolClientId"], OUT["Region"]
IST = timezone(timedelta(hours=5, minutes=30))
_SECRETS = os.path.join(os.path.dirname(__file__), ".secrets.json")  # gitignored
EMAIL = "smoke-organiser@dawnready.test"
PW = os.environ.get("DR_SMOKE_PASSWORD") or json.load(open(_SECRETS))["smoke_password"]


def token():
    idp = boto3.client("cognito-idp", region_name=REGION)
    try:
        idp.admin_create_user(UserPoolId=POOL, Username=EMAIL, MessageAction="SUPPRESS",
                              UserAttributes=[{"Name": "email", "Value": EMAIL}, {"Name": "email_verified", "Value": "true"}])
    except idp.exceptions.UsernameExistsException:
        pass
    idp.admin_set_user_password(UserPoolId=POOL, Username=EMAIL, Password=PW, Permanent=True)
    r = idp.initiate_auth(ClientId=CLIENT, AuthFlow="USER_PASSWORD_AUTH", AuthParameters={"USERNAME": EMAIL, "PASSWORD": PW})
    return r["AuthenticationResult"]["IdToken"]


def call(method, path, body=None, tok=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", **({"Authorization": tok} if tok else {})})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def upload(post, path):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in post["fields"].items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    data = open(path, "rb").read()
    parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="p.jpg"\r\n'
                 f'Content-Type: {post["fields"]["Content-Type"]}\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    req = urllib.request.Request(post["url"], data=b"".join(parts), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.status


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo")
    ap.add_argument("--venue", default="Jawaharlal Nehru Stadium, Delhi")
    ap.add_argument("--lat", type=float, default=28.5828)
    ap.add_argument("--lon", type=float, default=77.2344)
    a = ap.parse_args()
    tok = token()
    start = (datetime.now(IST) + timedelta(days=1)).replace(hour=6, minute=0, second=0, microsecond=0)
    s, r = call("POST", "/events", {"name": "Smoke Test Football", "activity": "football", "startTime": start.isoformat(),
                                    "durationMin": 90, "headcount": 44, "sensitive": True,
                                    "venues": [{"name": a.venue, "lat": a.lat, "lon": a.lon},
                                               {"name": "Indoor Hall (backup)", "lat": 28.6139, "lon": 77.2090, "indoor": True}]}, tok)
    print("create", s, r if "event" not in r else {k: r["event"].get(k) for k in ("eventId", "status", "score", "confidence")})
    assert s == 201, r
    eid = r["event"]["eventId"]
    print("  schedules:", [x["label"] + " @ " + x["at"][11:16] for x in r["event"].get("schedules", [])])
    adv = r["assessment"]["advisory"]
    print("  advisory source:", adv.get("source"), adv.get("bedrockError", "")[:150])
    print("  reasons:", r["assessment"]["reasons"])
    s, r = call("POST", f"/events/{eid}/reassess", {}, tok); print("reassess", s, r["assessment"]["decision"])
    s, r = call("POST", f"/events/{eid}/test-schedule", {"minutes": 1}, tok); print("test-schedule", s, r.get("schedule", r))
    s, r = call("GET", f"/events/{eid}/schedules", None, tok); print("schedules", s, len(r.get("schedules", [])))
    s, r = call("GET", f"/public/events/{eid}"); print("public", s, r["event"]["status"], "keys leaked:",
                                                          [k for k in ("reporterToken", "organizerId", "snsTopicArn") if k in r["event"]])
    s, r = call("POST", f"/public/events/{eid}/reports", {"type": "worsening", "deviceId": "d1"}); print("crowd", s, r)
    s, r = call("POST", f"/public/events/{eid}/reports", {"type": "worsening", "deviceId": "d1"}); print("crowd dup", s, r)
    s, r = call("GET", f"/events/{eid}/window", None, tok); print("window", s, r.get("recommendation") or r)
    s, r = call("POST", f"/events/{eid}/announcements", {}, tok)
    print("announcements", s, r.get("error") or (r["announcement"]["source"], list(r["announcement"].get("audioUrls", {}).keys())))
    if s == 200:
        print("  EN:", r["announcement"]["texts"]["en"][:160])
        print("  HI:", r["announcement"]["texts"]["hi"][:160])
    if a.photo:
        s, r = call("POST", f"/events/{eid}/groundcheck/presign", {"contentType": mimetypes.guess_type(a.photo)[0] or "image/jpeg"}, tok)
        print("presign", s, r.get("obsId"))
        print("upload", upload(r["upload"], a.photo))
        oid = r["obsId"]
        for _ in range(20):
            time.sleep(2)
            s, o = call("GET", f"/public/events/{eid}/observations/{oid}")
            if o["observation"]["status"] != "uploading":
                break
        print("observation", o["observation"]["status"], o["observation"].get("visibility_class"),
              o["observation"].get("evidence"), "→", o["observation"].get("decision"))
    s, r = call("GET", f"/events/{eid}/history", None, tok); print("history", s, [(x["trigger"], x["decision"]) for x in r["assessments"]])
    print("EVENT_ID", eid)


if __name__ == "__main__":
    main()
