import pytest

from dawnready import aqi, profiles, rules, vision


# ---------------- AQI ----------------
@pytest.mark.parametrize("pm25,expected_cat", [
    (10, "Good"), (45, "Satisfactory"), (75, "Moderate"), (100, "Poor"),
    (200, "Very Poor"), (300, "Severe"),
])
def test_pm25_categories(pm25, expected_cat):
    assert aqi.compute(pm25, None)["category"] == expected_cat


def test_breakpoint_edges():
    assert aqi.pm25_index(30) == 50
    assert aqi.pm25_index(60) == 100
    assert aqi.pm10_index(100) == 100
    assert aqi.pm10_index(250) == 200
    assert aqi.pm25_index(1000) == 500


def test_dominant_pollutant():
    r = aqi.compute(20, 300)  # PM10 dominates
    assert r["dominant"] == "PM10" and r["category"] == "Poor"


def test_missing_both():
    assert aqi.compute(None, None)["aqi"] is None


# ---------------- Profiles ----------------
def test_sensitive_is_stricter():
    base = profiles.effective("football")
    sens = profiles.effective("football", sensitive=True)
    assert aqi.CATEGORIES.index(sens["aqi_stop"]) < aqi.CATEGORIES.index(base["aqi_stop"])
    assert sens["vis_delay_m"] > base["vis_delay_m"]


def test_school_always_sensitive():
    assert profiles.effective("school_pt")["sensitive"] is True


def test_unknown_activity():
    with pytest.raises(ValueError):
        profiles.effective("quidditch")


# ---------------- Rules ----------------
def env(**kw):
    base = {"ok": True, "age_min": 5, "temp_c": 18, "feels_c": 18, "rh": 70, "dew_point_c": 10,
            "wind_kmh": 5, "gust_kmh": 10, "precip_mm": 0, "visibility_m": 8000,
            "pm25": 20, "pm10": 30}
    base.update(kw)
    base["aqi"] = aqi.compute(base["pm25"], base["pm10"])
    return base


FB = profiles.effective("football")


def test_green_when_clear():
    r = rules.evaluate(FB, env())
    assert r["decision"] == "GREEN" and r["score"] >= 70
    assert r["groundStatus"] == "forecast_only" and r["confidence"] == "medium"


def test_missing_env_reassess_never_green():
    r = rules.evaluate(FB, None)
    assert r["decision"] == "REASSESS" and r["score"] is None
    r = rules.evaluate(FB, {"ok": False, "error": "timeout"})
    assert r["decision"] == "REASSESS"


def test_stale_env_reassess():
    assert rules.evaluate(FB, env(age_min=400))["decision"] == "REASSESS"


def test_missing_aq_reassess():
    e = env()
    e["pm25"] = e["pm10"] = None
    e["aqi"] = aqi.compute(None, None)
    assert rules.evaluate(FB, e)["decision"] == "REASSESS"


def test_missing_visibility_without_ground_reassess():
    assert rules.evaluate(FB, env(visibility_m=None))["decision"] == "REASSESS"


def test_missing_visibility_with_trusted_ground_ok():
    g = {"visibility_class": "clear", "trusted": True, "age_min": 5, "lower_bound_m": 200}
    assert rules.evaluate(FB, env(visibility_m=None), g)["decision"] == "GREEN"


def test_air_delay_and_stop():
    assert rules.evaluate(FB, env(pm25=100))["decision"] == "DELAY"     # Poor
    assert rules.evaluate(FB, env(pm25=200))["decision"] == "STOP"      # Very Poor


def test_forecast_visibility_thresholds():
    assert rules.evaluate(FB, env(visibility_m=250))["decision"] == "DELAY"
    assert rules.evaluate(FB, env(visibility_m=60))["decision"] == "STOP"


def test_fog_likely_leans_conservative():
    r = rules.evaluate(FB, env(temp_c=10, dew_point_c=9.6, rh=97, wind_kmh=3))
    assert r["decision"] == "DELAY" and r["fogLikely"] is True


def test_trusted_ground_severe_stops_and_flags_discrepancy():
    g = {"visibility_class": "severely_obscured", "trusted": True, "age_min": 3, "lower_bound_m": 25}
    r = rules.evaluate(FB, env(visibility_m=5000), g)
    assert r["decision"] == "STOP" and r["confidence"] == "high"
    assert r["discrepancy"]["forecast_class"] == "clear"


def test_unverified_photo_only_adds_caution():
    severe = {"visibility_class": "severely_obscured", "trusted": False, "age_min": 3}
    assert rules.evaluate(FB, env(), severe)["decision"] == "DELAY"   # capped at DELAY
    clear = {"visibility_class": "clear", "trusted": False, "age_min": 3}
    # unverified "clear" cannot overrule a bad forecast
    assert rules.evaluate(FB, env(visibility_m=60), clear)["decision"] == "STOP"


def test_trusted_clear_ground_overrides_forecast_fog():
    g = {"visibility_class": "clear", "trusted": True, "age_min": 3, "lower_bound_m": 200}
    assert rules.evaluate(FB, env(visibility_m=60), g)["decision"] == "GREEN"


def test_stale_ground_ignored():
    g = {"visibility_class": "severely_obscured", "trusted": True, "age_min": 120}
    assert rules.evaluate(FB, env(), g)["decision"] == "GREEN"


def test_inconclusive_photo_never_green_evidence():
    g = {"visibility_class": "inconclusive", "trusted": True, "age_min": 3}
    r = rules.evaluate(FB, env(visibility_m=60), g)
    assert r["decision"] == "STOP"  # falls back to forecast, photo ignored


def test_crowd_adds_delay():
    r = rules.evaluate(FB, env(), crowd={"worsening": 3.5})
    assert r["decision"] == "DELAY"
    assert any(t["ruleId"] == "CRD-WORSENING" for t in r["ruleTrace"])


def test_rain_and_wind():
    assert rules.evaluate(FB, env(precip_mm=10))["decision"] == "STOP"
    assert rules.evaluate(FB, env(gust_kmh=45))["decision"] == "DELAY"


def test_score_bands_match_decision():
    for e, d in ((env(), "GREEN"), (env(pm25=100), "DELAY"), (env(pm25=200), "STOP")):
        r = rules.evaluate(FB, e)
        lo, hi = rules._BANDS[d]
        assert r["decision"] == d and lo <= r["score"] <= hi


# ---------------- Vision ----------------
def labels(fog=0, b=60, s=40, c=50, cone=False):
    labs = []
    if fog:
        labs.append({"Name": "Fog", "Confidence": fog, "Instances": []})
    if cone:
        labs.append({"Name": "Traffic Cone", "Confidence": 95, "Instances": [{"BoundingBox": {}}]})
    return {"Labels": labs, "ImageProperties": {"Quality": {"Brightness": b, "Sharpness": s, "Contrast": c}}}


def text(*words):
    return {"TextDetections": [{"DetectedText": w, "Confidence": 95, "Type": "LINE",
                                "Geometry": {"BoundingBox": {}}} for w in words]}


def test_vision_dark_inconclusive():
    assert vision.classify(labels(b=5))["visibility_class"] == "inconclusive"


def test_vision_marker_ladder():
    r = vision.classify(labels(fog=90, c=15), text("DR-25"))
    assert r["visibility_class"] == "severely_obscured" and r["lower_bound_m"] == 25
    assert r["confidence"] == "high"
    r = vision.classify(labels(), text("DR-25", "DR 50", "DR-100", "DR-200"))
    assert r["visibility_class"] == "clear" and r["lower_bound_m"] == 200
    assert vision.classify(labels(), text("DR-50"))["visibility_class"] == "reduced"


def test_vision_scene_only():
    assert vision.classify(labels(fog=92, c=18, s=10))["visibility_class"] == "severely_obscured"
    assert vision.classify(labels(fog=70, c=40))["visibility_class"] == "reduced"
    assert vision.classify(labels(c=55, s=45))["visibility_class"] == "clear"


def test_vision_blur_inconclusive():
    assert vision.classify(labels(s=3, c=50))["visibility_class"] == "inconclusive"


def test_indoor_venue_ignores_fog_but_not_air():
    assert rules.evaluate(FB, env(visibility_m=60), indoor=True)["decision"] == "GREEN"
    assert rules.evaluate(FB, env(visibility_m=60, pm25=200), indoor=True)["decision"] == "STOP"


def test_scores_discriminate_within_band():
    a = rules.evaluate(FB, env(pm25=95))["score"]
    b = rules.evaluate(FB, env(pm25=115))["score"]
    assert a > b and 35 <= b <= 69


def test_hazy_but_markers_meet_activity_need():
    walk = profiles.effective("yoga_walk")
    g = {"visibility_class": "reduced", "trusted": True, "age_min": 3, "lower_bound_m": 100}
    assert rules.evaluate(walk, env(), g)["decision"] == "GREEN"
    assert rules.evaluate(FB, env(), g)["decision"] == "DELAY"   # football needs 300 m


def test_announcement_canonicalised_and_contradictions_caught():
    from dawnready import announce, advisory
    t = announce.canonicalise("✅ GREEN: Smoke Test is OFF due to air", "STOP")
    assert t.startswith("⛔ ") and "GREEN" not in t
    assert announce.contradicts("⛔ The match is on HOLD", "STOP")
    assert not announce.contradicts("⛔ The match will not start", "STOP")
    ok = {"decision": "STOP", "summary": "Do not start.", "reasons": ["x"], "organizerChecklist": ["a", "b", "c"],
          "participantChecklist": ["a", "b"], "sensitiveNote": "n"}
    assert advisory.validate(ok, "STOP") == []
    assert advisory.validate({**ok, "summary": "Status GREEN, go ahead"}, "STOP")
    assert advisory.validate({**ok, "decision": "GREEN"}, "STOP")
    assert advisory.validate({**ok, "participantChecklist": ["Wear a mask and it is safe", "b"]}, "STOP")


def test_copilot_polish_guard():
    from dawnready.copilot import polish_ok
    draft = "8 AM would be worse, a Stop rather than a Hold. If you can move, 5 AM is your best bet today (Hold)."
    assert polish_ok(draft, "Starting at 8 AM would make things worse: it becomes a Stop instead of a Hold. 5 AM is your best bet (Hold).")
    assert not polish_ok(draft, "8 AM would be worse. Go at 5 AM.")                 # invented decision word
    assert not polish_ok(draft, "Try 7 AM instead, it is a Hold.")                    # invented time
    assert not polish_ok(draft, "5 AM is a Hold and totally safe for everyone.")      # safety claim


def test_copilot_grounded_checker():
    from dawnready.copilot import grounded_errors
    slots = [{"time": "2026-12-20T05:00:00+05:30", "decision": "DELAY"}, {"time": "2026-12-20T08:00:00+05:30", "decision": "STOP"}]
    ctx = {"_grid": [{"venue": {"name": "A"}, "slots": slots}], "now": {"decision": "Stop"},
           "byHourAtMainVenue": [{"time": "5 AM", "decision": "Hold"}, {"time": "8 AM", "decision": "Stop"}]}
    assert grounded_errors("Starting at 5 AM would be a Hold. At 8 AM it's a Stop.", ctx) == []
    assert grounded_errors("Go at 5 AM.", ctx)                          # wrong status for that time
    assert grounded_errors("You could start at 9 AM instead.", ctx)     # time not in the data
    assert grounded_errors("It is safe to play if everyone wears a mask.", ctx)
    assert grounded_errors("Everything is Go today.", ctx)              # Go appears nowhere in the context
    assert grounded_errors("Tell people to meet by the gate at 5 AM so nobody has to stop and ask.", ctx) == []  # verbs, not statuses
    assert grounded_errors("Hold. Tell players to wait.", ctx)                 # bare status that isn't the current one


def test_copilot_rejects_go_ahead_and_fake_features():
    from dawnready.copilot import grounded_errors
    ctx = {"_grid": [], "now": {"decision": "Hold"}}
    assert grounded_errors("No wind or rain. You can proceed with the event as planned.", ctx)
    assert grounded_errors("Check the DawnReady weather tab for updates.", ctx)
    assert grounded_errors("**Hold.** Tell players to wait.", ctx)
    assert grounded_errors("Don't proceed yet; tell players to wait for the next check.", ctx) == []
    assert grounded_errors("Use the Start window tab to compare times.", ctx) == []
