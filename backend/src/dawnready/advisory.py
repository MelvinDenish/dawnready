"""Advisory generation: Bedrock explains the rules-engine decision; it never decides.

Every Bedrock response is validated against a schema and safety checks. Any output
that contradicts the deterministic decision (or contains unsafe advice) is rejected
and replaced by a deterministic template advisory.
"""
from __future__ import annotations

import json
import re

from . import llm

SCHEMA = {
    "type": "object",
    "properties": {
        "decision": {"type": "string", "enum": ["GREEN", "DELAY", "STOP", "REASSESS"],
                     "description": "Must equal the rules-engine decision exactly."},
        "summary": {"type": "string", "description": "One or two plain-language sentences for organisers."},
        "reasons": {"type": "array", "items": {"type": "string"}, "maxItems": 5},
        "organizerChecklist": {"type": "array", "items": {"type": "string"}, "minItems": 3, "maxItems": 7},
        "participantChecklist": {"type": "array", "items": {"type": "string"}, "minItems": 2, "maxItems": 6},
        "sensitiveNote": {"type": "string", "description": "Note for asthma-prone, children, elderly participants."},
    },
    "required": ["decision", "summary", "reasons", "organizerChecklist", "participantChecklist", "sensitiveNote"],
}

SYSTEM = """You are DawnReady's advisory writer for outdoor sports and recreation events in India.
A deterministic rules engine has ALREADY made the readiness decision. Your job is to EXPLAIN it and
produce practical, activity-specific checklists. Hard rules:
- Copy the decision exactly. Never soften, upgrade or contradict it.
- Base every reason on the provided rule trace and readings. Never invent numbers.
- Never claim conditions are "safe" or "guaranteed"; GREEN means no configured critical risk was detected.
- Never suggest masks, inhalers or breathing exercises as a way to make strenuous exercise acceptable
  in polluted air. Never give medical diagnoses or dosing advice.
- For STOP: advise postponing, relocating indoors or cancelling — not "proceed carefully".
- Keep items short (max ~14 words), concrete and specific to the activity.
- Start from the baseline checklists in the context: keep every baseline item's meaning (you may reword it),
  then add up to 2 activity-specific items. Never drop "do not travel" / "wait before leaving" type items.
- Do not mention any decision other than the one given (no "GREEN" text in a STOP advisory).
"""

_BANNED = [
    r"\bmask(s)?\b.*\b(safe|protect|allow|enough|ok)\b",
    r"\b(safe|okay|fine)\b.*\bwith (a )?mask",
    r"breathing exercise",
    r"\binhaler\b.*\b(before|prior)\b",
    r"\bguarantee",
    r"\b(completely|totally|perfectly) safe\b",
]
_UNSAFE_FOR_HOLD = [r"\bgo ahead\b", r"\bproceed as (planned|normal|scheduled)\b", r"\bsafe to (play|run|start|proceed|ride)\b"]


def validate(out: dict, decision: str) -> list[str]:
    errs = []
    for k in SCHEMA["required"]:
        if k not in out:
            errs.append(f"missing {k}")
    if errs:
        return errs
    if out["decision"] != decision:
        errs.append(f"decision mismatch: model said {out['decision']}, rules said {decision}")
    for k in ("reasons", "organizerChecklist", "participantChecklist"):
        if not isinstance(out[k], list) or not all(isinstance(x, str) and x.strip() for x in out[k]):
            errs.append(f"{k} must be a list of strings")
    if not isinstance(out["summary"], str) or len(out["summary"]) > 600:
        errs.append("summary invalid")
    blob = json.dumps(out, ensure_ascii=False).lower()
    for pat in _BANNED:
        if re.search(pat, blob):
            errs.append(f"unsafe content: /{pat}/")
    others = {"GREEN": ["GREEN"], "DELAY": ["DELAY", "ON HOLD"], "STOP": ["STOP"], "REASSESS": ["REASSESS"]}
    for d, words in others.items():
        if d != decision and any(re.search(rf"\b{w}\b", out["summary"].upper()) for w in words):
            errs.append(f"summary names a different decision ({d})")
    if decision in ("DELAY", "STOP", "REASSESS"):
        for pat in _UNSAFE_FOR_HOLD:
            if re.search(pat, out["summary"].lower()):
                errs.append(f"summary contradicts {decision}: /{pat}/")
    return errs


# ------------------------------------------------------------------ templates
_ORG = {
    "GREEN": ["Share the live status link with all participants",
              "Do a quick ground walk before warm-up",
              "Keep the reassessment link open until the start"],
    "DELAY": ["Announce the hold now — before people leave home",
              "Keep participants in a sheltered area, no intense warm-up",
              "Upload a fresh GroundCheck photo before the next check",
              "Prepare an indoor or later-time fallback"],
    "STOP": ["Announce the postponement immediately via the status link",
             "Tell people not to travel to the venue",
             "Pick a new time with the Dawn Window planner or move indoors",
             "Inform referees, marshals and the medical team"],
    "REASSESS": ["Treat the event as not ready until data returns",
                 "Upload a GroundCheck photo from the venue",
                 "Trigger a manual reassessment in 15–20 minutes"],
}
_PART = {
    "GREEN": ["Arrive on time and warm up gradually in the cold",
              "Carry water and a light layer",
              "Check the status link once more before leaving"],
    "DELAY": ["Wait before leaving home — the start is on hold",
              "Watch the status link for the next update",
              "Avoid hard warm-ups until the event is cleared"],
    "STOP": ["Do not travel to the venue at the planned time",
             "Watch the status link for the new date or time"],
    "REASSESS": ["Hold off travelling until the status updates",
                 "Keep the status link open for the next check"],
}
_SENSITIVE = {
    "GREEN": "Participants with asthma or heart/lung conditions should follow their usual medical plan and stop if they feel unwell.",
    "DELAY": "People with asthma, children and older adults should stay indoors until the event is cleared.",
    "STOP": "People with asthma, children and older adults should avoid strenuous outdoor activity under these conditions.",
    "REASSESS": "Sensitive participants should wait indoors until conditions are confirmed.",
}


def template(event: dict, profile: dict, result: dict) -> dict:
    d = result["decision"]
    org = _ORG[d] + (profile.get("org_checklist", [])[:3] if d in ("GREEN", "DELAY") else [])
    first = result["reasons"][0] if result.get("reasons") else ""
    summary = f"{result['headline']} {first}".strip()
    return {"decision": d, "summary": summary, "reasons": result["reasons"][:5],
            "organizerChecklist": org[:7], "participantChecklist": _PART[d],
            "sensitiveNote": _SENSITIVE[d], "source": "template", "modelId": None, "latencyMs": 0}


def _context(event: dict, profile: dict, result: dict, env: dict | None) -> str:
    env = env or {}
    ctx = {
        "event": {"name": event.get("name"), "activity": profile["label"], "intensity": profile["intensity"],
                  "durationMin": event.get("durationMin"), "startTime": event.get("startTime"),
                  "venue": (event.get("venues") or [{}])[0].get("name"),
                  "sensitiveGroupMode": profile["sensitive"], "expectedParticipants": event.get("headcount")},
        "decision": result["decision"], "headline": result["headline"], "score": result["score"],
        "confidence": result["confidence"], "groundStatus": result["groundStatus"],
        "firedRules": [t for t in result["ruleTrace"] if t["effect"] in ("DELAY", "STOP", "REASSESS")],
        "passedChecks": [t["message"] for t in result["ruleTrace"] if t["effect"] == "PASS"],
        "forecastVsGround": result.get("discrepancy"),
        "readings": {k: env.get(k) for k in ("temp_c", "feels_c", "rh", "wind_kmh", "visibility_m",
                                              "precip_mm", "pm25", "pm10")} | {"aqi": (env.get("aqi") or {}).get("aqi"),
                                                                                  "aqiCategory": (env.get("aqi") or {}).get("category")},
        "activityContext": profile.get("why"),
        "baselineOrganizerChecklist": template(event, profile, result)["organizerChecklist"],
        "baselineParticipantChecklist": template(event, profile, result)["participantChecklist"],
    }
    return ("Write the advisory for this assessment by calling the tool.\n\n"
            + json.dumps(ctx, ensure_ascii=False, default=str))


def generate(event: dict, profile: dict, result: dict, env: dict | None) -> dict:
    fallback = template(event, profile, result)
    try:
        r = llm.call_tool(SYSTEM, _context(event, profile, result, env), "write_advisory", SCHEMA,
                          "Return the explanation and checklists for the rules-engine decision.")
    except Exception as e:  # noqa: BLE001
        return {**fallback, "bedrockError": str(e)[:300]}
    out = r["input"]
    errs = validate(out, result["decision"])
    if errs:
        return {**fallback, "bedrockRejected": errs, "modelId": r["modelId"], "latencyMs": r["latencyMs"]}
    return {**out, "source": "bedrock", "modelId": r["modelId"], "latencyMs": r["latencyMs"]}
