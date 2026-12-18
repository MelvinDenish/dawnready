"""Deterministic, traceable readiness rules engine.

Decision precedence: REASSESS (data failure) > STOP > DELAY > GREEN.
GREEN means "no configured critical risk detected" — never a safety guarantee.
Bedrock never decides; it only explains the output of this module.
"""
from __future__ import annotations

from .aqi import CATEGORIES, category_index

GREEN, DELAY, STOP, REASSESS = "GREEN", "DELAY", "STOP", "REASSESS"
_RANK = {GREEN: 0, DELAY: 1, STOP: 2, REASSESS: 3}
_BANDS = {GREEN: (70, 100), DELAY: (35, 69), STOP: (0, 34)}

MAX_ENV_AGE_MIN = 180
MAX_GROUND_AGE_MIN = 45

HEADLINES = {
    GREEN: "No configured critical risk detected — proceed with routine precautions.",
    DELAY: "Hold the start and reassess — one or more conditions are concerning.",
    STOP: "Do not start under current conditions — postpone, relocate or cancel.",
    REASSESS: "Conditions cannot be verified right now — treat as not ready and recheck.",
}


def _vis_class(vis_m: float | None, p: dict) -> str | None:
    if vis_m is None:
        return None
    if vis_m < p["vis_stop_m"]:
        return "severely_obscured"
    if vis_m < p["vis_delay_m"]:
        return "reduced"
    return "clear"


def fog_likely(env: dict) -> bool:
    t, d, rh, w = env.get("temp_c"), env.get("dew_point_c"), env.get("rh"), env.get("wind_kmh")
    if None in (t, d, rh):
        return False
    return (t - d) <= 1.0 and rh >= 95 and (w is None or w < 10)


class _Trace:
    def __init__(self):
        self.items: list[dict] = []

    def add(self, rule_id, dimension, effect, message, observed=None, threshold=None):
        self.items.append({"ruleId": rule_id, "dimension": dimension, "effect": effect,
                           "message": message, "observed": observed, "threshold": threshold})

    def fired(self):
        return [i for i in self.items if i["effect"] in (DELAY, STOP, REASSESS)]


def evaluate(p: dict, env: dict | None, ground: dict | None = None,
             crowd: dict | None = None, indoor: bool = False) -> dict:
    """Evaluate readiness.

    p      — effective profile from profiles.effective()
    env    — environment snapshot from envdata.snapshot()
    ground — latest observation: {visibility_class, confidence, lower_bound_m,
             trusted: bool, age_min, markers}
    crowd  — decayed crowd-report aggregate: {worsening, improving, rain, slippery, smoke}
    """
    tr = _Trace()
    penalties = {"air": 0, "visibility": 0, "weather": 0, "crowd": 0, "data": 0}
    env = env or {}
    crowd = crowd or {}

    # ---- Data confidence -------------------------------------------------
    if not env or not env.get("ok"):
        tr.add("DATA-ENV-MISSING", "data", REASSESS,
               "Environmental data unavailable — missing data is never treated as safe.",
               observed=env.get("error") if env else "no data")
    else:
        age = env.get("age_min")
        if age is not None and age > MAX_ENV_AGE_MIN:
            tr.add("DATA-ENV-STALE", "data", REASSESS,
                   f"Environmental data is {age:.0f} min old.", observed=age, threshold=MAX_ENV_AGE_MIN)
        if env.get("pm25") is None and env.get("pm10") is None:
            tr.add("DATA-AQ-MISSING", "data", REASSESS, "Air-quality readings unavailable.")

    # ---- Ground observation ---------------------------------------------
    g = ground if ground and (ground.get("age_min") or 0) <= MAX_GROUND_AGE_MIN else None
    g_cls = g.get("visibility_class") if g else None
    g_trusted = bool(g and g.get("trusted"))
    if g and g_cls == "inconclusive":
        tr.add("GRD-INCONCLUSIVE", "visibility", "INFO",
               "Latest ground photo was inconclusive (dark/blurry) — not used as evidence.")
    usable_ground = g if g and g_cls in ("clear", "reduced", "severely_obscured") else None

    vis_m = env.get("visibility_m") if env else None
    fc_cls = _vis_class(vis_m, p)
    trusted_clear = bool(usable_ground and g_trusted and g_cls == "clear")

    if usable_ground:
        lb = usable_ground.get("lower_bound_m")
        src = "Verified ground photo" if g_trusted else "Participant photo (unverified)"
        if g_cls == "severely_obscured":
            eff = STOP if g_trusted else DELAY
            tr.add("GRD-SEVERE", "visibility", eff,
                   f"{src}: severely reduced visibility at the venue"
                   + (f" (only DR-{lb} readable)" if lb else "") + ".",
                   observed=g_cls, threshold=f"stop < {p['vis_stop_m']} m")
            penalties["visibility"] = 45
        elif g_cls == "reduced" and g_trusted and lb is not None and lb >= p["vis_delay_m"]:
            tr.add("GRD-MARKER-OK", "visibility", "PASS",
                   f"{src}: hazy, but markers readable to {lb} m — enough for {p['label'].lower()} "
                   f"(needs {p['vis_delay_m']} m).", observed=lb, threshold=p["vis_delay_m"])
            penalties["visibility"] = 10
        elif g_cls == "reduced":
            if g_trusted and lb is not None and lb < p["vis_stop_m"]:
                tr.add("GRD-MARKER-STOP", "visibility", STOP,
                       f"{src}: furthest readable marker DR-{lb} is below the {p['vis_stop_m']} m stop limit.",
                       observed=lb, threshold=p["vis_stop_m"])
                penalties["visibility"] = 45
            else:
                tr.add("GRD-REDUCED", "visibility", DELAY,
                       f"{src}: reduced visibility at the venue"
                       + (f" (furthest readable marker DR-{lb})" if lb else "") + ".",
                       observed=g_cls, threshold=f"delay < {p['vis_delay_m']} m")
                penalties["visibility"] = 25
        elif g_cls == "clear":
            if g_trusted and lb is not None and lb < 200 and lb < p["vis_delay_m"]:
                tr.add("GRD-MARKER-DELAY", "visibility", DELAY,
                       f"{src}: markers readable to {lb} m, below this activity's {p['vis_delay_m']} m need.",
                       observed=lb, threshold=p["vis_delay_m"])
                penalties["visibility"] = 20
            else:
                tr.add("GRD-CLEAR", "visibility", "PASS",
                       f"{src}: venue looks clear" + (f" (DR-{lb} readable)" if lb else "") + ".",
                       observed=g_cls)

    # Forecast visibility — ground evidence (trusted clear) wins over the model.
    if indoor:
        tr.add("VIS-INDOOR", "visibility", "PASS", "Indoor / covered venue — fog visibility and rain rules do not apply.")
    elif not trusted_clear and not (usable_ground and g_trusted):
        if env.get("ok") and vis_m is None:
            tr.add("DATA-VIS-MISSING", "data", REASSESS,
                   "No visibility reading and no ground photo — visibility is unverified.")
        elif vis_m is not None:
            if fc_cls == "severely_obscured":
                tr.add("VIS-FC-STOP", "visibility", STOP,
                       f"Forecast visibility {vis_m:.0f} m is below the {p['vis_stop_m']} m stop limit.",
                       observed=round(vis_m), threshold=p["vis_stop_m"])
                penalties["visibility"] = max(penalties["visibility"], 45)
            elif fc_cls == "reduced":
                tr.add("VIS-FC-DELAY", "visibility", DELAY,
                       f"Forecast visibility {vis_m:.0f} m is below the {p['vis_delay_m']} m needed for {p['label'].lower()}.",
                       observed=round(vis_m), threshold=p["vis_delay_m"])
                penalties["visibility"] = max(penalties["visibility"], 25)
            else:
                penalties["visibility"] = max(penalties["visibility"],
                                              round(max(0.0, 1 - vis_m / (4 * p["vis_delay_m"])) * 12))
                tr.add("VIS-FC-OK", "visibility", "PASS",
                       f"Forecast visibility {vis_m/1000:.1f} km.", observed=round(vis_m),
                       threshold=p["vis_delay_m"])
            if fog_likely(env):
                tr.add("VIS-FOG-LIKELY", "visibility", DELAY,
                       "Air is saturated (dew point ≈ temperature, RH ≥ 95%, light wind) — fog likely; verify on the ground.",
                       observed={"spread_c": round(env["temp_c"] - env["dew_point_c"], 1), "rh": env.get("rh")},
                       threshold="spread ≤ 1 °C & RH ≥ 95%")
                penalties["visibility"] = max(penalties["visibility"], 15)

    discrepancy = None
    if usable_ground and fc_cls and fc_cls != g_cls:
        discrepancy = {"forecast_class": fc_cls, "ground_class": g_cls,
                       "forecast_visibility_m": round(vis_m) if vis_m is not None else None,
                       "ground_lower_bound_m": usable_ground.get("lower_bound_m"),
                       "message": f"Forecast says {fc_cls.replace('_', ' ')}, ground shows {g_cls.replace('_', ' ')}."}

    # ---- Air quality ------------------------------------------------------
    aq = env.get("aqi") or {}
    cat = aq.get("category")
    ci = category_index(cat)
    if ci is not None:
        penalties["air"] = min(60, round((aq.get("aqi") or 0) * 0.15))
        si, di = CATEGORIES.index(p["aqi_stop"]), CATEGORIES.index(p["aqi_delay"])
        obs = {"aqi": aq.get("aqi"), "category": cat, "pm25": env.get("pm25"), "pm10": env.get("pm10")}
        if ci >= si:
            tr.add("AIR-STOP", "air", STOP,
                   f"Air quality is {cat} (est. AQI {aq.get('aqi')}, {aq.get('dominant')}) — at or above the "
                   f"{p['aqi_stop']} stop limit for {p['intensity']}-intensity {p['label'].lower()}.",
                   observed=obs, threshold=p["aqi_stop"])
        elif ci >= di:
            tr.add("AIR-DELAY", "air", DELAY,
                   f"Air quality is {cat} (est. AQI {aq.get('aqi')}, {aq.get('dominant')}) — at or above the "
                   f"{p['aqi_delay']} delay limit.", observed=obs, threshold=p["aqi_delay"])
        else:
            tr.add("AIR-OK", "air", "PASS", f"Air quality {cat} (est. AQI {aq.get('aqi')}).",
                   observed=obs, threshold=p["aqi_delay"])

    # ---- Weather / thermal ------------------------------------------------
    feels, rain = env.get("feels_c"), env.get("precip_mm")
    wind = max(v for v in (env.get("wind_kmh"), env.get("gust_kmh"), 0) if v is not None)
    if feels is not None:
        if feels < p["feels_min_c"]:
            tr.add("THM-COLD", "weather", DELAY,
                   f"Feels like {feels:.0f} °C — below the {p['feels_min_c']} °C comfort floor; allow sun-up warming.",
                   observed=feels, threshold=p["feels_min_c"])
            penalties["weather"] += 10
        elif feels > p["feels_max_c"]:
            tr.add("THM-HOT", "weather", DELAY, f"Feels like {feels:.0f} °C — heat stress risk.",
                   observed=feels, threshold=p["feels_max_c"])
            penalties["weather"] += 10
    if indoor:
        rain, wind = None, 0
    if rain is not None:
        if rain >= p["rain_stop_mm"]:
            tr.add("WX-RAIN-STOP", "weather", STOP, f"Heavy rain expected ({rain:.1f} mm/h).",
                   observed=rain, threshold=p["rain_stop_mm"])
            penalties["weather"] += 30
        elif rain >= p["rain_delay_mm"]:
            tr.add("WX-RAIN-DELAY", "weather", DELAY,
                   f"Rain expected ({rain:.1f} mm/h) — surfaces may be slippery.", observed=rain,
                   threshold=p["rain_delay_mm"])
            penalties["weather"] += 15
    if wind >= p["wind_stop_kmh"]:
        tr.add("WX-WIND-STOP", "weather", STOP, f"Wind gusts up to {wind:.0f} km/h.",
               observed=wind, threshold=p["wind_stop_kmh"])
        penalties["weather"] += 30
    elif wind >= p["wind_delay_kmh"]:
        tr.add("WX-WIND-DELAY", "weather", DELAY, f"Strong wind/gusts ({wind:.0f} km/h).",
               observed=wind, threshold=p["wind_delay_kmh"])
        penalties["weather"] += 10

    # ---- Crowd signals (supplementary; can only add caution) --------------
    for key, rid, thr, msg in (
        ("worsening", "CRD-WORSENING", 3.0, "Several people at the venue report visibility worsening."),
        ("smoke", "CRD-SMOKE", 2.0, "People at the venue report smoke / burning nearby."),
        ("slippery", "CRD-SLIPPERY", 2.0, "People at the venue report a slippery surface."),
        ("rain", "CRD-RAIN", 3.0, "People at the venue report rain has started."),
    ):
        v = float(crowd.get(key) or 0)
        if v >= thr:
            tr.add(rid, "crowd", DELAY, msg + " Ask for a fresh GroundCheck photo.",
                   observed=round(v, 1), threshold=thr)
            penalties["crowd"] += 6

    # ---- Decide -----------------------------------------------------------
    fired = tr.fired()
    decision = GREEN
    for f in fired:
        if _RANK[f["effect"]] > _RANK[decision]:
            decision = f["effect"]

    if decision == REASSESS:
        confidence = "low"
    elif usable_ground and g_trusted:
        confidence = "high"
    else:
        confidence = "medium"
    ground_status = ("verified" if usable_ground and g_trusted
                     else "unverified" if usable_ground else "forecast_only")
    if ground_status == "forecast_only":
        penalties["data"] = 5

    score = None
    if decision != REASSESS:
        raw = max(0, 100 - sum(penalties.values()))
        lo, hi = _BANDS[decision]
        score = round(lo + (hi - lo) * raw / 100)  # position within the decision's band

    dims = {k: max(0, 100 - v * 2) for k, v in penalties.items()}
    reasons = [f["message"] for f in fired]
    if not reasons:
        reasons = ["No configured critical risk detected for this activity profile."]

    return {
        "decision": decision,
        "headline": HEADLINES[decision],
        "score": score,
        "confidence": confidence,
        "groundStatus": ground_status,
        "discrepancy": discrepancy,
        "fogLikely": fog_likely(env) if env.get("ok") else None,
        "reasons": reasons,
        "ruleTrace": tr.items,
        "dimensions": dims,
        "thresholds": {k: p[k] for k in ("vis_delay_m", "vis_stop_m", "aqi_delay", "aqi_stop",
                                          "feels_min_c", "rain_delay_mm", "wind_delay_kmh")},
        "adjustments": p.get("adjustments", []),
        "nextCheckMinutes": {GREEN: None, DELAY: 30, STOP: 45, REASSESS: 20}[decision],
    }
