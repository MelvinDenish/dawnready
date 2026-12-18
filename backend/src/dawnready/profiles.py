"""Activity readiness profiles.

Thresholds are illustrative operating defaults chosen for a decision-support
demo — they are NOT medically validated limits. Organisers see every threshold
that fired in the rule trace.
"""
from __future__ import annotations

from .aqi import CATEGORIES

INTENSITIES = ["low", "moderate", "high"]

PROFILES: dict[str, dict] = {
    "football": {
        "label": "Football", "emoji": "⚽", "default_intensity": "high",
        "vis_delay_m": 300, "vis_stop_m": 100,
        "aqi_delay": "Poor", "aqi_stop": "Very Poor",
        "feels_min_c": 6, "feels_max_c": 34,
        "wind_delay_kmh": 40, "wind_stop_kmh": 60,
        "rain_delay_mm": 2.0, "rain_stop_mm": 8.0,
        "why": "High-intensity play with fast ball movement and collisions — players and referees need clear sight lines.",
        "org_checklist": [
            "Walk the pitch for wet or slippery patches before warm-up",
            "Keep a gentle, longer warm-up in cold air",
            "Brief referees on the reassessment time",
            "Arrange water and a sheltered waiting area",
        ],
    },
    "marathon": {
        "label": "Marathon / 5K run", "emoji": "🏃", "default_intensity": "high",
        "vis_delay_m": 500, "vis_stop_m": 150,
        "aqi_delay": "Moderate", "aqi_stop": "Poor",
        "feels_min_c": 4, "feels_max_c": 32,
        "wind_delay_kmh": 40, "wind_stop_kmh": 60,
        "rain_delay_mm": 3.0, "rain_stop_mm": 10.0,
        "why": "Prolonged heavy breathing outdoors for 30+ minutes along roads shared with traffic.",
        "org_checklist": [
            "Confirm marshals and reflective vests at every road crossing",
            "Check that route signage is visible from 50 m",
            "Position the medical team and water stations",
            "Brief pacers on the reassessment and fallback route",
        ],
    },
    "cycling": {
        "label": "Cycling ride", "emoji": "🚴", "default_intensity": "high",
        "vis_delay_m": 800, "vis_stop_m": 200,
        "aqi_delay": "Poor", "aqi_stop": "Very Poor",
        "feels_min_c": 6, "feels_max_c": 34,
        "wind_delay_kmh": 30, "wind_stop_kmh": 45,
        "rain_delay_mm": 1.0, "rain_stop_mm": 5.0,
        "why": "Riders share roads with vehicles at speed; stopping distance needs long sight lines.",
        "org_checklist": [
            "Require front and rear lights on every bike",
            "Assign lead and sweep riders with radios",
            "Check the route for wet or oily stretches",
            "Brief riders on spacing and hand signals",
        ],
    },
    "trekking": {
        "label": "Hill trek", "emoji": "🥾", "default_intensity": "moderate",
        "vis_delay_m": 200, "vis_stop_m": 50,
        "aqi_delay": "Poor", "aqi_stop": "Severe",
        "feels_min_c": 2, "feels_max_c": 32,
        "wind_delay_kmh": 35, "wind_stop_kmh": 55,
        "rain_delay_mm": 1.0, "rain_stop_mm": 5.0,
        "why": "Groups on unfamiliar trails can lose the path or each other in fog; wet rock is slippery.",
        "org_checklist": [
            "Do a headcount and buddy pairing before starting",
            "Carry a first-aid kit, whistle and charged phones",
            "Confirm the turn-around time with the trek lead",
            "Mark trail junctions for the sweep",
        ],
    },
    "cricket": {
        "label": "Cricket match", "emoji": "🏏", "default_intensity": "moderate",
        "vis_delay_m": 400, "vis_stop_m": 150,
        "aqi_delay": "Poor", "aqi_stop": "Very Poor",
        "feels_min_c": 6, "feels_max_c": 36,
        "wind_delay_kmh": 45, "wind_stop_kmh": 65,
        "rain_delay_mm": 0.5, "rain_stop_mm": 4.0,
        "why": "Batters and fielders must track a hard ball at speed — poor light or fog is a direct injury risk.",
        "org_checklist": [
            "Check the pitch and outfield for dew",
            "Keep a spare ball that is easy to see",
            "Agree the light/visibility policy with both captains",
            "Keep helmets mandatory for close fielders",
        ],
    },
    "school_pt": {
        "label": "School sports day / PT", "emoji": "🏫", "default_intensity": "moderate",
        "vis_delay_m": 200, "vis_stop_m": 80,
        "aqi_delay": "Moderate", "aqi_stop": "Poor",
        "feels_min_c": 8, "feels_max_c": 32,
        "wind_delay_kmh": 35, "wind_stop_kmh": 50,
        "rain_delay_mm": 1.0, "rain_stop_mm": 5.0,
        "why": "Children breathe faster relative to body size and are more vulnerable to polluted air.",
        "org_checklist": [
            "Keep an indoor alternative ready (hall / covered court)",
            "Inform parents about the status link before 6 AM",
            "Identify students with asthma and keep them indoors when air is poor",
            "Assign a teacher to each group for headcounts",
        ],
        "always_sensitive": True,
    },
    "yoga_walk": {
        "label": "Yoga / walkathon", "emoji": "🧘", "default_intensity": "low",
        "vis_delay_m": 100, "vis_stop_m": 30,
        "aqi_delay": "Very Poor", "aqi_stop": "Severe",
        "feels_min_c": 4, "feels_max_c": 34,
        "wind_delay_kmh": 40, "wind_stop_kmh": 60,
        "rain_delay_mm": 1.0, "rain_stop_mm": 6.0,
        "why": "Low-intensity, but a long outdoor session still means extended exposure.",
        "org_checklist": [
            "Keep mats/route away from traffic and smoke sources",
            "Have a covered space ready as a fallback",
            "Brief volunteers on the reassessment time",
        ],
    },
}


def _shift(cat: str, steps: int) -> str:
    """Move an AQI band. Negative steps make the rule stricter (fires at a lower band)."""
    i = CATEGORIES.index(cat) + steps
    i = max(1, min(len(CATEGORIES) - 1, i))  # never fire on "Good"; cap at Severe
    return CATEGORIES[i]


def effective(activity: str, intensity: str | None = None, sensitive: bool = False,
              duration_min: int | None = None) -> dict:
    """Resolve the thresholds that actually apply to one event."""
    if activity not in PROFILES:
        raise ValueError(f"unknown activity: {activity}")
    p = dict(PROFILES[activity])
    intensity = intensity if intensity in INTENSITIES else p["default_intensity"]
    adjustments: list[str] = []

    delta = INTENSITIES.index(intensity) - INTENSITIES.index(p["default_intensity"])
    if delta > 0:
        p["aqi_delay"], p["aqi_stop"] = _shift(p["aqi_delay"], -1), _shift(p["aqi_stop"], -1)
        adjustments.append("higher intensity than usual → AQI limits one band stricter")
    elif delta < 0:
        p["aqi_delay"], p["aqi_stop"] = _shift(p["aqi_delay"], 1), _shift(p["aqi_stop"], 1)
        adjustments.append("lower intensity than usual → AQI limits one band looser")

    sensitive = bool(sensitive or p.get("always_sensitive"))
    if sensitive:
        p["aqi_delay"], p["aqi_stop"] = _shift(p["aqi_delay"], -1), _shift(p["aqi_stop"], -1)
        p["vis_delay_m"] = int(p["vis_delay_m"] * 1.25)
        p["feels_min_c"] += 2
        adjustments.append("sensitive-group mode → stricter AQI, visibility and cold limits")

    if duration_min and duration_min >= 120:
        p["aqi_delay"] = _shift(p["aqi_delay"], -1)
        adjustments.append("long session (≥2 h) → AQI delay limit one band stricter")

    if CATEGORIES.index(p["aqi_delay"]) > CATEGORIES.index(p["aqi_stop"]):
        p["aqi_delay"] = p["aqi_stop"]

    p.update({"activity": activity, "intensity": intensity, "sensitive": sensitive,
              "adjustments": adjustments})
    return p


def catalog() -> list[dict]:
    return [{"id": k, "label": v["label"], "emoji": v["emoji"],
             "default_intensity": v["default_intensity"], "why": v["why"],
             "vis_delay_m": v["vis_delay_m"], "vis_stop_m": v["vis_stop_m"],
             "aqi_delay": v["aqi_delay"], "aqi_stop": v["aqi_stop"]}
            for k, v in PROFILES.items()]
