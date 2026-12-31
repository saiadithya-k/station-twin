import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="module")
def api():
    from stationtwin.dashboard.server import app

    return TestClient(app)


def test_late_platform_change_demo_from_start_to_end(api):
    s = api.post("/api/start", json=dict(scenario="platform_change", seed=70058)).json()
    assert s["scenario"] == "platform_change" and s["minute"] == 30
    approved = 0
    while not s["done"]:
        s = api.post("/api/step", json=dict(minutes=1)).json()
        if s["pending"]:
            p = s["pending"]
            assert p["explanation"]["text"] and p["options"]
            r = api.post("/api/approve", json=dict(action=p["action"])).json()
            assert r["ok"], r
            approved += 1
            s = r["state"]
    assert approved > 0
    assert s["with_actions"]["danger_person_min"] < s["without_actions"]["danger_person_min"]


def test_reject_leaves_station_unchanged_and_snoozes(api):
    s = api.post("/api/start", json=dict(scenario="platform_change", seed=70058)).json()
    while not s["pending"]:
        s = api.post("/api/step", json=dict(minutes=1)).json()
    a, c = s["pending"]["action"], s["controls"]
    s = api.post("/api/reject", json={}).json()
    assert s["pending"] is None and s["controls"] == c
    s = api.post("/api/step", json=dict(minutes=1)).json()
    assert not s["pending"] or s["pending"]["action"] != a


def test_whatif_does_not_touch_the_station(api):
    before = api.get("/api/state").json()
    r = api.post("/api/whatif", json=dict(action="entry_pause")).json()
    assert len(r["with"]["curve"]) == 15 and api.get("/api/state").json()["now"] == before["now"]


def test_operator_cannot_bypass_the_safety_layer(api):
    api.post("/api/start", json=dict(scenario="fob_closed", seed=5))
    r = api.post("/api/approve", json=dict(action="reroute_fob2")).json()
    assert not r["ok"] and "closed" in r["detail"]
    assert api.post("/api/approve", json=dict(action="open_the_tracks")).status_code == 422
    assert api.post("/api/start", json=dict(scenario="nope")).status_code == 422
