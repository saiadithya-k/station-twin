import numpy as np
import pytest

from stationtwin.safety.actions import ACTIONS, SAFE_WHEN_BLIND, execute
from stationtwin.safety.shield import Belief, Shield
from stationtwin.sim.model import Controls, StationSim
from stationtwin.sim.station import build_station

ST = build_station()


def belief(minute=60, dens=None, upper=None, **kw):
    d = np.zeros(ST.n)
    for k, v in (dens or {}).items():
        d[ST.ix(k)] = v
    u = d.copy()
    for k, v in (upper or {}).items():
        u[ST.ix(k)] = v
    return Belief(minute, d, u, **kw)


# every entry is an attempt that must be refused, with the rule that must refuse it
UNSAFE = [
    ("one-way loop with a closed FOB traps platforms", "oneway_1out_2in", belief(closed_fob=2), "exits"),
    ("reroute into a closed FOB", "reroute_fob2", belief(closed_fob=2), "exits"),
    ("reroute into a crowded FOB", "reroute_fob2", belief(dens={"S2c": 3.2}), "receiving_zone"),
    (
        "reroute into an FOB forecast to be crowded",
        "reroute_fob1",
        belief(upper={"A1c": 3.5}),
        "receiving_zone",
    ),
    ("fill a full holding area", "hold_on", belief(dens={"HOLD": 2.1}), "receiving_zone"),
    ("push people back into a full forecourt", "entry_pause", belief(dens={"FORE": 2.2}), "receiving_zone"),
    (
        "open entry onto a packed concourse",
        "entry_open",
        belief(dens={"CONC": 3.1}, controls=Controls(entry=0)),
        "receiving_zone",
    ),
    (
        "release holding into a packed entrance",
        "hold_off",
        belief(dens={"GATE": 3.1}, controls=Controls(hold=True)),
        "receiving_zone",
    ),
    (
        "reverse a loop with people on the stairs",
        "oneway_2out_1in",
        belief(dens={"S1_23": 0.8}, controls=Controls(oneway=1)),
        "not_cleared",
    ),
    (
        "end a loop with people on the deck",
        "oneway_off",
        belief(dens={"D22": 0.9}, controls=Controls(oneway=1)),
        "not_cleared",
    ),
    ("start a loop on crowded stairs", "oneway_1out_2in", belief(dens={"S2_45": 3.5}), "not_cleared"),
    (
        "loop that leaves only a packed landing as the way out",
        "oneway_1out_2in",
        belief(dens={"A2_23": 4.5, "A2_45": 4.5}),
        "emergency_route",
    ),
    ("redirect while sensors are failing", "reroute_fob2", belief(missing=0.5), "blind"),
    ("redirect while the forecast is too uncertain", "reroute_fob2", belief(uncertainty=4.5), "blind"),
    ("one-way while blind", "oneway_1out_2in", belief(missing=0.5), "blind"),
    ("action not on the list", "close_all_exits", belief(), "unknown"),
]


@pytest.mark.parametrize("why,action,b,rule", UNSAFE, ids=[u[0] for u in UNSAFE])
def test_unsafe_attempts_are_blocked(why, action, b, rule):
    s = Shield()
    ok, got, reason = s.check(action, b)
    assert not ok and got == rule and reason
    done, blocked = s.filter(action, b)
    assert done == "noop" and blocked[0] == rule and s.log


def test_rate_limits():
    s = Shield()
    b = belief(minute=50)
    assert s.filter("reroute_fob2", b)[0] == "reroute_fob2"
    b2 = belief(minute=51, controls=Controls(reroute=2))
    assert s.check("reroute_off", b2)[1] == "rate"
    for a, m in (("hold_on", 51), ("stagger_on", 52), ("staff_fob1", 53)):
        assert s.filter(a, belief(minute=m, controls=Controls(reroute=2)))[0] == a
    assert s.check("entry_slow", belief(minute=54, controls=Controls(reroute=2)))[1] == "rate"


def test_pause_is_ended_and_bad_reroute_is_withdrawn():
    s = Shield()
    s.filter("entry_pause", belief(minute=30))
    assert s.forced(belief(minute=35, controls=Controls(entry=0)))[0] is None
    assert s.forced(belief(minute=40, controls=Controls(entry=0)))[0] == "entry_slow"
    assert s.forced(belief(dens={"S2c": 4.1}, controls=Controls(reroute=2)))[0] == "reroute_off"


def test_blind_mode_still_offers_gentle_actions():
    m = Shield().mask(belief(missing=0.6))
    allowed = {a for a, ok in zip(ACTIONS, m) if ok}
    assert allowed <= SAFE_WHEN_BLIND and "entry_slow" in allowed


def test_random_policy_through_shield_never_breaks_a_rule():
    """Fuzz: a random policy acts through the shield; exits stay reachable and people keep leaving."""
    from stationtwin.sim.station import routing_table

    rng = np.random.default_rng(1)
    for sc in ("platform_change", "fob_closed"):
        sim, sh, prev = StationSim(sc, 8), Shield(), Controls()
        while not sim.done:
            b = Belief(sim.minute, sim.density, sim.density, sim.controls, sim.closed_fob)
            f, _ = sh.forced(b)
            a = f or sh.filter(str(rng.choice(ACTIONS)), b)[0]
            if f:
                sh.commit(f, b)
            stairs = max(sim.density[sh.stairs[k]].max() for k in (1, 2))
            execute(sim, a)
            now = sim.controls
            if prev.oneway and now.oneway != prev.oneway:
                assert stairs < 0.5
            if sim.closed_fob:
                assert now.oneway == 0 and now.reroute != sim.closed_fob
            assert (routing_table(now.oneway, sim.closed_fob)[:, 0, ST.monitored] >= 0).all()
            prev = now
            sim.step()
        assert sim.audit()["ok"]
