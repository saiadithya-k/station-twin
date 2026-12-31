"""Trains, passengers and the seven scenarios. All loads and events are simulated."""

import csv
from dataclasses import dataclass, field, replace

import numpy as np

from ..config import ROOT, station_cfg
from .core import ARRIVING, ARRIVING_REAR, RESERVED, WAITLISTED

T0_MIN = 17 * 60  # simulation clock starts at 17:00
DURATION_MIN = 240  # and runs to 21:00
SCENARIOS = (
    "normal",
    "festival",
    "platform_change",
    "two_trains",
    "long_delay",
    "fob_closed",
    "faulty_sensors",
)
SCENARIO_LABELS = dict(
    normal="Normal evening",
    festival="Festival rush",
    platform_change="Late platform change",
    two_trains="Two crowded trains together",
    long_delay="Long delay",
    fob_closed="One FOB closed",
    faulty_sensors="Faulty sensors",
)
PLAT_AREA = tuple(station_cfg()["platforms"])  # platform face -> platform area


@dataclass
class Behaviour:
    """How people behave. The twin always assumes the nominal values; the 'real' station may differ."""

    speed: float = 1.0
    comply: float = 0.7  # share who follow a reroute request (assumed)
    react_scale: float = 1.0
    counter_loss: float = 0.15  # capacity lost to balanced two-way flow (assumed)
    floor: float = 0.05  # shuffling speed in a packed cell, m/s (assumed)
    staff_gain: float = 0.05  # better use of stair width with staff present (assumed)
    stair_cap: float = 1.0  # stair capacity relative to Weidmann (1993)
    stagger_comply: float = 0.6  # share who wait for their coach to be called (assumed)
    demand: float = 1.0
    late_share: float = 0.10
    slow_share: float = 0.15


@dataclass
class Scenario:
    name: str
    demand: float
    specials: int
    waitlist: float
    closed_fob: int = 0
    trains: list = field(default_factory=list)


SPEC: dict[str, dict] = dict(
    normal=dict(demand=0.50, specials=0, waitlist=0.20),
    festival=dict(demand=0.95, specials=3, waitlist=0.40),
    platform_change=dict(demand=0.85, specials=2, waitlist=0.40),
    two_trains=dict(demand=0.85, specials=0, waitlist=0.40),
    long_delay=dict(demand=0.85, specials=2, waitlist=0.40),
    fob_closed=dict(demand=0.65, specials=1, waitlist=0.35, closed_fob=2),
    faulty_sensors=dict(demand=0.95, specials=3, waitlist=0.40),
)


def _timetable():
    with open(ROOT / station_cfg()["timetable"]) as f:
        return [(int(r["arrival_min"]) - T0_MIN, int(r["departure_min"]) - T0_MIN) for r in csv.DictReader(f)]


def make_trains(name, seed):
    """The operating plan for one evening. Known to the control room, so the twin shares it."""
    sp = SPEC[name]
    rng = np.random.default_rng([seed, SCENARIOS.index(name), 11])
    rows = [dict(arr=a, dep=d, big=False) for a, d in _timetable()]
    for x in np.sort(rng.uniform(70, 200, int(sp["specials"]))):  # festival specials start here
        rows.append(dict(arr=int(x), dep=int(x) + 25, big=True))
    if name == "two_trains":
        t = int(rng.uniform(100, 170))
        rows += [dict(arr=t - 25, dep=t, big=True, pair=0), dict(arr=t - 22, dep=t + 3, big=True, pair=1)]
    rows.sort(key=lambda r: r["arr"])
    n_plat = len(PLAT_AREA)
    free = np.full(n_plat, -99)
    for r in rows:
        ok = np.where(free + 6 <= r["arr"])[0]
        if r.get("pair") == 0:
            ok = [i for i in ok if i in (1, 2)] or list(ok)
        elif r.get("pair") == 1:
            ok = [i for i in ok if i in (3, 4)] or list(ok)
        elif len(ok) > 1 and r["big"]:
            ok = [i for i in ok if i > 0] or list(ok)
        if len(ok) == 0:
            ok = [int(np.argmin(free))]
        r["plat"] = int(rng.choice(ok))
        free[r["plat"]] = r["dep"]
    trains = []
    for r in rows:
        big = 1.5 if r["big"] else 1.0
        total = rng.uniform(550, 1000) * big * sp["demand"]
        wl = sp["waitlist"] * rng.uniform(0.7, 1.3)
        trains.append(
            dict(
                arr=r["arr"],
                dep=r["dep"],
                sched_dep=r["dep"],
                plat=r["plat"],
                new_plat=-1,
                change_at=1e6,
                decided_at=1e6,
                reserved=int(total * (1 - wl)),
                waitlisted=int(total * wl),
                spare=int(total * wl * rng.uniform(0.7, 1.1)),
                alight=int(rng.uniform(150, 450) * sp["demand"] * (0.3 if r["big"] else 1.0)),
                announce=r["arr"] - (10 if r["big"] else 15),
                big=r["big"],
            )
        )
    cand = [i for i, x in enumerate(trains) if 85 <= x["dep"] <= 215]
    if name == "platform_change":
        crowded = [i for i in cand if trains[i]["big"]] or cand
        k = int(rng.choice(crowded))
        x = trains[k]
        areas = list(dict.fromkeys(PLAT_AREA))
        here = areas.index(PLAT_AREA[x["plat"]])
        gap = [abs(areas.index(a) - here) for a in PLAT_AREA]
        far = [i for i in range(n_plat) if gap[i] >= 2] or [i for i in range(n_plat) if gap[i] >= 1]
        busy = [
            i
            for i in far
            if any(
                y["plat"] == i and y["arr"] < x["dep"] + 3 and y["dep"] > x["arr"] - 3
                for j, y in enumerate(trains)
                if j != k
            )
        ]
        far = [i for i in far if i not in busy] or far
        # people gather on the first platform, then hear of the change shortly before the train comes in
        x["announce"] = x["arr"] - 20
        x["new_plat"] = int(rng.choice(far))
        x["change_at"] = x["arr"] + float(rng.uniform(-3, 3))
        x["decided_at"] = x["change_at"] - float(rng.uniform(4, 8))
    if name == "long_delay":
        k = int(rng.choice([i for i in cand if trains[i]["dep"] < 170]))
        x = trains[k]
        delay = int(rng.uniform(40, 65))
        x["arr"] += delay
        x["dep"] += delay
        x["reserved"] = int(x["reserved"] * 1.3)
        x["waitlisted"] = int(x["waitlisted"] * 1.3)
        x["delayed"] = delay
    return trains


def known_delay(x, minute):
    """What the control room expects about a late train. Delay estimates creep up, as they do in practice."""
    d = x.get("delayed", 0)
    due = x["arr"] - d
    return (
        d
        if minute >= due + 15
        else int(0.75 * d) if minute >= due else int(0.5 * d) if minute >= due - 25 else 0
    )


def make_passengers(trains, seed, beh: Behaviour):
    """Draw individuals. Groups share a train, a coach end, an arrival time and the slowest member's pace."""
    rng = np.random.default_rng([seed, len(trains), int(trains[0]["reserved"]), 22])
    cols: dict[str, list] = {k: [] for k in "spawn kind train half var comp u react speed group".split()}
    gid = 0

    def add(n, k, kind, when):
        nonlocal gid
        left = n
        while left > 0:
            g = min(left, int(rng.choice([1, 2, 3, 4, 5], p=[0.40, 0.25, 0.15, 0.12, 0.08])))
            left -= g
            t = when()
            slow = rng.random(g) < beh.slow_share
            sp = (
                np.where(slow, rng.uniform(0.5, 0.75, g), rng.normal(1.0, 0.1, g).clip(0.75, 1.25)).min()
                * beh.speed
            )
            half = int(rng.random() < 0.5)
            fob = half if rng.random() < 0.75 else 1 - half
            if rng.random() < 0.25:
                fob = 0  # FOB 1 is nearer the main entrance
            rear = kind < ARRIVING and rng.random() < 0.08
            comp, u, react = rng.random(), rng.random(), 20 + rng.exponential(45)
            kd = (
                ARRIVING_REAR
                if (kind == ARRIVING and trains[k]["plat"] >= 3 and rng.random() < 0.3)
                else kind
            )
            for _ in range(g):
                for key, val in zip(
                    cols, (t, kd, k, half, fob + (2 if rear else 0), comp, u, react, sp, gid)
                ):
                    cols[key].append(val)
            gid += 1

    for k, x in enumerate(trains):
        dep = x["sched_dep"]
        noise = float(np.exp(rng.normal(0, 0.12))) * beh.demand

        def when(early):
            def f():
                if rng.random() < beh.late_share:
                    lead = rng.uniform(3, 15)
                else:
                    lead = 15 + rng.gamma(4, early / 4)
                return max(0.0, dep - lead) * 60 + rng.uniform(0, 60)

            return f

        add(int(x["reserved"] * noise), k, RESERVED, when(28))
        add(int(x["waitlisted"] * noise), k, WAITLISTED, when(42))
        r = iter(range(10**9))
        rate = 6.0  # people per second off the whole train (assumed)
        add(int(x["alight"] * noise), k, ARRIVING, lambda: x["arr"] * 60 + 15 + next(r) * 2.05 / rate)
    a = {k: np.array(v) for k, v in cols.items()}
    order = np.argsort(a["spawn"], kind="stable")
    return {k: v[order] for k, v in a.items()}


def perturbed_behaviour(seed, strength=1.0, **override):
    """The 'real' station never behaves exactly as the twin assumes."""
    r = np.random.default_rng([seed, 33])
    b = Behaviour(
        speed=1 + strength * r.uniform(-0.08, 0.08),
        comply=float(np.clip(0.7 + strength * r.uniform(-0.2, 0.2), 0, 1)),
        react_scale=1 + strength * r.uniform(-0.3, 0.3),
        counter_loss=0.15 + strength * r.uniform(-0.05, 0.05),
        demand=1 + strength * r.uniform(-0.12, 0.12),
        stair_cap=1 + strength * r.uniform(-0.08, 0.08),
        slow_share=0.15 + strength * r.uniform(-0.05, 0.05),
        stagger_comply=float(np.clip(0.6 + strength * r.uniform(-0.3, 0.3), 0, 1)),
    )
    return replace(b, **override)
