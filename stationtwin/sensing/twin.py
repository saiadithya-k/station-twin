"""The digital twin: a second simulation, kept in step with the station using only camera counts and the
railway's own operating plan. It never sees the true passengers, their number or their behaviour."""

import numpy as np
from numba import njit

from ..sim.core import BOARDED, EXITED, INSIDE
from ..sim.demand import Behaviour, known_delay, perturbed_behaviour
from ..sim.model import LAG_STEPS, STEPS_PER_MIN, StationSim
from .sensors import error_mean, error_sd

# how far the twin may drift in a minute: (level, flow) for large zones and for small FOB zones (tuned on seeds 1000-1007)
Q_ZONE, Q_FOB = (0.05, 0.2), (0.3, 1.2)


@njit(cache=True)
def _nudge(target, N, area, length, monitored, ptr, pcell, pdist, pwait, pstat, seed):
    """Move virtual passengers so the twin's zone counts match the estimate. First from zones with too many to
    zones with too few; what is left over is added or removed. Returns moved, added, removed, and copies
    (new record, donor) for added people."""
    np.random.seed(seed)
    nc = N.shape[0]
    want = np.zeros(nc, np.int64)
    for c in monitored:
        d = target[c] - N[c]
        if abs(d) > max(2.0, 0.05 * N[c]):
            want[c] = int(round(d))
    pool = np.empty(ptr, np.int64)
    m = 0
    left = want.copy()
    start = np.random.randint(0, max(1, ptr))
    for i in range(ptr):
        p = (i + start) % ptr
        if pstat[p] == INSIDE and left[pcell[p]] < 0:
            left[pcell[p]] += 1
            pool[m] = p
            m += 1
    added_new = np.empty(ptr, np.int64)
    donors = np.empty(ptr, np.int64)
    na = 0
    moved = 0
    j = 0
    spare = 0
    for c in monitored:
        while left[c] > 0 and j < m:
            p = pool[j]
            j += 1
            N[pcell[p]] -= 1
            N[c] += 1
            pcell[p] = c
            pdist[p] = np.random.random() * length[c]
            pwait[p] = 0
            left[c] -= 1
            moved += 1
    removed = 0
    while j < m:
        p = pool[j]
        j += 1
        N[pcell[p]] -= 1
        pstat[p] = EXITED
        removed += 1
    # still short: reuse finished records as copies of people already in, or next to, that zone
    for c in monitored:
        if left[c] <= 0:
            continue
        donor = -1
        k = 0
        for i in range(ptr):
            p = (i + start) % ptr
            if pstat[p] == INSIDE and pcell[p] == c:
                donor = p
                k += 1
                if k > 5:
                    break
        if donor < 0:
            for i in range(ptr):
                p = (i + start) % ptr
                if pstat[p] == INSIDE:
                    donor = p
                    break
        if donor < 0:
            continue
        while left[c] > 0 and spare < ptr:
            if pstat[spare] == BOARDED or pstat[spare] == EXITED:
                pstat[spare] = INSIDE
                pcell[spare] = c
                pdist[spare] = np.random.random() * length[c]
                pwait[spare] = 0
                N[c] += 1
                added_new[na] = spare
                donors[na] = donor
                na += 1
                left[c] -= 1
            spare += 1
    return moved, na, removed, added_new[:na], donors[:na]


def member_behaviour(i):
    """Member 0 assumes nominal behaviour; the others are different but plausible stations, the same set every evening."""
    return Behaviour() if i == 0 else perturbed_behaviour(910_000 + i)


class Twin:
    """State estimate = Kalman filter whose prediction step is the twin's own simulated change."""

    def __init__(self, real, member=0):
        plan = [dict(x, new_plat=-1, change_at=1e6) for x in real.plan]  # undecided events are unknown
        self.sim = StationSim(
            real.scenario,
            real.seed,
            member_behaviour(member),
            trains=plan,
            pax_seed=real.seed + 100003 + 7919 * member,
        )
        self.sync_operations(real)
        self.sim._req_rng = np.zeros_like(
            self.sim._req_rng
        )  # the twin cannot know how operations will answer
        self.st = real.st
        n = self.st.n
        self.x = np.zeros(n)
        self.P = np.full(n, 25.0)
        self.same = np.zeros(n, int)
        self.lastz = np.full(n, np.nan)
        self.q0, self.q1 = (np.where(self.st.fob > 0, Q_FOB[i], Q_ZONE[i]) for i in (0, 1))
        self.trust = np.ones(n, bool)
        self.corrections = np.zeros(3)

    def sync_operations(self, real):
        """Facts the control room knows: departures, holds and platform changes once decided."""
        s = self.sim
        t = real.minute
        s.tann[:] = real.tann
        s.tplat[:] = real.tplat
        unknown = (
            np.array([x.get("delayed", 0) - known_delay(x, t) for x in real.plan]) * 60.0
        )  # delay nobody has reported yet
        s.tdep[:] = real.tdep - unknown
        s.tarr[:] = real.tarr - unknown
        for k, x in enumerate(real.plan):
            known = x["decided_at"] <= t
            s.tplat_new[k] = real.tplat_new[k] if known else -1
            s.tchange[k] = real.tchange[k] if known and real.tchange[k] < 1e8 else 1e9
            s.plan[k] = dict(s.plan[k], decided_at=x["decided_at"] if known else 1e6)
        s.held = set(real.held)
        s.controls = real.controls
        s.staff_since = real.staff_since

    def update(self, real, z):
        """One minute passed: predict with the twin, correct at the moment the counts were taken, re-align the twin,
        then let the twin's physics carry the estimate over the remaining 20 seconds."""
        s, st = self.sim, self.st
        self.sync_operations(real)
        before = s.N.copy()
        s.part(STEPS_PER_MIN - LAG_STEPS)
        delta = s.N - before
        self.x = np.clip(self.x + delta, 0, None)
        self.P += (self.q0 * self.x + self.q1 * np.abs(delta) + 2.0) ** 2
        frozen = np.isfinite(z) & (z == self.lastz) & (z > 5)
        self.same = np.where(frozen, self.same + 1, 0)
        self.lastz = z.copy()
        seen = np.isfinite(z) & (self.same < 3)
        zc = np.where(
            seen, np.clip(np.nan_to_num(z), 0, None) / np.exp(error_mean(np.nan_to_num(z))), 0
        )  # remove the average undercount
        R = (error_sd(zc) * zc + 2) ** 2
        e = np.where(seen, zc - self.x, 0)
        self.trust = seen
        K = np.where(self.trust, self.P / (self.P + R), 0)
        self.x = np.clip(self.x + K * e, 0, None)
        self.P = (1 - K) * self.P
        mv, ad, rm, new, don = _nudge(
            self.x,
            s.N,
            st.area,
            st.length,
            st.monitored,
            s.ptr,
            s.pcell,
            s.pdist,
            s.pwait,
            s.pstat,
            int(real.minute * 7 + real.seed) % (2**31),
        )
        if len(new):
            for k in (
                "pkind",
                "ptrain",
                "phalf",
                "pvar",
                "pcomp",
                "pu",
                "preact",
                "pspeed",
                "pknown",
                "pout",
            ):
                a = getattr(s, k)
                a[new] = a[don]
            s.pout[new] = 0
        self.corrections += (mv, ad, rm)
        before = s.N.copy()
        s.part(LAG_STEPS)
        s.N_lag = before
        self.x = np.clip(self.x + s.N - before, 0, None)
        return self.x / st.area

    @property
    def missing(self):
        return 1 - self.trust[self.st.monitored].mean()


class TwinEnsemble:
    """Several twins of the same station that disagree about its passengers and their behaviour.

    Each member is corrected by the same camera counts. Their average is the state estimate, and their disagreement is
    kept: the planner tries each action on several members instead of trusting one version of the station.
    """

    def __init__(self, real, members=1):
        self.members = [Twin(real, i) for i in range(members)]
        self.st = real.st

    def update(self, real, z):
        return np.mean([m.update(real, z) for m in self.members], 0)

    @property
    def sim(self):
        return self.members[0].sim

    @property
    def trust(self):
        return self.members[0].trust

    @property
    def missing(self):
        return self.members[0].missing
