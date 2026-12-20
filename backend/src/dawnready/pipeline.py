"""Assessment orchestration (DF-2) and the Dawn Window / venue planner (DF-7)."""
from __future__ import annotations

import logging
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from . import advisory, aqi, envdata, profiles, rules, schedule, store
from .util import IST, new_id, now_ist, parse_iso

log = logging.getLogger(__name__)
CROWD_WINDOW_MIN = 30
WORD = {"GREEN": "Go", "DELAY": "Hold", "STOP": "Stop", "REASSESS": "Recheck", "SCHEDULED": "Pending", "CANCELLED": "Cancelled"}
TRIGGER_TEXT = {
    "preview": "First check", "manual": "Manual check", "manual:edit": "Check after your edit",
    "simulation": "Drill check", "groundcheck": "Ground photo check", "crowd": "Check after crowd reports",
    "scheduled:t-180": "Scheduled check (3 h before)", "scheduled:t-60": "Scheduled check (1 h before)",
    "scheduled:t-30": "Scheduled check (30 min before)", "scheduled:t-0": "Scheduled check (at the start)",
    "scheduled:reassess": "Automatic recheck", "scheduled:test": "Test check", "scheduled:roll": "Daily refresh",
}
GROUND_FRESH_MIN = rules.MAX_GROUND_AGE_MIN


def effective_profile(ev: dict) -> dict:
    return profiles.effective(ev["activity"], ev.get("intensity"), ev.get("sensitive"), ev.get("durationMin"))


def primary_venue(ev: dict) -> dict:
    return (ev.get("venues") or [{}])[0]


def assessment_target(ev: dict, now: datetime | None = None) -> datetime:
    now = now or now_ist()
    start = parse_iso(ev["startTime"])
    return start if start > now else now


def crowd_aggregate(event_id: str) -> dict:
    """Time-decayed crowd signal per report type, counting each network (IP) at most once —
    client-chosen device ids can de-duplicate taps but can never inflate the signal."""
    now = now_ist()
    best: dict[tuple[str, str], float] = {}
    for r in store.recent_crowd(event_id, CROWD_WINDOW_MIN):
        if r.get("type", "").startswith("_"):
            continue
        age = (now - parse_iso(r["at"])).total_seconds() / 60
        w = max(0.0, 1 - age / CROWD_WINDOW_MIN)
        key = (r["type"], r.get("ipHash") or r.get("deviceHash") or "?")
        best[key] = max(best.get(key, 0.0), w)
    agg: dict[str, float] = {}
    for (typ, _), w in best.items():
        agg[typ] = round(agg.get(typ, 0) + w, 2)
    return agg


def ground_input(event_id: str) -> dict | None:
    trusted, unverified = store.latest_observations(event_id)
    now = now_ist()

    def pack(o, is_trusted):
        age = (now - parse_iso(o["at"])).total_seconds() / 60
        return {"visibility_class": o.get("visibility_class"), "confidence": o.get("confidence"),
                "lower_bound_m": o.get("lower_bound_m"), "trusted": is_trusted, "age_min": round(age, 1),
                "obsId": o.get("obsId"), "s3Key": o.get("s3Key"), "uploaderRole": o.get("uploaderRole")}

    if trusted and (now - parse_iso(trusted["at"])).total_seconds() / 60 <= GROUND_FRESH_MIN:
        return pack(trusted, True)
    if unverified and (now - parse_iso(unverified["at"])).total_seconds() / 60 <= GROUND_FRESH_MIN:
        return pack(unverified, False)
    return None


def apply_simulation(snap: dict, sim: dict) -> dict:
    snap = dict(snap)
    for k in ("visibility_m", "pm25", "pm10", "temp_c", "feels_c", "rh", "dew_point_c",
              "wind_kmh", "gust_kmh", "precip_mm"):
        if sim.get(k) is not None:
            snap[k] = float(sim[k])
    if sim.get("data_outage"):
        return {"ok": False, "error": "simulated data outage", "simulated": True}
    snap["aqi"] = aqi.compute(snap.get("pm25"), snap.get("pm10"))
    snap["simulated"] = True
    snap["ok"] = True
    return snap


def env_summary(snap: dict) -> dict:
    a = snap.get("aqi") or {}
    return {k: snap.get(k) for k in ("ok", "error", "hour", "fetched_at", "temp_c", "feels_c", "rh", "dew_point_c",
                                     "wind_kmh", "gust_kmh", "precip_mm", "visibility_m", "pm25", "pm10",
                                     "pm25_24h", "pm10_24h", "sources", "simulated", "weather_code")} | {
        "aqi": a.get("aqi"), "aqiCategory": a.get("category"), "aqiColor": a.get("color"),
        "aqiDominant": a.get("dominant"), "aqiLabel": a.get("label")}


def run(event_id: str, trigger: str, request_id: str | None = None, function_name: str | None = None,
        simulate: dict | None = None, schedule_name: str | None = None) -> dict | None:
    ev = store.get_event(event_id)
    if not ev or ev.get("status") == "CANCELLED":
        return None
    now = now_ist()
    p = effective_profile(ev)
    venue = primary_venue(ev)
    target = assessment_target(ev, now)

    t0 = time.time()
    raw = envdata.fetch(venue["lat"], venue["lon"])
    om_ms = int((time.time() - t0) * 1000)
    snap = envdata.snapshot(raw, target, now)
    if simulate:
        snap = apply_simulation(snap, simulate)

    # A drill simulates the whole scene: real ground photos and crowd reports are left out.
    ground = None if simulate else ground_input(event_id)
    crowd = {} if simulate else crowd_aggregate(event_id)
    result = rules.evaluate(p, snap, ground, crowd, indoor=bool(venue.get("indoor")))
    adv = advisory.generate(ev, p, result, snap)

    aid = new_id("a")
    at = now.isoformat()
    sk = f"{at}#{aid}"

    end = parse_iso(ev["startTime"]) + timedelta(minutes=int(ev.get("durationMin") or 90))
    followup = None
    nm = result.get("nextCheckMinutes")
    start_dt = parse_iso(ev["startTime"])
    in_window = start_dt - timedelta(hours=4) <= now < end  # auto-rechecks only in the run-up to the start
    if nm and in_window and not simulate and os.environ.get("ASSESS_FUNCTION_ARN"):
        pending_until = ev.get("followupAt")
        if not pending_until or parse_iso(pending_until) <= now:
            try:
                followup = schedule.create_followup(event_id, nm, result["decision"])
            except Exception as e:  # noqa: BLE001
                log.warning("followup schedule failed: %s", e)

    trace = {"trigger": trigger, "lambdaRequestId": request_id, "function": function_name,
             "scheduleName": schedule_name, "openMeteoMs": om_ms,
             "bedrock": {"source": adv.get("source"), "modelId": adv.get("modelId"),
                         "latencyMs": adv.get("latencyMs"), "error": adv.get("bedrockError"),
                         "rejected": adv.get("bedrockRejected")},
             "ground": {"obsId": ground.get("obsId"), "s3Key": ground.get("s3Key")} if ground else None,
             "followupSchedule": followup}

    a = {"eventId": event_id, "sk": sk, "assessmentId": aid, "at": at, "trigger": trigger,
         "target": target.isoformat(), "venue": venue, "simulated": bool(simulate),
         **{k: result[k] for k in ("decision", "headline", "score", "confidence", "groundStatus", "discrepancy",
                                   "fogLikely", "reasons", "ruleTrace", "dimensions", "thresholds", "adjustments")},
         "env": env_summary(snap), "ground": ground, "crowd": crowd, "advisory": adv, "trace": trace}
    store.put_assessment(a)

    latest = {k: a[k] for k in ("assessmentId", "at", "trigger", "decision", "headline", "score", "confidence",
                                "groundStatus", "discrepancy", "fogLikely", "reasons", "env", "ground", "simulated",
                                "adjustments", "thresholds", "dimensions")}
    latest["advisory"] = {k: adv.get(k) for k in ("summary", "organizerChecklist", "participantChecklist",
                                                  "sensitiveNote", "source", "modelId")}
    fields = {"status": result["decision"], "score": result["score"], "confidence": result["confidence"],
              "groundStatus": result["groundStatus"], "latest": latest, "updatedAt": at,
              "lastTrigger": trigger}
    # Next check = earliest of the follow-up and any remaining scheduled checkpoint (never a time in the past).
    upcoming = sorted(x["at"] for x in (ev.get("schedules") or []) if x.get("at") and parse_iso(x["at"]) > now)
    if followup:
        fields["followupAt"] = followup["at"]
        upcoming = sorted(upcoming + [followup["at"]])
    elif ev.get("followupAt") and parse_iso(ev["followupAt"]) > now:
        upcoming = sorted(upcoming + [ev["followupAt"]])
    fields["nextCheck"] = upcoming[0] if upcoming else None
    if ev.get("status") != result["decision"]:
        fields["previousStatus"] = ev.get("status")
        fields["statusChangedAt"] = at
        if ev.get("override"):  # an override covers one specific decision, never a new one
            fields["override"] = None
    store.update_event(event_id, fields)
    store.append_feed(event_id, {"type": "assessment", "trigger": trigger, "decision": result["decision"],
                                 "score": result["score"], "simulated": bool(simulate),
                                 "text": f"{TRIGGER_TEXT.get(trigger, 'Check')}: {WORD[result['decision']]}"})
    return a


# ------------------------------------------------------------------ planner
_RANK = {"GREEN": 3, "DELAY": 2, "STOP": 1, "REASSESS": 0}


def _slot(p, snap, indoor=False):
    r = rules.evaluate(p, snap, indoor=indoor)
    a = snap.get("aqi") or {}
    return {"time": snap.get("target"), "decision": r["decision"], "score": r["score"],
            "aqi": a.get("aqi"), "category": a.get("category"), "color": a.get("color"),
            "pm25": snap.get("pm25"), "visibility_m": snap.get("visibility_m"), "feels_c": snap.get("feels_c"),
            "fog": r["fogLikely"], "reasons": [t["message"] for t in r["ruleTrace"]
                                               if t["effect"] in ("DELAY", "STOP", "REASSESS")][:2]}


def window(ev: dict, first_hour: int = 4, last_hour: int = 11, activity: str | None = None) -> dict:
    p = profiles.effective(activity or ev["activity"], ev.get("intensity"), ev.get("sensitive"), ev.get("durationMin"))
    start = parse_iso(ev["startTime"])
    day = start.astimezone(IST)
    slots = [day.replace(hour=h, minute=0, second=0, microsecond=0) for h in range(first_hour, last_hour + 1)]
    now = now_ist()
    venues = ev.get("venues") or []
    with ThreadPoolExecutor(max_workers=3) as ex:
        raws = list(ex.map(lambda v: envdata.fetch(v["lat"], v["lon"]), venues))
    grid = []
    for v, raw in zip(venues, raws):
        grid.append({"venue": v, "slots": [_slot(p, envdata.snapshot(raw, t, now), bool(v.get("indoor"))) for t in slots]})

    planned_idx = min(range(len(slots)), key=lambda i: abs((slots[i] - start).total_seconds()))
    planned = grid[0]["slots"][planned_idx] if grid else None
    best, best_key = None, None
    for vi, row in enumerate(grid):
        for si, s in enumerate(row["slots"]):
            if slots[si] < now:
                continue
            key = (_RANK[s["decision"]], s["score"] or 0, -vi, -abs((slots[si] - start).total_seconds()))
            if best_key is None or key > best_key:
                best_key, best = key, {"venueIndex": vi, "slotIndex": si, **s, "venue": row["venue"]}

    # Only recommend a change when it is meaningfully better: a better decision, or ≥8 points in the same band.
    if best and planned and not (_RANK[best["decision"]] > _RANK[planned["decision"]] or
                                 (_RANK[best["decision"]] == _RANK[planned["decision"]]
                                  and (best["score"] or 0) - (planned["score"] or 0) >= 8)):
        if slots[planned_idx] >= now:
            best = {"venueIndex": 0, "slotIndex": planned_idx, **planned, "venue": grid[0]["venue"]}
    rec = None
    if best and planned:
        same = best["venueIndex"] == 0 and best["slotIndex"] == planned_idx
        if same:
            rec = ("Your planned start is already the best available window"
                   + ("." if planned["decision"] == "GREEN" else
                      f" today. No other hour or venue is meaningfully better; it stays a {WORD[planned['decision']]}."))
        else:
            t = slots[best["slotIndex"]].strftime("%I:%M %p").lstrip("0")
            parts = [f"Start at {t}" + ("" if best["venueIndex"] == 0 else f" at {best['venue']['name']}")]
            if planned.get("pm25") and best.get("pm25") is not None and planned["pm25"] > 0:
                ch = (best["pm25"] - planned["pm25"]) / planned["pm25"] * 100
                parts.append(f"PM2.5 {planned['pm25']:.0f}→{best['pm25']:.0f} µg/m³ ({ch:+.0f}%)")
            if planned.get("visibility_m") is not None and best.get("visibility_m") is not None:
                parts.append(f"visibility {planned['visibility_m']/1000:.1f}→{best['visibility_m']/1000:.1f} km")
            parts.append(f"{WORD[planned['decision']]} becomes {WORD[best['decision']]}" if planned["decision"] != best["decision"]
                         else f"still a {WORD[best['decision']]}, but a better one")
            rec = " · ".join(parts)
    return {"activity": p["activity"], "slots": [s.isoformat() for s in slots], "plannedIndex": planned_idx,
            "grid": grid, "best": best, "recommendation": rec,
            "bestStartIso": slots[best["slotIndex"]].isoformat() if best else None}


def whatif(ev: dict, activity: str | None = None, start_iso: str | None = None,
           sensitive: bool | None = None, intensity: str | None = None, raw: dict | None = None) -> dict:
    act = activity or ev["activity"]
    p = profiles.effective(act, intensity or (ev.get("intensity") if act == ev["activity"] else None),
                           ev.get("sensitive") if sensitive is None else sensitive, ev.get("durationMin"))
    v = primary_venue(ev)
    target = parse_iso(start_iso) if start_iso else assessment_target(ev)
    snap = envdata.snapshot(raw or envdata.fetch(v["lat"], v["lon"]), target)
    r = rules.evaluate(p, snap, ground_input(ev["eventId"]), crowd_aggregate(ev["eventId"]), indoor=bool(v.get("indoor")))
    return {"activity": act, "label": p["label"], "target": target.isoformat(), "decision": r["decision"],
            "score": r["score"], "reasons": r["reasons"], "sensitive": p["sensitive"]}


def roll_demo(event_ids: list[str]) -> list[dict]:
    """Move each demo event to the next morning (same clock time), reschedule its checks and reassess."""
    out, now = [], now_ist()
    for eid in event_ids:
        ev = store.get_event(eid)
        if not ev:
            continue
        old = parse_iso(ev["startTime"]).astimezone(IST)
        nxt = (now + timedelta(days=1)).replace(hour=old.hour, minute=old.minute, second=0, microsecond=0)
        schedule.delete_for(eid)
        sch = schedule.create_checkpoints(eid, nxt.isoformat())
        store.update_event(eid, {"startTime": nxt.isoformat(), "schedules": sch, "override": None,
                                 "followupAt": None, "nextCheck": sch[0]["at"] if sch else None, "status": ev.get("status") if ev.get("status") != "CANCELLED" else "SCHEDULED"})
        store.append_feed(eid, {"type": "edit", "text": f"Moved to {nxt.strftime('%d %b, %I:%M %p').replace(' 0', ' ')}"})
        a = run(eid, "scheduled:roll", function_name="assess")
        out.append({"eventId": eid, "startTime": nxt.isoformat(), "decision": a["decision"] if a else None})
    return out
