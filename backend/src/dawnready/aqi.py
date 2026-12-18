"""India National AQI (CPCB) sub-index computation for particulate matter.

Breakpoints follow the CPCB National Air Quality Index (2014). The official AQI
uses 24-hour averages; DawnReady applies the same breakpoints to modelled hourly
values as an *estimate* and labels it as such everywhere it is shown.
"""
from __future__ import annotations

CATEGORIES = ["Good", "Satisfactory", "Moderate", "Poor", "Very Poor", "Severe"]

CATEGORY_COLORS = {
    "Good": "#009865",
    "Satisfactory": "#a3c853",
    "Moderate": "#fff833",
    "Poor": "#f29c33",
    "Very Poor": "#e93f33",
    "Severe": "#af2d24",
}

# (C_low, C_high, I_low, I_high), concentrations in µg/m³
_PM25 = [(0, 30, 0, 50), (30, 60, 50, 100), (60, 90, 100, 200),
         (90, 120, 200, 300), (120, 250, 300, 400), (250, 380, 400, 500)]
_PM10 = [(0, 50, 0, 50), (50, 100, 50, 100), (100, 250, 100, 200),
         (250, 350, 200, 300), (350, 430, 300, 400), (430, 510, 400, 500)]

LABEL = ("Estimated NAQI from modelled PM2.5/PM10 (CAMS via Open-Meteo), "
         "using CPCB breakpoints on hourly values — not an official 24-h station AQI.")


def _sub_index(c: float | None, table) -> int | None:
    if c is None:
        return None
    c = max(0.0, float(c))
    for c_lo, c_hi, i_lo, i_hi in table:
        if c <= c_hi:
            return round(i_lo + (i_hi - i_lo) * (c - c_lo) / (c_hi - c_lo))
    return 500


def pm25_index(c: float | None) -> int | None:
    return _sub_index(c, _PM25)


def pm10_index(c: float | None) -> int | None:
    return _sub_index(c, _PM10)


def category(aqi: int | None) -> str | None:
    if aqi is None:
        return None
    for upper, name in ((50, "Good"), (100, "Satisfactory"), (200, "Moderate"),
                        (300, "Poor"), (400, "Very Poor")):
        if aqi <= upper:
            return name
    return "Severe"


def category_index(name: str | None) -> int | None:
    return CATEGORIES.index(name) if name in CATEGORIES else None


def compute(pm25: float | None, pm10: float | None) -> dict:
    """Return the overall NAQI estimate, category and dominant pollutant."""
    s25, s10 = pm25_index(pm25), pm10_index(pm10)
    if s25 is None and s10 is None:
        return {"aqi": None, "category": None, "dominant": None,
                "sub_indices": {"pm25": None, "pm10": None}, "label": LABEL}
    if s10 is None or (s25 is not None and s25 >= s10):
        aqi, dom = s25, "PM2.5"
    else:
        aqi, dom = s10, "PM10"
    cat = category(aqi)
    return {"aqi": aqi, "category": cat, "color": CATEGORY_COLORS[cat],
            "dominant": dom, "sub_indices": {"pm25": s25, "pm10": s10}, "label": LABEL}
