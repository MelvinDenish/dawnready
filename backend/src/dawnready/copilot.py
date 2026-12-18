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

SYSTEM = """You are "Ask DawnReady", a co-pilot for an outdoor event organiser in India.
You ONLY use the JSON context provided (latest rules-engine assessment, a start-time window and what-if
evaluations computed by the same deterministic engine). Rules:
- Never change or contradict a decision; quote decisions exactly as given in the context.
- If asked about something not covered by the context, say what extra check the organiser can run in DawnReady.
- No medical advice; never say masks or breathing exercises make strenuous exercise acceptable in polluted air.
- Be concise: at most 5 short sentences or bullets. Times in 12-hour IST."""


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
    return {"event": {k: ev.get(k) for k in ("name", "activity", "intensity", "startTime", "durationMin",
                                             "sensitive", "headcount")},
            "venues": [v.get("name") for v in ev.get("venues") or []],
            "latestAssessment": {k: latest.get(k) for k in ("decision", "score", "headline", "reasons",
                                                            "confidence", "groundStatus", "env")},
            "startWindow": {"recommendation": win.get("recommendation"),
                            "primaryVenueByHour": [{"time": parse_iso(s["time"]).strftime("%I:%M %p"),
                                                    "decision": s["decision"], "score": s["score"],
                                                    "aqi": s["aqi"], "visibility_m": s["visibility_m"]}
                                                   for s in (win["grid"][0]["slots"] if win.get("grid") else [])]},
            "whatIf": alts}


def _fallback(question: str, ctx: dict) -> str:
    q = question.lower()
    la = ctx["latestAssessment"]
    lines = []
    m = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm|a\.m\.|p\.m\.)?", q)
    hour = None
    if m and re.search(r"(am|pm|o'?clock|start|at)", q):
        hour = int(m.group(1)) % 12 + (12 if (m.group(3) or "").startswith("p") else 0)
    if hour is not None:
        hit = next((s for s in ctx["startWindow"]["primaryVenueByHour"] if int(s["time"][:2]) % 12 == hour % 12
                    and s["time"].endswith("AM" if hour < 12 else "PM")), None)
        if hit:
            lines.append(f"At {hit['time'].lstrip('0')} the rules engine gives {hit['decision']} "
                         f"(score {hit['score'] or '—'}, est. AQI {hit['aqi']}, visibility "
                         f"{(hit['visibility_m'] or 0) / 1000:.1f} km).")
            lines.append(f"Current plan: {la.get('decision')} (score {la.get('score')}).")
            if ctx["startWindow"]["recommendation"]:
                lines.append(ctx["startWindow"]["recommendation"])
        else:
            lines.append("That time is outside the 4–11 AM window DawnReady scores. Try the Start window tab.")
    elif re.search(r"\b(when|time|later|earlier|shift|start)\b", q):
        lines.append(ctx["startWindow"]["recommendation"] or "No better window found today.")
        for s in ctx["startWindow"]["primaryVenueByHour"]:
            lines.append(f"• {s['time']}: {s['decision']} (score {s['score'] or '—'}, AQI {s['aqi']})")
    elif re.search(r"\b(switch|instead|change|5k|walk|yoga|activity|format)\b", q):
        for a in ctx["whatIf"]:
            lines.append(f"• {a['label']}{' (sensitive mode)' if a.get('sensitive') else ''}: {a['decision']}"
                         f" — {a['reasons'][0] if a['reasons'] else ''}")
    else:
        lines.append(f"Current decision: {la.get('decision')} — {la.get('headline')}")
        lines += [f"• {r}" for r in (la.get('reasons') or [])[:3]]
        lines.append("Try asking: 'What if we start later?' or 'Can we switch to a walkathon?'")
    return "\n".join(lines)


def ask(ev: dict, question: str, history: list[dict] | None = None) -> dict:
    ctx = _context(ev)
    msgs = []
    for h in (history or [])[-6:]:
        if h.get("role") in ("user", "assistant") and h.get("text"):
            msgs.append({"role": h["role"], "text": h["text"][:1500]})
    msgs.append({"role": "user", "text": f"CONTEXT:\n{json.dumps(ctx, default=str)}\n\nQUESTION: {question[:800]}"})
    if msgs[0]["role"] != "user":
        msgs = msgs[1:]
    try:
        r = llm.call_text(SYSTEM, msgs)
        return {"answer": r["text"], "source": "bedrock", "modelId": r["modelId"], "latencyMs": r["latencyMs"]}
    except Exception as e:  # noqa: BLE001
        return {"answer": _fallback(question, ctx), "source": "rules-engine", "bedrockError": str(e)[:200]}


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
