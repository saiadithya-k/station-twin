"""Inputs for the learned forecasters. Everything here is known to the control room: estimated densities, current
controls, the operating plan, and the digital twin's own rollout."""

from functools import lru_cache

import numpy as np

from ..sim.demand import PLAT_AREA
from ..sim.station import build_station, routing_table
from .base import member_futures, rollout_peaks

HIST = 10
WINDOWS = ((-5, 0), (0, 5), (5, 10), (10, 15))
FEATURES = (
    [f"density_lag{HIST - 1 - i}" for i in range(HIST)]
    + ["entry", "hold", "oneway1", "oneway2", "reroute1", "reroute2", "stagger", "staff_here", "fob_closed"]
    + ["clock"]
    + [f"{k}_{a}_{b}" for k in ("called", "alighting", "moved") for a, b in WINDOWS]
    + ["near_mean", "near_max", "concourse", "forecourt"]
    + ["is_stairs", "is_deck", "is_platform", "is_landing", "log_area"]
    + [f"twin_{k}_{h}" for k in ("low", "high", "mean") for h in (5, 10, 15)]
)
F_TWIN = slice(len(FEATURES) - 3, len(FEATURES))


@lru_cache(maxsize=256)
def route_share(a, b, closed):
    """Share of people going from cell a to cell b that pass through each cell, averaged over both FOB choices."""
    st = build_station()
    t = routing_table(0, closed)
    out = np.zeros(st.n)
    for v in (0, 1):
        c = a
        k = 0
        while c != b and k < 40:
            out[c] += 0.5
            c = t[v, b, c]
            k += 1
        out[b] += 0.5
    return out


@lru_cache
def adjacency():
    st = build_station()
    A = np.zeros((st.n, st.n))
    A[st.pa, st.pb] = 1
    A[st.pb, st.pa] = 1
    out = st.kind == 0
    A[out] = 0
    A[:, out] = 0
    return A


def schedule_features(sim):
    """Loads that the plan will put on each cell, by time window: platform calls, alighting, platform changes."""
    st = sim.st
    t = sim.minute
    out = np.zeros((3, 4, st.n))
    conc, city = st.ix("CONC"), 0
    cells = [[st.ix(p + h) for h in "ab"] for p in PLAT_AREA]
    for k, x in enumerate(sim.plan):
        load = x["reserved"] + x["waitlisted"]
        ann, arr, chg = sim.tann[k] / 60 - t, sim.tarr[k] / 60 - t, sim.tchange[k] / 60 - t
        for w, (lo, hi) in enumerate(WINDOWS):
            for h in (0, 1):
                if lo < ann <= hi:
                    out[0, w] += load / 2 * route_share(conc, cells[int(sim.tplat[k])][h], sim.closed_fob)
                if lo < arr <= hi:
                    out[1, w] += (
                        x["alight"] / 2 * route_share(cells[int(sim.tplat[k])][h], city, sim.closed_fob)
                    )
                if lo < chg <= hi and (sim.tplat_new[k] >= 0 or lo < 0):
                    old = x["plat"]
                    new = int(sim.tplat_new[k]) if sim.tplat_new[k] >= 0 else int(sim.tplat[k])
                    if new != old:
                        out[2, w] += load / 2 * route_share(cells[old][h], cells[new][h], sim.closed_fob)
    return out / 100


def featurize(ctx):
    """[cells, features] for one moment."""
    st = ctx.twin.st
    c = ctx.belief.controls
    n = st.n
    d = ctx.belief.density
    X = np.zeros((n, len(FEATURES)), np.float32)
    X[:, :HIST] = ctx.history.T
    i = HIST
    X[:, i : i + 7] = (
        c.entry,
        c.hold,
        c.oneway == 1,
        c.oneway == 2,
        c.reroute == 1,
        c.reroute == 2,
        c.stagger,
    )
    X[:, i + 7] = (st.fob > 0) & (st.fob == c.staff)
    X[:, i + 8] = (st.fob > 0) & (st.fob == ctx.belief.closed_fob)  # only on the closed bridge itself
    i += 9
    X[:, i] = ctx.belief.minute / 240
    i += 1
    X[:, i : i + 12] = schedule_features(ctx.twin.sim).reshape(12, n).T
    i += 12
    A = adjacency()
    X[:, i] = A @ d / np.maximum(A.sum(1), 1)
    X[:, i + 1] = (A * d).max(1)
    X[:, i + 2] = d[st.ix("CONC")]
    X[:, i + 3] = d[st.ix("FORE")]
    i += 4
    X[:, i] = st.kind == 2
    X[:, i + 1] = st.kind == 3
    X[:, i + 2] = st.kind == 4
    X[:, i + 3] = (st.kind == 1) & (st.fob > 0)
    X[:, i + 4] = np.log(st.area) / 8
    i += 5
    futures = np.stack([rollout_peaks(f) for f in member_futures(ctx)])  # [members, horizon, cells]
    X[:, i : i + 3] = futures.min(0).T
    X[:, i + 3 : i + 6] = futures.max(0).T
    X[:, i + 6 : i + 9] = futures.mean(0).T
    return X
