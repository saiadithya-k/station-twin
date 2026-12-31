import json

import pytest
from fastapi.testclient import TestClient

from stationtwin.dashboard.session import DEMO_SCENARIO, DEMO_SEED, ForecastWatch, SessionStore


@pytest.fixture(scope="module")
def app():
    from stationtwin.dashboard.server import app

    return app


@pytest.fixture()
def api(app):
    return TestClient(app)


def start(api, scenario=DEMO_SCENARIO, seed=DEMO_SEED):
    return api.post("/api/start", json=dict(scenario=scenario, seed=seed)).json()


def until_recommendation(api, s):
    while not s["pending"] and not s["done"]:
        s = api.post("/api/step", json=dict(minutes=1)).json()
    return s


def test_demo_evening_from_start_to_end(api):
    s = start(api)
    assert s["scenario"] == DEMO_SCENARIO and s["minute"] == 30
    approved = 0
    while not s["done"]:
        s = api.post("/api/step", json=dict(minutes=1)).json()
        if s["pending"]:
            p = s["pending"]
            assert p["explanation"]["text"] and len(p["options"]) >= 2
            r = api.post("/api/approve", json=dict(action=p["action"])).json()
            assert r["ok"], r["detail"]
            approved, s = approved + 1, r["state"]
    assert approved > 0
    assert s["with_actions"]["danger_person_min"] < s["without_actions"]["danger_person_min"]


def test_reject_leaves_the_station_unchanged_and_waits(api):
    s = until_recommendation(api, start(api))
    a, c = s["pending"]["action"], s["controls"]
    s = api.post("/api/reject").json()
    assert s["pending"] is None and s["controls"] == c
    s = api.post("/api/step", json=dict(minutes=1)).json()
    assert not s["pending"] or s["pending"]["action"] != a


def test_whatif_does_not_touch_the_station(api):
    before = start(api)
    r = api.post("/api/whatif", json=dict(action="entry_pause")).json()
    assert (
        r["with"]["low"] <= r["with"]["peak"] + 0.1 and api.get("/api/state").json()["now"] == before["now"]
    )


def test_operator_cannot_bypass_the_safety_layer(api):
    start(api, "fob_closed", 5)
    r = api.post("/api/approve", json=dict(action="reroute_fob2")).json()
    assert not r["ok"] and "closed" in r["detail"]


@pytest.mark.parametrize(
    "path,body",
    [
        ("/api/approve", dict(action="open_the_tracks")),
        ("/api/whatif", dict(action="")),
        ("/api/start", dict(scenario="nope")),
        ("/api/start", dict(scenario="normal", seed=-1)),
        ("/api/step", dict(minutes=0)),
        ("/api/step", dict(minutes=10_000)),
    ],
)
def test_bad_input_is_refused(api, path, body):
    assert api.post(path, json=body).status_code == 422


def test_visitors_do_not_share_an_evening(app):
    a, b = TestClient(app), TestClient(app)
    start(a)
    start(b)
    a.post("/api/step", json=dict(minutes=10))
    assert a.get("/api/state").json()["minute"] == 40 and b.get("/api/state").json()["minute"] == 30


def test_store_forgets_the_oldest_visitor():
    from stationtwin.forecast.models import load

    s = SessionStore(load(), capacity=2)
    for k in "abc":
        s.start(k, "normal", 1)
    assert list(s.items) == ["b", "c"]


def test_unreported_delay_does_not_leak_to_the_page(api):
    s = start(api, "long_delay", 5)
    from stationtwin.sim.demand import make_trains

    k, x = next((i, x) for i, x in enumerate(make_trains("long_delay", 5)) if x.get("delayed"))
    due = x["arr"] - x["delayed"]
    while s["minute"] < due - 30:
        s = api.post("/api/step", json=dict(minutes=1)).json()
    row = [t for t in s["trains"] if t["id"] == f"T{k + 1:02d}"]
    assert not row or row[0]["late"] == 0


def test_operations_endpoints(api):
    start(api)
    h = api.get("/health").json()
    assert h["status"] == "ok" and h["model"]
    m = api.get("/metrics").text
    assert "stationtwin_requests_total" in m and "stationtwin_sessions" in m
    assert api.get("/openapi.json").json()["info"]["title"] == "Station Twin"


def test_story_matches_its_own_numbers(api):
    d = api.get("/api/story").json()
    assert [b["key"] for b in d["beats"]] == ["problem", "prediction", "decision", "result"]
    end = d["beats"][-1]["state"]
    assert (
        d["beats"][0]["density"] >= 4 and end["with_actions"]["exposed"] < end["without_actions"]["exposed"]
    )
    assert "chosen" in d["note"] and json.dumps(d)


def test_forecast_watch_notices_a_bad_forecast():
    import numpy as np

    good, bad = ForecastWatch(), ForecastWatch()
    for t in range(60):
        good.add(t, np.full(5, 2.0), np.full(5, 1.0), np.full(5, 3.0))
        bad.add(t, np.full(5, 5.0), np.full(5, 1.0), np.full(5, 2.0))
    assert good.report()["state"] == "ok" and bad.report()["state"] == "poor"


def test_a_busy_port_is_skipped():
    import socket

    from stationtwin.dashboard.__main__ import free_port, is_free

    with socket.socket() as other:
        other.bind(("127.0.0.1", 0))
        other.listen()
        busy = other.getsockname()[1]
        assert not is_free("127.0.0.1", busy)
        assert free_port("127.0.0.1", busy) > busy


def test_another_server_continues_the_same_evening():
    from stationtwin.dashboard.server import FORECASTER, STORE, app

    with TestClient(app) as c:
        c.post("/api/start", json={"scenario": "fob_closed", "seed": 70_010})
        for _ in range(30):
            s = c.post("/api/step", json={"minutes": 1}).json()
            if s["pending"]:
                break
        assert s["pending"]
        c.post("/api/approve", json={"action": s["pending"]["action"]})
        c.post("/api/step", json={"minutes": 10, "auto": True})
        c.post("/api/reject")
        before = c.get("/api/state").json()
        STORE.items.clear()  # what a different server would know: nothing
        assert c.get("/api/state").json() == before

    from stationtwin.dashboard.session import rebuild

    for bad in ["", "nonsense", "festival~1~d999", "festival~1~s5;drop", "no_such~1~s5"]:
        assert rebuild(bad, FORECASTER) is None

    from stationtwin.dashboard.session import minutes_in

    assert minutes_in("fob_closed~70010~s30.d4.a12.r") == 42 and minutes_in("") == 0
