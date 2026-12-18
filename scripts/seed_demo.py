"""Create the demo organiser account and demo events (Delhi football + Chennai 5K) for the video.
Writes demoEventId into frontend/src/aws-config.json. Usage: python scripts/seed_demo.py"""
import json, os, sys
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(__file__))
import smoke  # reuses outputs + HTTP helpers

smoke.EMAIL = "demo-organiser@dawnready.app"
smoke.PW = os.environ.get("DR_DEMO_PASSWORD") or json.load(open(smoke._SECRETS))["demo_password"]
tok = smoke.token()
day = (datetime.now(smoke.IST) + timedelta(days=1)).replace(hour=6, minute=0, second=0, microsecond=0)
events = [
    {"name": "Inter-College Football Finals", "activity": "football", "intensity": "high", "startTime": day.isoformat(),
     "durationMin": 90, "headcount": 44, "sensitive": True,
     "venues": [{"name": "Jawaharlal Nehru Stadium, Delhi", "lat": 28.5828, "lon": 77.2344},
                {"name": "Indoor Arena, Talkatora Stadium", "lat": 28.6271, "lon": 77.1947, "indoor": True}]},
    {"name": "Marina Dawn 5K", "activity": "marathon", "intensity": "high", "startTime": day.replace(hour=5, minute=30).isoformat(),
     "durationMin": 60, "headcount": 180, "sensitive": False,
     "venues": [{"name": "Marina Beach, Chennai", "lat": 13.05, "lon": 80.2824}]},
]
ids = []
for e in events:
    s, r = smoke.call("POST", "/events", e, tok)
    print(s, r["event"]["eventId"], e["name"], r["event"]["status"], r["event"]["score"])
    ids.append(r["event"]["eventId"])
p = os.path.join(os.path.dirname(__file__), "..", "frontend", "src", "aws-config.json")
cfg = json.load(open(p)); cfg["demoEventId"] = ids[0]; json.dump(cfg, open(p, "w"), indent=2)
print("demoEventId", ids[0])
