"""Environmental data collection from Open-Meteo (no API key required).

Weather: https://api.open-meteo.com/v1/forecast
Air quality (CAMS): https://air-quality-api.open-meteo.com/v1/air-quality
Every snapshot carries provenance: source, grid-cell distance and fetch time.
"""
from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from . import aqi
from .util import IST, now_ist, parse_iso

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
AQ_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WX_VARS = ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "apparent_temperature",
           "precipitation", "weather_code", "visibility", "wind_speed_10m", "wind_gusts_10m",
           "cloud_cover"]
AQ_VARS = ["pm2_5", "pm10", "us_aqi"]
TIMEOUT_S = 8


def _get(url: str, params: dict, retries: int = 1) -> dict:
    q = urllib.parse.urlencode(params, safe=",")
    last = None
    for _ in range(retries + 1):
        try:
            req = urllib.request.Request(f"{url}?{q}", headers={"User-Agent": "DawnReady/1.0"})
            with urllib.request.urlopen(req, timeout=TIMEOUT_S) as r:
                return json.loads(r.read().decode())
        except Exception as e:  # noqa: BLE001 — surfaced as data-confidence failure
            last = e
    raise RuntimeError(f"{url.split('/')[2]} unavailable: {last}")


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def fetch(lat: float, lon: float, days: int = 7) -> dict:
    """Fetch hourly weather + air-quality series for a venue (parallel)."""
    common = {"latitude": round(lat, 4), "longitude": round(lon, 4), "timezone": "Asia/Kolkata",
              "forecast_days": days, "past_days": 1}
    with ThreadPoolExecutor(max_workers=2) as ex:
        fw = ex.submit(_get, FORECAST_URL, {**common, "hourly": ",".join(WX_VARS)})
        fa = ex.submit(_get, AQ_URL, {**common, "hourly": ",".join(AQ_VARS)})
        errors, wx, aq = [], None, None
        try:
            wx = fw.result()
        except Exception as e:  # noqa: BLE001
            errors.append(str(e))
        try:
            aq = fa.result()
        except Exception as e:  # noqa: BLE001
            errors.append(str(e))
    return {"lat": lat, "lon": lon, "fetched_at": now_ist().isoformat(), "wx": wx, "aq": aq,
            "errors": errors}


def _series_index(times: list[str], target: datetime) -> int | None:
    if not times:
        return None
    best, best_d = None, None
    for i, t in enumerate(times):
        d = abs((datetime.fromisoformat(t).replace(tzinfo=IST) - target).total_seconds())
        if best_d is None or d < best_d:
            best, best_d = i, d
    return best if best_d is not None and best_d <= 3600 else None


def _val(block: dict | None, var: str, i: int | None):
    if not block or i is None:
        return None
    arr = (block.get("hourly") or {}).get(var) or []
    return arr[i] if i < len(arr) else None


def _avg_prev(block, var, i, hours=24):
    if not block or i is None:
        return None
    arr = (block.get("hourly") or {}).get(var) or []
    vals = [v for v in arr[max(0, i - hours + 1): i + 1] if v is not None]
    return round(sum(vals) / len(vals), 1) if vals else None


def snapshot(raw: dict, target: datetime, now: datetime | None = None) -> dict:
    """Pick the hour nearest `target` and normalise into a readiness snapshot."""
    now = now or now_ist()
    wx, aq = raw.get("wx"), raw.get("aq")
    fetched = parse_iso(raw["fetched_at"])
    sources = []
    if wx:
        sources.append({"name": "Open-Meteo Forecast", "model": "best_match (ECMWF/GFS/ICON blend)",
                        "gridDistanceKm": round(haversine_km(raw["lat"], raw["lon"], wx["latitude"], wx["longitude"]), 1),
                        "observedAt": raw["fetched_at"]})
    if aq:
        sources.append({"name": "Open-Meteo Air Quality", "model": "CAMS global/regional",
                        "gridDistanceKm": round(haversine_km(raw["lat"], raw["lon"], aq["latitude"], aq["longitude"]), 1),
                        "observedAt": raw["fetched_at"]})

    iw = _series_index((wx or {}).get("hourly", {}).get("time", []), target) if wx else None
    ia = _series_index((aq or {}).get("hourly", {}).get("time", []), target) if aq else None

    pm25, pm10 = _val(aq, "pm2_5", ia), _val(aq, "pm10", ia)
    snap = {
        "ok": wx is not None and iw is not None,
        "error": "; ".join(raw.get("errors") or []) or (None if iw is not None else "target time outside forecast horizon"),
        "target": target.isoformat(),
        "hour": (wx or {}).get("hourly", {}).get("time", [None])[iw] if iw is not None else None,
        "fetched_at": raw["fetched_at"],
        "age_min": round((now - fetched).total_seconds() / 60, 1),
        "temp_c": _val(wx, "temperature_2m", iw),
        "feels_c": _val(wx, "apparent_temperature", iw),
        "rh": _val(wx, "relative_humidity_2m", iw),
        "dew_point_c": _val(wx, "dew_point_2m", iw),
        "wind_kmh": _val(wx, "wind_speed_10m", iw),
        "gust_kmh": _val(wx, "wind_gusts_10m", iw),
        "precip_mm": _val(wx, "precipitation", iw),
        "weather_code": _val(wx, "weather_code", iw),
        "cloud_cover": _val(wx, "cloud_cover", iw),
        "visibility_m": _val(wx, "visibility", iw),
        "pm25": pm25, "pm10": pm10,
        "pm25_24h": _avg_prev(aq, "pm2_5", ia), "pm10_24h": _avg_prev(aq, "pm10", ia),
        "us_aqi": _val(aq, "us_aqi", ia),
        "aqi": aqi.compute(pm25, pm10),
        "sources": sources,
    }
    if aq is None:
        snap["aq_error"] = "air-quality source unavailable"
    return snap


def series(raw: dict, start: datetime, end: datetime) -> list[dict]:
    """Hourly snapshots between start and end (inclusive) — used by the Dawn Window planner."""
    out, t = [], start.replace(minute=0, second=0, microsecond=0)
    while t <= end:
        out.append(snapshot(raw, t))
        t += timedelta(hours=1)
    return out
