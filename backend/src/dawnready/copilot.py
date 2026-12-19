"""Ask DawnReady (organizer copilot) and the post-event report.

The copilot is grounded: its context is the latest deterministic assessment plus
pre-computed what-if evaluations from the same rules engine, so any "what if"
answer it gives is consistent with real decisions. Without Bedrock it falls back
to deterministic answers built from the same data.
"""
from __future__ import annotations

import json
import re

from . import envdata, llm, pipeline, profiles, store
from .util import parse_iso

SYSTEM = """You are "Ask DawnReady", talking with the organiser of an outdoor event in India the night before or
the morning of the event. Sound like an experienced, calm event-safety coordinator: warm, direct, practical.

How to answer:
- Lead with the answer in plain words ("Yes, moving to 5 AM helps." / "No, 8 AM would be worse.").
- Then give the reason in one or two sentences, as an insight, not a data dump. Use at most one or two numbers.
- End with a practical suggestion the organiser can act on (a time, a venue, a format, a next step in DawnReady).
- 2 to 4 sentences. No bullet lists unless the organiser asks to compare several options.
- Say Go / Hold / Stop / Recheck (never GREEN / DELAY / STOP / REASSESS) and never use internal words like
  "rules engine", "score", "assessment" or "context".

Hard rules:
- Use ONLY the facts in CONTEXT (decisions there come from DawnReady's safety rules). Never invent numbers.
- Never change or soften a decision. If something would still be Hold or Stop, say so.
- No medical advice; never suggest masks, inhalers or breathing exercises as a way to make exercise acceptable.
- If the question is outside what the context covers, say so briefly and suggest the DawnReady feature that helps
  (GroundCheck photo, Start window, Announcements)."""

WORD = {"GREEN": "Go", "DELAY": "Hold", "STOP": "Stop", "REASSESS": "Recheck"}
_RANK = {"GREEN": 3, "DELAY": 2, "STOP": 1, "REASSESS": 0}


def _t(iso_or_label: str) -> str:
    try:
        return parse_iso(iso_or_label).strftime("%I:%M %p").lstrip("0").replace(":00", "")
    except Exception:  # noqa: BLE001
        return iso_or_label.lstrip("0").replace(":00", "")


def _insights(ev: dict, latest: dict, win: dict, alts: list[dict]) -> dict:
    """Pre-digested observations so answers can sound like advice rather than a table."""
    slots = win["grid"][0]["slots"] if win.get("grid") else []
    reasons = " ".join(latest.get("reasons") or []).lower()
    driver = ("air pollution" if "air quality" in reasons else
              "poor visibility" if any(w in reasons for w in ("visibility", "fog", "ground")) else
              "the weather" if any(w in reasons for w in ("rain", "wind", "cold", "feels")) else
              "missing data" if "unavailable" in reasons else "nothing serious")
    out: dict = {"mainDriver": driver, "currentDecision": WORD.get(latest.get("decision"), latest.get("decision"))}
    aqis = [(s["time"], s.get("aqi")) for s in slots if s.get("aqi") is not None]
    if aqis:
        peak = max(aqis, key=lambda x: x[1])
        low = min(aqis, key=lambda x: x[1])
        worst = [s for s in slots if s["decision"] == min(slots, key=lambda x: _RANK[x["decision"]])["decision"]]
        out["airPeaksAround"] = _t(peak[0])
        out["airCleanestAround"] = _t(low[0])
        if worst and worst[0]["decision"] != slots[0]["decision"]:
            out["worstStretch"] = f"{_t(worst[0]['time'])} to {_t(worst[-1]['time'])}"
    best = win.get("best")
    if best:
        out["bestOption"] = {"time": _t(best["time"]), "venue": best["venue"]["name"],
                             "decision": WORD[best["decision"]],
                             "isPlannedSlot": best["venueIndex"] == 0 and best["slotIndex"] == win.get("plannedIndex")}
    out["formatsThatWouldBeGo"] = [a["label"] for a in alts if a["decision"] == "GREEN" and not a.get("sensitive")]
    out["formatsStillHeldOrStopped"] = [f"{a['label']} ({WORD[a['decision']]})" for a in alts
                                         if a["decision"] != "GREEN" and not a.get("sensitive")]
    sens = next((a for a in alts if a.get("sensitive") is not None and a["activity"] == ev["activity"]
                 and a["sensitive"] != bool(ev.get("sensitive"))), None)
    if sens:
        out["ifSensitiveModeWere" + ("Off" if ev.get("sensitive") else "On")] = WORD[sens["decision"]]
    return out


def _context(ev: dict) -> dict:
    latest = ev.get("latest") or {}
    win = pipeline.window(ev)
    v = pipeline.primary_venue(ev)
    raw = envdata.fetch(v["lat"], v["lon"])  # one fetch shared by every what-if
    alts = []
    for act in ("yoga_walk", "football", "marathon", "cricket", "cycling"):
        if act != ev["activity"]:
            try:
                alts.append(pipeline.whatif(ev, activity=act, raw=raw))
            except Exception:  # noqa: BLE001
                pass
    try:
        alts.append(pipeline.whatif(ev, sensitive=not ev.get("sensitive"), raw=raw))
    except Exception:  # noqa: BLE001
        pass
    env = latest.get("env") or {}
    return {"event": {"name": ev.get("name"), "activity": profiles.PROFILES[ev["activity"]]["label"],
                      "plannedStart": _t(ev["startTime"]), "durationMin": ev.get("durationMin"),
                      "sensitiveGroups": bool(ev.get("sensitive")), "participants": ev.get("headcount")},
            "venues": [x.get("name") for x in ev.get("venues") or []],
            "now": {"decision": WORD.get(latest.get("decision"), latest.get("decision")),
                    "why": latest.get("reasons"), "aqiCategory": env.get("aqiCategory"),
                    "visibilityKm": round(env["visibility_m"] / 1000, 1) if env.get("visibility_m") else None,
                    "groundPhoto": latest.get("groundStatus")},
            "byHourAtMainVenue": [{"time": _t(s["time"]), "decision": WORD[s["decision"]],
                                   "aqiCategory": s.get("category"),
                                   "visibilityKm": round(s["visibility_m"] / 1000, 1) if s.get("visibility_m") else None}
                                  for s in (win["grid"][0]["slots"] if win.get("grid") else [])],
            "insights": _insights(ev, latest, win, alts),
            "_slots": win["grid"][0]["slots"] if win.get("grid") else [],
            "_grid": win.get("grid") or [], "_plannedIndex": win.get("plannedIndex", 0)}


def _fallback(question: str, ctx: dict) -> str:
    """Natural-language answers without a model, built from the same insights."""
    q = question.lower()
    ins, now, ev = ctx["insights"], ctx["now"], ctx["event"]
    act = ev["activity"].lower()
    best = ins.get("bestOption")
    cur = now["decision"]

    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?", q)
    if m and re.search(r"(am|pm|o'?clock|start|at|move|shift)", q):
        hour = int(m.group(1)) % 12 + (12 if (m.group(3) or "").startswith("p") else 0)
        hit = next((s for s in ctx["_slots"] if parse_iso(s["time"]).hour == hour), None)
        if not hit:
            return ("I only look at start times between 4 and 11 in the morning. "
                    "Pick a time in that range and I'll tell you how it compares.")
        d, label = WORD[hit["decision"]], _t(hit["time"])
        better = _RANK[hit["decision"]] > {"Go": 3, "Hold": 2, "Stop": 1, "Recheck": 0}.get(cur, 0)
        worse = _RANK[hit["decision"]] < {"Go": 3, "Hold": 2, "Stop": 1, "Recheck": 0}.get(cur, 0)
        if better:
            msg = f"Yes, {label} looks better: it would be a {d} instead of today's {cur}."
        elif worse:
            msg = f"{label} would actually be worse, a {d} rather than a {cur}."
        else:
            msg = f"{label} doesn't really change things; it would still be a {d}."
        if ins.get("airPeaksAround") and ins["mainDriver"] == "air pollution":
            msg += f" Pollution here tends to build after sunrise and peaks around {ins['airPeaksAround']}"
            msg += f", and it's cleanest around {ins['airCleanestAround']}." if ins.get("airCleanestAround") else "."
        if best and not best["isPlannedSlot"] and best["time"] != label:
            msg += f" If you can move, {best['time']}" + (f" at {best['venue']}" if best["venue"] != ctx["venues"][0] else "") + \
                   f" is your best bet today ({best['decision']})."
        return msg

    if re.search(r"\b(indoor|venue|backup|other ground|another ground|relocat|hall|arena)\b", q):
        grid, pi = ctx["_grid"], ctx["_plannedIndex"]
        if len(grid) < 2:
            return ("You only have one venue on this event. Add an indoor or backup venue in the event settings "
                    "and I can compare them for you.")
        here_d = grid[0]["slots"][pi]["decision"]
        parts = []
        for row in grid[1:]:
            d_raw = row["slots"][pi]["decision"]
            d, name = WORD[d_raw], row["venue"]["name"]
            if d_raw == here_d:
                parts.append(f"{name} wouldn't help at {ev['plannedStart']}; it would still be a {d}")
            elif _RANK[d_raw] > _RANK[here_d]:
                parts.append(f"{name} would be better at {ev['plannedStart']}: a {d} instead of a {WORD[here_d]}")
            else:
                parts.append(f"{name} would be worse at {ev['plannedStart']}, a {d}")
        msg = ". ".join(parts) + "."
        if ins["mainDriver"] == "air pollution" and any("wouldn't help" in x for x in parts):
            msg += " Moving indoors doesn't fix polluted air unless the hall has proper air filtering."
        if best and not best["isPlannedSlot"]:
            msg += f" Changing the time does more: {best['time']}" + \
                   (f" at {best['venue']}" if best["venue"] != ctx["venues"][0] else "") + f" would be a {best['decision']}."
        return msg

    if re.search(r"\b(when|time|later|earlier|shift|best|reschedul|postpone)\b", q):
        if best and best["isPlannedSlot"]:
            msg = f"Your planned {ev['plannedStart']} start is already the best you'll get today"
            msg += "." if best["decision"] == "Go" else f", but it's still a {best['decision']}."
        elif best:
            msg = f"Your best option today is {best['time']}" + \
                  (f" at {best['venue']}" if best["venue"] != ctx["venues"][0] else "") + f", which would be a {best['decision']}."
        else:
            msg = "I couldn't find a clearly better slot this morning."
        if ins.get("worstStretch"):
            msg += f" Avoid {ins['worstStretch']}; that's when conditions are at their worst."
        if best and best["decision"] != "Go":
            msg += " If the date is flexible, a later day may be the safer call."
        return msg

    if re.search(r"\b(switch|instead|change|5k|walk|yoga|cricket|cycl|activity|format|run)\b", q):
        go, held = ins.get("formatsThatWouldBeGo") or [], ins.get("formatsStillHeldOrStopped") or []
        if go:
            msg = f"A lighter format would work: {', '.join(go).lower()} would get a Go at the same time and place."
        else:
            msg = "Switching format doesn't help much today; every option I checked is still on Hold or Stop."
        if held and go:
            msg += f" Higher-effort options like {', '.join(h.split(' (')[0].lower() for h in held[:2])} would still be held back."
        if ins["mainDriver"] == "air pollution":
            if go:
                msg += " The issue is the air, and lighter activity means people breathe in less of it."
            else:
                msg += " The problem is the air itself, so a different format doesn't get around it."
                if best and not best["isPlannedSlot"]:
                    msg += f" Changing the time helps more: {best['time']} would be a {best['decision']}."
        return msg

    if re.search(r"\b(kid|child|children|asthma|elder|old|sensitive|safe)\b", q):
        if ev["sensitiveGroups"]:
            return (f"Sensitive-group mode is already on, so the limits are stricter than usual, and today that gives a {cur}. "
                    "Anyone with asthma, plus young children and older adults, should stay indoors until the status turns Go.")
        flip = ins.get("ifSensitiveModeWereOn")
        return ("If children, older adults or people with asthma are taking part, turn on sensitive-group mode."
                + (f" With it on, today's decision would be a {flip}." if flip else ""))

    why = (now.get("why") or [""])[0]
    driver = ins["mainDriver"]
    msg = f"Right now it's a {cur}, mainly because of {driver}." if driver != "nothing serious" else \
          f"Right now it's a {cur}; nothing serious stands out."
    if driver == "air pollution" and now.get("aqiCategory"):
        msg += f" The air at start time is in the '{now['aqiCategory']}' band, which is too much for {ev['durationMin'] or 90} minutes of {act}."
        if now.get("visibilityKm") and now["visibilityKm"] >= 1:
            msg += f" Visibility is fine ({now['visibilityKm']} km), so it's purely an air problem."
    elif why:
        msg += f" {why}"
    if best and not best["isPlannedSlot"]:
        msg += f" Moving to {best['time']} would make it a {best['decision']}."
    return msg


_TIME_RE = re.compile(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", re.IGNORECASE)
_DECISION_RE = re.compile(r"\b(go|hold|stop|recheck|green|delay|reassess)\b", re.IGNORECASE)
_UNSAFE_RE = re.compile(r"\b(safe|safely|safety|guarantee|mask|inhaler|breathing exercise)\b", re.IGNORECASE)


def _facts(text: str) -> tuple[set, set]:
    times = {(int(h) % 12, (m or "00"), ap.lower()) for h, m, ap in _TIME_RE.findall(text)}
    words = {w.lower() for w in _DECISION_RE.findall(text)}
    return times, words


def polish_ok(draft: str, answer: str) -> bool:
    """The model may reword the draft but may not add times, decision words or safety claims."""
    dt, dw = _facts(draft)
    at, aw = _facts(answer)
    if not at <= dt or not aw <= dw:
        return False
    if _UNSAFE_RE.search(answer) and not _UNSAFE_RE.search(draft):
        return False
    return 0 < len(answer) <= 900


POLISH = SYSTEM + """

You will receive the organiser's QUESTION, background CONTEXT and a DRAFT answer that is already factually correct.
Rewrite the DRAFT so it reads like a natural, friendly reply to the QUESTION. You may reorder and reword it,
but do NOT add any new facts, numbers, times, venues or Go/Hold/Stop words, and do not drop the suggestion.
Do not end with a bare status word or label."""


def ask(ev: dict, question: str, history: list[dict] | None = None) -> dict:
    ctx = _context(ev)
    draft = _fallback(question, ctx)
    model_ctx = {k: v for k, v in ctx.items() if not k.startswith("_")}
    prompt = (f"CONTEXT:\n{json.dumps(model_ctx, default=str)}\n\nQUESTION: {question[:800]}\n\n"
              f"DRAFT:\n{draft}\n\nReply with the rewritten answer only.")
    try:
        r = llm.call_text(POLISH, [{"role": "user", "text": prompt}], max_tokens=350)
        ans = re.sub(r"\s+(Go|Hold|Stop|Recheck)\.?\s*$", "", r["text"].strip().strip('"'))
        if polish_ok(draft, ans):
            return {"answer": ans, "source": "bedrock", "modelId": r["modelId"], "latencyMs": r["latencyMs"]}
        return {"answer": draft, "source": "rules-engine", "bedrockRejected": "rewrite changed facts"}
    except Exception as e:  # noqa: BLE001
        return {"answer": draft, "source": "rules-engine", "bedrockError": str(e)[:200]}


# ------------------------------------------------------------------ report
def report(ev: dict) -> dict:
    hist = list(reversed(store.history(ev["eventId"], 100)))
    obs = store.list_observations(ev["eventId"], 25)
    if not hist:
        return {"event": ev, "assessments": [], "narrative": "No assessments yet."}
    changes = []
    prev = None
    for a in hist:
        if a["decision"] != prev:
            changes.append({"at": a["at"], "decision": a["decision"], "trigger": a["trigger"],
                            "reason": (a.get("reasons") or [""])[0]})
            prev = a["decision"]
    aqis = [a["env"].get("aqi") for a in hist if a.get("env", {}).get("aqi") is not None]
    vis = [a["env"].get("visibility_m") for a in hist if a.get("env", {}).get("visibility_m") is not None]
    p = profiles.PROFILES.get(ev["activity"], {})
    t = lambda iso: parse_iso(iso).strftime("%I:%M %p").lstrip("0")  # noqa: E731
    narrative = (f"DawnReady ran {len(hist)} assessments for {ev['name']} ({p.get('label', ev['activity'])}) "
                 f"between {t(hist[0]['at'])} and {t(hist[-1]['at'])}. "
                 + (f"Estimated AQI ranged {min(aqis)}–{max(aqis)}. " if aqis else "")
                 + (f"Forecast visibility ranged {min(vis)/1000:.1f}–{max(vis)/1000:.1f} km. " if vis else "")
                 + f"{len(obs)} ground photo(s) were analysed. Status changes: "
                 + "; ".join(f"{t(c['at'])} → {c['decision']}" for c in changes) + ".")
    narrative_source = "template"
    try:
        r = llm.call_text("You write a concise, factual post-event readiness report (max 120 words) for a college "
                          "sports committee. Use ONLY the JSON provided. No medical advice.",
                          [{"role": "user", "text": json.dumps({"event": ev.get("name"), "changes": changes,
                                                                 "aqiRange": [min(aqis), max(aqis)] if aqis else None,
                                                                 "assessments": len(hist), "photos": len(obs),
                                                                 "draft": narrative}, default=str)}], max_tokens=400)
        narrative, narrative_source = r["text"], f"bedrock:{r['modelId']}"
    except Exception:  # noqa: BLE001
        pass
    return {"eventId": ev["eventId"], "name": ev["name"], "narrative": narrative,
            "narrativeSource": narrative_source, "statusChanges": changes,
            "assessments": [{k: a.get(k) for k in ("at", "trigger", "decision", "score", "confidence", "simulated")}
                            | {"aqi": a.get("env", {}).get("aqi"), "visibility_m": a.get("env", {}).get("visibility_m"),
                               "pm25": a.get("env", {}).get("pm25")} for a in hist],
            "photos": len(obs)}
