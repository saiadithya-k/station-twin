"""Step 3 check against published pedestrian measurements.

1. The level speed curve is compared with an independent laboratory experiment (Seyfried et al. 2005).
2. Speeds that *emerge* in controlled one-way runs are compared with the Weidmann curves the model is built on.
   This tests the implementation (queues, portals, time step), not the curves themselves.
3. Capacities are compared with the Green Guide and with field data from Indian station stairs."""

import json
import time
from dataclasses import replace

import numpy as np

from ..config import ROOT, limit
from .core import ARRIVING, INSIDE, J_LEVEL, J_UP, LEVEL, RESERVED, STAIR_DOWN, STAIR_UP, walk_speed
from .demand import Behaviour
from .model import StationSim
from .station import PLATFORM


def corridor(rate, share_far, minutes=70):
    """Controlled one-way experiment: people walk from the forecourt over FOB 1 to platforms 2-3 and 4-5.
    Returns steady density, specific flow (people/m/s) and speed for each stair and deck on the way."""
    n = int(rate * minutes * 60)
    s = StationSim("normal", 1, Behaviour(slow_share=0))
    s.st = replace(s.st, area=np.where(s.st.kind == PLATFORM, 1e6, s.st.area))  # platforms never fill up here
    rng = np.random.default_rng(0)
    for k in s.PAX:
        a = getattr(s, k)
        setattr(s, k, np.resize(a, n).copy())
    s.pkind[:] = RESERVED
    s.phalf[:] = 0
    s.pvar[:] = 0
    s.pknown[:] = -1
    s.pstat[:] = 0
    s.pout[:] = 0
    s.ptrain[:] = (rng.random(n) < share_far).astype(int)
    s.preact[:] = 0
    s.pspeed[:] = 1.0
    s.pspawn[:] = np.sort(rng.random(n)) * minutes * 60
    s.tann[:] = 0
    s.tarr[:] = 1e8
    s.tdep[:] = 1e9
    s.tplat[0] = 1
    s.tplat[1] = 3
    s.tplat_new[:] = -1
    s.step(minutes=minutes - 20)
    f0, dens = s.flow.copy(), []
    for _ in range(20):
        s.step()
        dens.append(s.density.copy())
    df = s.flow - f0
    mean_dens = np.mean(dens, 0)
    out = []
    st = s.st
    for name in ("S1c", "D11", "S1_23", "S1_45"):
        c = st.ix(name)
        q = [i for i in range(len(st.pa)) if c in (st.pa[i], st.pb[i])]
        thr = sum(df[i].sum() for i in q) / 2 / 1200
        w = {"S1c": 4.5, "D11": 6.0}.get(name, 3.0)
        if mean_dens[c] > 0.05:
            out.append((name, mean_dens[c], thr / w, thr * st.length[c] / (mean_dens[c] * st.area[c])))
    return out


def two_way_jam(minutes=40, seeds=(1, 2, 3)):
    """Two dense opposing streams on one stair: how many people per metre and minute still get through?
    Real corridors at 4.0 to 4.6 people/m2 passed 38 on level ground (data/real)."""
    out = []
    for sd in seeds:
        s = StationSim("normal", sd, Behaviour(slow_share=0))
        st = s.st
        s.st = replace(st, area=np.where(st.kind == PLATFORM, 1e6, st.area))
        rng = np.random.default_rng(sd)
        n = 9000
        for k in s.PAX:
            setattr(s, k, np.resize(getattr(s, k), n).copy())
        up = (
            np.arange(n) % 2 == 0
        )  # half start on platforms 4-5 and leave, half start on the deck and go down
        s.pkind[:] = np.where(up, ARRIVING, RESERVED)
        s.pstat[:], s.pout[:], s.pwait[:] = INSIDE, 0, 0
        s.pvar[:], s.phalf[:], s.ptrain[:] = 0, 0, 0
        s.pcell[:] = np.where(up, st.ix("P45a"), st.ix("P23a"))
        s.pdist[:] = rng.random(n) * minutes * 60 * 1.2
        s.pspeed[:], s.pknown[:] = 1.0, 3
        s.tplat[0], s.tplat_new[:] = 3, -1
        s.tarr[:], s.tdep[:], s.tann[:] = 1e8, 1e9, 0
        s.ptr = n
        s.N = np.bincount(s.pcell, minlength=st.n).astype(float)
        s.step(minutes=minutes // 2)
        f0, dens = s.flow.copy(), []
        for _ in range(minutes // 2):
            s.step()
            dens.append(s.density[st.ix("S1_45")])
        q = st.pid[st.ix("A1_45"), st.ix("S1_45")]
        out.append((float(np.mean(dens)), float((s.flow - f0)[q].sum() / (minutes // 2) / 3.0)))
    return np.mean(out, 0)


def lab_speed(rho, beta):
    """Seyfried et al. 2005 single-file fit d = 0.36 + 1.06 v, widened to 2D with c = 0.46 + beta v."""
    v = np.linspace(0.01, 1.3, 2000)
    r = 1 / ((0.36 + 1.06 * v) * (0.46 + beta * v))
    return float(v[np.argmin(np.abs(r - rho))])


def validate():
    r = [
        x
        for rate in (0.4, 0.8, 1.2, 1.8, 2.4, 3.0, 4.0, 5.0)
        for far in (0.0, 0.25, 0.5)
        for x in corridor(rate, far)
    ]
    np.array([x[1:] for x in r if x[0] != "D11"])
    lev = np.array([x[1:] for x in r if x[0] == "D11"])
    res: dict = dict(note="Simulated values compared with published measurements")
    lab = []
    for rho in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0):
        lo, hi = sorted((lab_speed(rho, 0.30), lab_speed(rho, 0.05)))
        lab.append(
            dict(
                density=rho,
                simulated=round(walk_speed(rho, *LEVEL, 0.05), 3),
                lab_low=round(lo, 3),
                lab_high=round(hi, 3),
            )
        )
    mid = np.array([(x["lab_low"] + x["lab_high"]) / 2 for x in lab])
    sim = np.array([x["simulated"] for x in lab])
    res["level_speed_vs_lab"] = lab
    res["level_speed_mean_abs_error_m_s"] = round(float(np.abs(sim - mid).mean()), 3)
    up = np.array([x[1:] for x in r if x[0] == "S1c"])
    down = np.array([x[1:] for x in r if x[0] in ("S1_23", "S1_45")])
    for name, d, par in (
        ("stairs_up", up, STAIR_UP),
        ("stairs_down", down, STAIR_DOWN),
        ("deck", lev, LEVEL),
    ):
        want = np.array([walk_speed(x, *par, 0.05) for x in d[:, 0]])
        res[f"emergent_{name}"] = [
            dict(density=round(a, 2), flow_per_m_s=round(q, 3), speed=round(v, 3), published=round(w, 3))
            for (a, q, v), w in sorted(zip(map(tuple, d), want))
        ]
        res[f"emergent_{name}_mean_abs_error_m_s"] = round(float(np.abs(d[:, 2] - want).mean()), 3)

    def top(a):
        return float(a[:, 1].max() * 60)

    res["capacity_people_per_m_min"] = dict(
        level_model=round(J_LEVEL * 60, 1),
        green_guide_level=limit("level_flow_max"),
        published_level_range=[72, 108],
        stair_model=round(J_UP * 60, 1),
        stair_observed_in_runs=round(top(up), 1),
        green_guide_stairs=limit("stair_flow_max"),
        indian_station_stairs_field=[21, 38],
    )
    jam = two_way_jam()
    res["packed_two_way_stairs"] = dict(
        density=round(float(jam[0]), 1),
        people_per_m_min=round(float(jam[1]), 1),
        real_level_corridor_at_4_to_4_6=38,
    )
    s = StationSim("festival", 1)
    s.step()
    t = time.perf_counter()
    while not s.done:
        s.step()
    el = time.perf_counter() - t
    res["speedup_vs_real_time"] = int(239 * 60 / el)
    res["seconds_per_4h_run"] = round(el, 3)
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/simulator_validation.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    print(json.dumps(validate(), indent=1))
