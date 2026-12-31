import numpy as np
import pytest

from stationtwin.sim.demand import (
    ARRIVING,
    RESERVED,
    SCENARIOS,
    WAITLISTED,
    Behaviour,
    make_passengers,
    make_trains,
)
from stationtwin.sim.model import Controls, StationSim
from stationtwin.sim.station import build_station, routing_table


def run(sc, seed, **kw):
    s = StationSim(sc, seed, **kw)
    while not s.done:
        s.step()
    return s


@pytest.mark.parametrize("sc", SCENARIOS)
def test_nobody_appears_or_disappears_without_a_reason(sc):
    s = StationSim(sc, 3)
    rng = np.random.default_rng(0)
    while not s.done:
        c = Controls(
            entry=float(rng.choice([1, 0.5, 0])),
            hold=bool(rng.integers(2)),
            oneway=int(rng.integers(3)),
            reroute=int(rng.integers(3)),
            stagger=bool(rng.integers(2)),
            staff=int(rng.integers(3)),
        )
        before, f0 = s.N.copy(), s.flow.copy()
        b0, p0 = (s.pstat == 2).sum(), s.ptr
        s.step(c if s.minute % 7 == 0 else None)
        assert s.audit()["ok"]
        # change in people inside = new arrivals - boarded - left through a portal to the city
        df = s.flow - f0
        inside = s.st.kind != 0
        left = sum(
            df[q, 0 if s.st.kind[s.st.pb[q]] == 0 else 1]
            for q in range(len(s.st.pa))
            if 0 in (s.st.kind[s.st.pa[q]], s.st.kind[s.st.pb[q]])
        )
        assert (s.N - before)[inside].sum() == (s.ptr - p0) - ((s.pstat == 2).sum() - b0) - left


def test_same_seed_same_run_and_other_seed_differs():
    a, b, c = run("festival", 5), run("festival", 5), run("festival", 6)
    assert a.metrics() == b.metrics() and np.array_equal(a.pcell, b.pcell)
    assert a.metrics() != c.metrics()


def test_clone_is_independent():
    a = StationSim("festival", 2)
    a.step(minutes=60)
    b = a.clone()
    n = a.N.copy()
    b.step(Controls(entry=0), 20)
    assert np.array_equal(a.N, n) and a.minute == 60


def test_future_copy_gives_exactly_the_same_future():
    from stationtwin.forecast.base import rollout_peaks

    a = StationSim("festival", 2)
    a.step(minutes=80)
    small = a.future_copy(15)
    assert len(small.pcell) < len(a.pcell)
    assert np.array_equal(rollout_peaks(small), rollout_peaks(a.clone()))


def test_passenger_mix():
    p = make_passengers(make_trains("festival", 1), 1, Behaviour())
    kinds = set(p["kind"])
    assert {RESERVED, WAITLISTED, ARRIVING} <= kinds
    _, size = np.unique(p["group"], return_counts=True)
    assert size.max() > 1 and (p["speed"] < 0.8).any()


def test_speed_falls_with_density_and_full_links_queue():
    from stationtwin.sim.core import walk_speed

    v = [walk_speed(r, 1.34, 1.913, 0.05) for r in (0.1, 1, 2, 3, 4, 5)]
    assert all(x > y for x, y in zip(v, v[1:]))
    assert run("festival", 1).ptq.sum() > 0


def test_every_zone_can_reach_the_city_in_every_mode():
    st = build_station()
    for closed in (0, 1, 2):
        for mode in (0, 1, 2) if not closed else (0,):
            t = routing_table(mode, closed)
            for c in st.monitored:
                assert (t[:, 0, c] >= 0).all(), (st.names[c], mode, closed)


def test_closed_fob_is_empty():
    s = run("fob_closed", 4)
    assert s.peak[s.st.fob == 2].max() == 0


def test_validation_error_is_within_stated_bounds():
    from stationtwin.sim.validate import validate

    r = validate()
    assert r["level_speed_mean_abs_error_m_s"] < 0.15
    assert max(r[f"emergent_{k}_mean_abs_error_m_s"] for k in ("stairs_up", "stairs_down", "deck")) < 0.15
    assert r["speedup_vs_real_time"] > 1000


def test_more_people_never_means_less_flow():
    """Version 1 failed this: a full landing choked free stairs."""
    from stationtwin.sim.validate import corridor

    flow = [next(x[2] for x in corridor(rate, 0.5) if x[0] == "S1c") for rate in (2, 3, 4, 5, 6)]
    assert all(b > 0.95 * a for a, b in zip(flow, flow[1:])), flow


def test_packed_two_way_stairs_do_not_lock_up():
    """Version 1 failed this too: opposing streams blocked each other for hours."""
    from stationtwin.sim.validate import two_way_jam

    density, people = two_way_jam(seeds=(1,))
    assert density > 4 and people > 10


def test_delay_reaches_the_control_room_in_steps():
    from stationtwin.sim.demand import known_delay

    x = dict(arr=150, delayed=50)
    seen = [known_delay(x, m) for m in (60, 80, 100, 115, 200)]
    assert seen[0] == 0 and seen == sorted(seen) and seen[-1] == 50


def test_festival_and_faulty_sensors_are_different_evenings():
    assert not np.array_equal(StationSim("festival", 7).pspawn, StationSim("faulty_sensors", 7).pspawn)
