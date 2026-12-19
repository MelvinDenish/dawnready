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
- 2 to 4 sentences of plain text. No markdown, no headings, no labels like "Status:" or "Suggestion:".
  No bullet lists unless the organiser asks to compare several options.
- Say Go / Hold / Stop / Recheck (never GREEN / DELAY / STOP / REASSESS) and never use internal words like
  "rules engine", "score", "assessment" or "context".

Hard rules:
- Use ONLY the facts in CONTEXT (decisions there come from DawnReady's safety rules). Never invent numbers.
- Never change or soften a decision. If something would still be Hold or Stop, say so.
- No medical advice; never suggest masks, inhalers or breathing exercises as a way to make exercise acceptable.
- If the question is outside what the context covers, say so briefly.
- Only mention DawnReady features that exist: the Start window tab, GroundCheck photos (they check visibility,
  not air), the Announce tab (messages in English/Hindi/Tamil, WhatsApp, email), automatic checks, and the
  public status page. Never invent other features."""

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
            "weatherAtStart": {k: env.get(k) for k in ("temp_c", "feels_c", "rh", "wind_kmh", "gust_kmh", "precip_mm")},
            "venuesAtPlannedStart": [{"venue": row["venue"]["name"], "indoor": bool(row["venue"].get("indoor")),
                                      "decision": WORD[row["slots"][win.get("plannedIndex", 0)]["decision"]]}
                                     for row in (win.get("grid") or [])],
            "whatYouToldParticipants": (latest.get("advisory") or {}).get("participantChecklist"),
            "organiserChecklist": (latest.get("advisory") or {}).get("organizerChecklist"),
            "limitsForThisEvent": {"holdBelowVisibility_m": (latest.get("thresholds") or {}).get("vis_delay_m"),
                                   "stopBelowVisibility_m": (latest.get("thresholds") or {}).get("vis_stop_m"),
                                   "holdFromAirBand": (latest.get("thresholds") or {}).get("aqi_delay"),
                                   "stopFromAirBand": (latest.get("thresholds") or {}).get("aqi_stop")},
            "nextAutomaticCheck": _t(ev["nextCheck"]) if ev.get("nextCheck") else None,
            "insights": _insights(ev, latest, win, alts),
            "_slots": win["grid"][0]["slots"] if win.get("grid") else [],
            "_grid": win.get("grid") or [], "_plannedIndex": win.get("plannedIndex", 0)}


_INTENTS = [r"\b\d{1,2}(:\d{2})?\s*(am|pm)\b", r"\b(indoor|venue|backup|relocat|hall|arena)\b",
            r"\b(best time|when should|when is|reschedul|postpone|later|earlier)\b",
            r"\b(switch|instead|walkathon|5k|yoga|cricket|cycling|format)\b",
            r"\b(kid|kids|child|children|asthma|elderly|sensitive)\b",
            r"\b(why|main problem|reason|what'?s wrong|cause)\b"]


def matched_intent(question: str) -> bool:
    q = question.lower()
    return any(re.search(p, q) for p in _INTENTS)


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
_DECISION_RE = re.compile(r"\b(Go|Hold|Stop|Recheck|GO|HOLD|STOP|RECHECK|GREEN|DELAY|REASSESS)\b")  # capitalised = status
_NORM = {"go": "go", "green": "go", "hold": "hold", "delay": "hold", "stop": "stop", "recheck": "recheck", "reassess": "recheck"}
_UNSAFE_RE = re.compile(r"\b(is|are|it's|it is|be|perfectly|completely|totally)\s+safe\b|\bsafe to\b|\bguarantee|\bmask|\binhaler"
                        r"|breathing exercise", re.IGNORECASE)


_PROCEED_RE = re.compile(r"\b(proceed|go ahead|as planned|as scheduled|carry on|good to go|all clear|start on time)\b",
                         re.IGNORECASE)
_FEATURE_RE = re.compile(r"\b[\w']+(?: [\w']+)? (?:tab|feature|planner|section|page)\b", re.IGNORECASE)
_REAL_FEATURES = ("start window", "window", "groundcheck", "announce", "share", "overview", "history",
                  "ask dawnready", "status page", "public page", "event page", "status")


def _tkey(h, m, ap) -> str:
    return f"{int(h) % 12 or 12}:{m or '00'} {ap.lower()}"


def _facts(text: str) -> tuple[set, set]:
    times = {_tkey(*t) for t in _TIME_RE.findall(text)}
    words = {_NORM[w.lower()] for w in _DECISION_RE.findall(text)}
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


def grounded_errors(answer: str, ctx: dict) -> list[str]:
    """Sentence-level fact check for free answers: every status attached to a time must match the forecast
    for that time, statuses without a time must exist somewhere in the context, and no safety promises."""
    errs = []
    by_time: dict[str, set] = {}
    for row in ctx["_grid"]:
        for sl in row["slots"]:
            k = _tkey(parse_iso(sl["time"]).strftime("%I"), "00", parse_iso(sl["time"]).strftime("%p"))
            by_time.setdefault(k, set()).add(_NORM[WORD[sl["decision"]].lower()])
    known = {_NORM[w.lower()] for w in _DECISION_RE.findall(json.dumps({k: v for k, v in ctx.items() if not k.startswith("_")}))}
    known.add(_NORM[ctx["now"]["decision"].lower()] if ctx["now"]["decision"] else "recheck")
    allowed_times = {_tkey(*t) for t in _TIME_RE.findall(json.dumps({k: v for k, v in ctx.items() if not k.startswith("_")}))}
    for sent in re.split(r"(?<=[.!?])\s+", answer):
        times = {_tkey(*t) for t in _TIME_RE.findall(sent)}
        words = {_NORM[w.lower()] for w in _DECISION_RE.findall(sent)}
        for t in times:
            if t not in allowed_times and t not in by_time:
                errs.append(f"mentions {t}, which is not in the forecast window")
        if len(times) == 1 and words:
            t = next(iter(times))
            if t in by_time and not words & by_time[t]:
                errs.append(f"says {'/'.join(words)} at {t}, but the forecast gives {'/'.join(by_time[t])}")
        if words - known:
            errs.append(f"mentions status {'/'.join(words - known)} that nothing in the context supports")
        cur_word = _NORM.get((ctx["now"]["decision"] or "").lower())
        hypothetical = re.search(r"\b(would|could|if|instead|switch|switching|move|moving|alternative|option)\b", sent, re.I)
        names = [v.lower() for v in ctx.get("venues") or []]
        if words and not times and not hypothetical and cur_word and words - {cur_word} \
                and not any(n and n in sent.lower() for n in names):
            errs.append(f"states {'/'.join(words - {cur_word})} as if current, but the current status is {ctx['now']['decision']}")
    if _UNSAFE_RE.search(answer):
        errs.append("makes a safety promise or suggests masks/inhalers/breathing exercises")
    cur = (ctx["now"]["decision"] or "").lower()
    if cur != "go":
        for m in _PROCEED_RE.finditer(answer):
            if not re.search(r"\b(not|n't|don't|cannot|can't|no)\b[^.]{0,25}$", answer[:m.start()].lower()):
                errs.append(f"tells the organiser to go ahead ('{m.group(0)}') while the status is {cur.title()}")
                break
    for m in _FEATURE_RE.finditer(answer):
        if not any(k in m.group(0).lower() for k in _REAL_FEATURES):
            errs.append(f"mentions a feature that does not exist ('{m.group(0)}')")
            break
    if "**" in answer or re.search(r"^\s*#", answer, re.M):
        errs.append("uses markdown formatting; write plain sentences")
    if not 0 < len(answer) <= 1200:
        errs.append("length")
    return errs


POLISH = SYSTEM + """

You will receive the organiser's QUESTION, background CONTEXT and a DRAFT answer that is already factually correct.
Rewrite the DRAFT so it reads like a natural, friendly reply to the QUESTION. You may reorder and reword it,
but do NOT add any new facts, numbers, times, venues or Go/Hold/Stop words, and do not drop the suggestion.
Do not end with a bare status word or label."""

FREE = SYSTEM + """

Answer the organiser's latest QUESTION using CONTEXT. Write status words capitalised (Go, Hold, Stop, Recheck),
and only attach a status to a time if CONTEXT gives that status for that time ("byHourAtMainVenue",
"venuesAtPlannedStart"). If the context can't answer it, say what you'd check and where in DawnReady."""


def _clean(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)          # strip bold markdown
    return re.sub(r"\s+(go|hold|stop|recheck|green|delay|reassess)\.?\s*$", "", text.strip().strip('"'), flags=re.IGNORECASE)


def ask(ev: dict, question: str, history: list[dict] | None = None) -> dict:
    ctx = _context(ev)
    model_ctx = {k: v for k, v in ctx.items() if not k.startswith("_")}
    draft = _fallback(question, ctx)

    if matched_intent(question):
        prompt = (f"CONTEXT:\n{json.dumps(model_ctx, default=str)}\n\nQUESTION: {question[:800]}\n\n"
                  f"DRAFT:\n{draft}\n\nReply with the rewritten answer only.")
        try:
            r = llm.call_text(POLISH, [{"role": "user", "text": prompt}], max_tokens=350)
            ans = _clean(r["text"])
            if polish_ok(draft, ans):
                return {"answer": ans, "source": "bedrock", "mode": "guided", "modelId": r["modelId"]}
        except Exception:  # noqa: BLE001
            pass
        return {"answer": draft, "source": "rules-engine", "mode": "guided"}

    # Open question: the model answers from the full context; a fact-checker verifies it.
    msgs = []
    for h in (history or [])[-6:]:
        if h.get("role") in ("user", "assistant") and h.get("text"):
            msgs.append({"role": h["role"], "text": str(h["text"])[:1200]})
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    msgs.append({"role": "user", "text": f"CONTEXT:\n{json.dumps(model_ctx, default=str)}\n\nQUESTION: {question[:800]}"})
    try:
        r = llm.call_text(FREE, msgs, max_tokens=400)
        ans = _clean(r["text"])
        errs = grounded_errors(ans, ctx)
        if errs:  # one corrective retry
            msgs += [{"role": "assistant", "text": ans},
                     {"role": "user", "text": "That answer has problems: " + "; ".join(errs[:3]) +
                      ". Rewrite it using only facts from CONTEXT."}]
            r = llm.call_text(FREE, msgs, max_tokens=400)
            ans = _clean(r["text"])
            errs = grounded_errors(ans, ctx)
        if not errs:
            return {"answer": ans, "source": "bedrock", "mode": "open", "modelId": r["modelId"]}
    except Exception:  # noqa: BLE001
        pass
    return {"answer": ("I can't answer that one reliably from this morning's data. " + draft), "source": "rules-engine",
            "mode": "open"}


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
