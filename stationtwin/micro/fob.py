"""Step 10: individual people (JuPedSim) on the route a platform change creates: landing, stairs up, deck, stairs
down. The fast simulator runs the same surge, and the difference is measured and reported, not hidden."""

import json
import time

import numpy as np

from ..config import ROOT
from ..sim.core import INSIDE, RESERVED
from ..sim.demand import Behaviour
from ..sim.model import StationSim

# x ranges of the straightened route (m): waiting area | landing | stairs up | deck | stairs down | landing | out
X = dict(wait=(-45, 0), landing=(0, 8), up=(8, 20), deck=(20, 40), down=(40, 52), out=(52, 66))
CASES = [
    (150, 45, "small surge"),
    (300, 45, "medium surge"),
    (600, 45, "large surge"),
    (300, 360, "medium, staggered"),
    (600, 360, "large, staggered"),
]


def release_times(n, spread, rng):
    return (
        20 + rng.exponential(45, n) if spread == 45 else 20 + rng.exponential(45, n) + rng.random(n) * spread
    )


def detailed(n, spread, seed, tmax=1500):
    import jupedsim as jps
    from shapely import box, union_all

    rng = np.random.default_rng(seed)
    parts = [
        box(-45, -6, 0, 6),
        box(0, -2.5, 8, 2.5),
        box(8, -1.5, 20, 1.5),
        box(20, -3, 40, 3),
        box(40, -1.5, 52, 1.5),
        box(52, -2.5, 66, 2.5),
    ]
    area = union_all(parts)
    sim = jps.Simulation(model=jps.CollisionFreeSpeedModelV2(), geometry=area, dt=0.05)
    way = [sim.add_waypoint_stage(p, 2.4) for p in ((19.0, 0.0), (39.0, 0.0))]
    ex = sim.add_exit_stage(box(63, -2.5, 66, 2.5))
    jd = jps.JourneyDescription(way + [ex])
    for a, b in zip(way, way[1:] + [ex]):
        jd.set_transition_for_stage(a, jps.Transition.create_fixed_transition(b))
    j = sim.add_journey(jd)
    pos = jps.distribute_by_number(
        polygon=box(-44, -5.6, -0.5, 5.6),
        number_of_agents=n,
        distance_to_agents=0.42,
        distance_to_polygon=0.2,
        seed=seed,
    )
    rel = np.sort(release_times(n, spread, rng))
    order = rng.permutation(n)
    base = np.where(rng.random(n) < 0.15, rng.uniform(0.5, 0.75, n), rng.normal(1, 0.1, n).clip(0.75, 1.25))
    ids = {}
    for k, i in enumerate(order):
        aid = sim.add_agent(
            jps.CollisionFreeSpeedModelV2AgentParameters(
                position=pos[i], journey_id=j, stage_id=way[0], radius=0.18, time_gap=1.0, desired_speed=0.001
            )
        )
        ids[aid] = (rel[k], base[i])
    dens: list[tuple] = []
    passed: list[float] = []
    last: dict[int, float] = {}
    while sim.agent_count() and sim.elapsed_time() < tmax:
        t = sim.elapsed_time()
        land = 0
        if sim.iteration_count() % 10 == 0:
            for a in sim.agents():
                r, b = ids[a.id]
                x = a.position[0]
                a.model.desired_speed = (
                    0.001
                    if t < r
                    else b
                    * (
                        0.61
                        if X["up"][0] <= x < X["up"][1]
                        else 0.694 if X["down"][0] <= x < X["down"][1] else 1.34
                    )
                )
                land += X["landing"][0] <= x < X["landing"][1]
                if last.get(a.id, -99) < X["up"][1] <= x:
                    passed.append(t)
                last[a.id] = x
            if sim.iteration_count() % 20 == 0:
                dens.append((t, land / 40))
        sim.iterate()
    return summarise(np.array(dens), np.array(passed), n)


def summarise(dens, passed, n):
    w = 15  # 15 s smoothing for both models
    k = max(1, int(round(w / (dens[1, 0] - dens[0, 0]))))
    sm = np.convolve(dens[:, 1], np.ones(k) / k, "same")
    p = np.sort(passed)
    mid = p[int(0.2 * len(p)) : int(0.8 * len(p))]
    return dict(
        peak_landing_density=float(sm.max()),
        seconds_over_4=float((sm >= 4).mean() * (dens[-1, 0] - dens[0, 0])),
        stair_flow_per_m_min=float((len(mid) - 1) / (mid[-1] - mid[0]) / 3 * 60),
        t95_s=float(np.quantile(p, 0.95)),
        people_through=len(p) / n,
    )


def fast(n, spread, seed, tmax=1500):
    """The same surge in the station model: platforms 2-3 west to platforms 4-5 west over FOB 1."""
    rng = np.random.default_rng(seed)
    s = StationSim("normal", 1, Behaviour())
    st = s.st
    for k in s.PAX:
        setattr(s, k, np.resize(getattr(s, k), n).copy())
    s.pkind[:] = RESERVED
    s.pstat[:] = INSIDE
    s.pcell[:] = st.ix("P23a")
    s.pwait[:] = 1
    s.phalf[:] = 0
    s.pvar[:] = 0
    s.pout[:] = 0
    s.ptrain[:] = 0
    s.pknown[:] = 1
    s.preact[:] = release_times(n, spread, rng)
    s.pdist[:] = 0
    s.pu[:] = rng.random(n)
    s.pcomp[:] = 1
    s.pspeed[:] = np.where(
        rng.random(n) < 0.15, rng.uniform(0.5, 0.75, n), rng.normal(1, 0.1, n).clip(0.75, 1.25)
    )
    s.ptr = n
    s.N[st.ix("P23a")] = n
    s.tplat[0] = 3
    s.tchange[0] = 0
    s.tplat_new[:] = -1
    s.tann[:] = 1e8
    s.tann[0] = -1
    s.tarr[:] = 1e8
    s.tdep[:] = 1e9
    dens, passed = [], []
    q = int(st.pid[st.ix("S1_23"), st.ix("D12")])
    d = 0 if st.pa[q] == st.ix("S1_23") else 1
    prev = 0
    for _ in range(tmax // 5):
        s.part(1)
        t = s.tstep * 5.0
        f = s.flow[q, d]
        passed += [t] * int(f - prev)
        prev = f
        dens.append((t, s.density[st.ix("A1_23")]))
    return summarise(np.array(dens), np.array(passed), n)


def main(seeds=(1, 2, 3)):
    out: dict = dict(
        note="Simulated. Same surge in both models: people on platforms 2-3 told to go to platforms 4-5.",
        cases=[],
    )
    t0 = time.time()
    for n, spread, label in CASES:
        t = time.time()
        A = [detailed(n, spread, s) for s in seeds]
        ta = (time.time() - t) / len(seeds)
        t = time.time()
        B = [fast(n, spread, s) for s in range(20)]
        tb = (time.time() - t) / 20

        def m(R):
            return {k: round(float(np.mean([r[k] for r in R])), 2) for k in R[0]}

        a, b = m(A), m(B)
        out["cases"].append(
            dict(
                label=label,
                people=n,
                detailed=a,
                fast=b,
                seconds=dict(detailed=round(ta, 2), fast=round(tb, 4)),
            )
        )
        print(label, a, b, round(ta, 1), "s", flush=True)
    c = out["cases"]

    def pct(k):
        return round(
            float(np.mean([abs(x["fast"][k] - x["detailed"][k]) / max(x["detailed"][k], 1e-9) for x in c]))
            * 100,
            1,
        )

    out["mean_abs_difference_percent"] = {
        k: pct(k) for k in ("peak_landing_density", "stair_flow_per_m_min", "t95_s")
    }

    def r(k):
        return round(float(np.corrcoef([x["fast"][k] for x in c], [x["detailed"][k] for x in c])[0, 1]), 3)

    out["correlation_across_cases"] = {
        k: r(k) for k in ("peak_landing_density", "stair_flow_per_m_min", "t95_s")
    }
    (ROOT / "results/micro_comparison.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in list(out)[2:]}, indent=1), round(time.time() - t0), "s")


if __name__ == "__main__":
    main()
