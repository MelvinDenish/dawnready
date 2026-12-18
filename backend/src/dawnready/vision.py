"""GroundCheck visibility classifier built on Amazon Rekognition output.

Rekognition does not measure meteorological visibility. DawnReady combines:
  1. Reference markers — printed "DR-25", "DR-50", "DR-100", "DR-200" signs placed
     at known distances (read with DetectText) and traffic cones (DetectLabels).
     The furthest readable marker gives a *lower bound* on visibility.
  2. Scene labels such as Fog / Mist / Smog / Haze (DetectLabels).
  3. Image quality — brightness, sharpness, contrast (DetectLabels IMAGE_PROPERTIES).

A dark or blurry photo is "inconclusive" — never evidence of good conditions.
"""
from __future__ import annotations

import re

MARKER_DISTANCES = [25, 50, 100, 200]
MAX_MARKER_M = max(MARKER_DISTANCES)
_MARKER_RE = re.compile(r"\bDR\s*[-–_.:]?\s*(25|50|100|200)\b", re.IGNORECASE)
FOG_LABELS = {"fog", "mist", "smog", "haze", "smoke"}
CONE_LABELS = {"traffic cone", "cone"}

CLEAR, REDUCED, SEVERE, INCONCLUSIVE = "clear", "reduced", "severely_obscured", "inconclusive"


def _quality(labels_resp: dict) -> dict:
    q = (labels_resp.get("ImageProperties") or {}).get("Quality") or {}
    return {"brightness": q.get("Brightness"), "sharpness": q.get("Sharpness"),
            "contrast": q.get("Contrast")}


def _labels(labels_resp: dict) -> list[dict]:
    out = []
    for lab in labels_resp.get("Labels", []):
        out.append({"name": lab.get("Name"), "confidence": round(lab.get("Confidence", 0), 1),
                    "instances": [i.get("BoundingBox") for i in lab.get("Instances", [])
                                  if i.get("BoundingBox")]})
    return out


def _markers(text_resp: dict) -> list[dict]:
    seen: dict[int, dict] = {}
    for det in (text_resp or {}).get("TextDetections", []):
        if det.get("Confidence", 0) < 75:
            continue
        for m in _MARKER_RE.finditer(det.get("DetectedText", "")):
            d = int(m.group(1))
            box = (det.get("Geometry") or {}).get("BoundingBox")
            if d not in seen or det["Confidence"] > seen[d]["confidence"]:
                seen[d] = {"distance_m": d, "text": det.get("DetectedText"),
                           "confidence": round(det["Confidence"], 1), "box": box}
    return sorted(seen.values(), key=lambda x: x["distance_m"])


def classify(labels_resp: dict, text_resp: dict | None = None) -> dict:
    quality = _quality(labels_resp)
    labels = _labels(labels_resp)
    markers = _markers(text_resp or {})
    by_name = {l["name"].lower(): l for l in labels if l.get("name")}

    fog_conf = max((l["confidence"] for n, l in by_name.items() if n in FOG_LABELS), default=0.0)
    fog_hits = [l["name"] for n, l in by_name.items() if n in FOG_LABELS]
    cones = sum(len(l["instances"]) or 1 for n, l in by_name.items() if n in CONE_LABELS)

    b, s, c = (quality.get("brightness"), quality.get("sharpness"), quality.get("contrast"))
    b = 50.0 if b is None else b
    s = 50.0 if s is None else s
    c = 50.0 if c is None else c

    evidence: list[str] = []
    result = {"quality": quality, "labels": labels[:15], "markers": markers,
              "fog_labels": fog_hits, "fog_confidence": fog_conf, "cones": cones,
              "lower_bound_m": None, "method": None}

    # Quality gate — a dark photo cannot prove anything.
    if b < 12:
        return {**result, "visibility_class": INCONCLUSIVE, "confidence": "low",
                "method": "quality_gate",
                "evidence": ["Photo is too dark to judge visibility — retake with more light."],
                "retake": True}

    # 1) Marker ladder (strongest evidence)
    if markers:
        lb = max(m["distance_m"] for m in markers)
        result.update(lower_bound_m=lb, method="marker_ladder")
        evidence.append(f"Furthest readable marker: DR-{lb} → visibility at least {lb} m.")
        missing = [d for d in MARKER_DISTANCES if d > lb]
        if missing:
            evidence.append("Not readable: " + ", ".join(f"DR-{d}" for d in missing) + ".")
        if lb >= 150 and fog_conf < 85:
            cls = CLEAR
        elif lb >= 50:
            cls = REDUCED
        else:
            cls = SEVERE
        if fog_hits:
            evidence.append(f"Scene labels: {', '.join(fog_hits)} ({fog_conf:.0f}% confidence).")
        return {**result, "visibility_class": cls, "confidence": "high",
                "evidence": evidence, "retake": False}

    # Blur gate (only when no markers were readable and no fog signature)
    if s < 6 and fog_conf < 60 and c > 35:
        return {**result, "visibility_class": INCONCLUSIVE, "confidence": "low",
                "method": "quality_gate",
                "evidence": ["Photo is blurry (low sharpness without a fog signature) — hold steady and retake."],
                "retake": True}

    # 2) Scene + image properties (no markers)
    result["method"] = "scene_analysis"
    if fog_hits:
        evidence.append(f"Rekognition labels: {', '.join(fog_hits)} ({fog_conf:.0f}% confidence).")
    evidence.append(f"Image contrast {c:.0f}/100, sharpness {s:.0f}/100, brightness {b:.0f}/100.")

    if fog_conf >= 80 and c < 30:
        cls, conf = SEVERE, "medium"
        evidence.append("Strong fog signature with very low contrast — dense fog likely.")
    elif fog_conf >= 60 or (c < 22 and s < 20):
        cls, conf = REDUCED, "medium" if fog_conf >= 60 else "low"
        evidence.append("Fog/haze signature or washed-out scene — visibility reduced.")
    elif c >= 35 and s >= 20 and fog_conf < 40:
        cls, conf = CLEAR, "medium"
        evidence.append("Crisp, high-contrast scene with no fog labels.")
    else:
        cls, conf = INCONCLUSIVE, "low"
        evidence.append("Signals are mixed — add DR markers or retake from the observation point.")

    if cones:
        evidence.append(f"{cones} traffic cone(s) detected in frame.")
    return {**result, "visibility_class": cls, "confidence": conf,
            "evidence": evidence, "retake": cls == INCONCLUSIVE}
