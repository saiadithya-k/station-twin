"""Python wrapper: one station evening that can be stepped, controlled, copied and audited."""

import copy
from dataclasses import dataclass

import numpy as np

from ..config import limit
from .core import (
    ARRIVING,
    BOARDED,
    EXITED,
    INSIDE,
    NOT_YET,
    OUT_MISSED,
    OUT_NO_SPACE,
    advance,
    rollout,
)
from .demand import (
    DURATION_MIN,
    PLAT_AREA,
    SPEC,
    make_passengers,
    make_trains,
    perturbed_behaviour,
)
from .station import TWO_WAY, build_station, routing_table

DT = 5.0
STEPS_PER_MIN = int(60 / DT)
STAGGER_S = 360.0
STAFF_DELAY_MIN = 3
LAG_STEPS = 4  # camera counts are 20 s old when they arrive (assumed)


@dataclass(frozen=True)
class Controls:
    entry: float = 1.0  # 1 open, 0.5 slowed, 0 paused
    hold: bool = False  # early passengers wait in the holding area
    oneway: int = TWO_WAY
    reroute: int = 0  # 0 none, 1 use FOB 1, 2 use FOB 2
    stagger: bool = False  # announcements released coach by coach
    staff: int = 0  # FOB where extra staff stand


class StationSim:
    PAX = (
        "pcell pdist pwait pstat pout pkind ptrain phalf pvar pcomp pu preact pspawn pspeed pexp ptq pth pknown "
        "ptend"
    ).split()
    TR = "tplat tplat_new tchange tann tarr tdep tspare tstag tstag_ann tboard_l tboard_r".split()
    ACC = "N credit flow share pm_d pm_w peak".split()

    def __init__(self, scenario, seed, behaviour=None, trains=None, pax_seed=None):
        self.st = build_station()
        st = self.st
        self.scenario, self.seed = scenario, seed
        self.beh = behaviour if behaviour is not None else perturbed_behaviour(seed)
        self.plan = trains if trains is not None else make_trains(scenario, seed)
        self.closed_fob = SPEC[scenario].get("closed_fob", 0)
        px = make_passengers(self.plan, seed if pax_seed is None else pax_seed, self.beh)
        n = len(px["spawn"])
        self.group = px["group"]
        self.pcell = np.full(n, -1)
        self.pdist = np.zeros(n)
        self.pwait = np.zeros(n, np.int64)
        self.pstat = np.zeros(n, np.int64)
        self.pout = np.zeros(n, np.int64)
        self.pkind = px["kind"].astype(np.int64)
        self.ptrain = px["train"].astype(np.int64)
        self.phalf = px["half"].astype(np.int64)
        self.pvar = px["var"].astype(np.int64)
        self.pcomp, self.pu, self.preact = px["comp"], px["u"], px["react"]
        self.pspawn, self.pspeed = px["spawn"].astype(float), px["speed"]
        self.pexp = np.zeros(n, np.int64)
        self.ptq = np.zeros(n)
        self.pth = np.zeros(n)
        self.pknown = np.full(n, -1)
        self.ptend = np.zeros(n)

        def g(k):
            return np.array([x[k] for x in self.plan], float)

        self.tplat = g("plat").astype(np.int64)
        self.tplat_new = g("new_plat").astype(np.int64)
        self.tchange = g("change_at") * 60
        self.tann = g("announce") * 60
        self.tarr = g("arr") * 60
        self.tdep = g("dep") * 60
        self.tspare = g("spare").astype(np.int64)
        m = len(self.plan)
        self.tstag = np.zeros(m)
        self.tstag_ann = np.zeros(m)
        self.tboard_l = np.zeros(m)
        self.tboard_r = np.full(m, 8.0)  # boarding people/s for a whole train (assumed)
        self.N = np.zeros(st.n)
        self.credit = np.zeros((len(st.pa), 2))
        self.flow = np.zeros((len(st.pa), 2))
        self.share = np.ones((len(st.pa), 2))
        self.pm_d = np.zeros(st.n)
        self.pm_w = np.zeros(st.n)
        self.peak = np.zeros(st.n)
        self.plat_cell = np.array([[st.ix(p + "a"), st.ix(p + "b")] for p in PLAT_AREA])
        self.tstep, self.ptr = 0, 0
        self.N_lag = self.N.copy()
        self.minutes_over = 0  # minutes in which some zone was at or above the danger density
        self.controls = Controls()
        self.staff_since = -99.0
        self.held = set()
        self.hold_answers = {}
        self._special = tuple(st.ix(k) for k in ("FORE", "GATE", "HOLD", "CONC", "RENT"))
        self._req_rng = np.random.default_rng([seed, 44]).random((m, 2))

    # ---- time and state
    @property
    def minute(self):
        return self.tstep / STEPS_PER_MIN

    @property
    def done(self):
        return self.minute >= DURATION_MIN

    @property
    def density(self):
        d = self.N / self.st.area
        return d

    def clone(self):
        c = copy.copy(self)
        for k in self.PAX + self.TR + self.ACC:
            setattr(c, k, getattr(self, k).copy())
        c.plan = list(self.plan)
        c.held = set(self.held)
        c.hold_answers = dict(self.hold_answers)
        return c

    def future_copy(self, minutes):
        """Copy holding only people who can matter in the next `minutes`: same dynamics, far fewer records."""
        c = copy.copy(self)
        keep = (self.pstat == INSIDE) | (
            (self.pstat == NOT_YET) & (self.pspawn <= (self.minute + minutes + 1) * 60)
        )
        for k in self.PAX:
            setattr(c, k, getattr(self, k)[keep])
        for k in self.TR + self.ACC:
            setattr(c, k, getattr(self, k).copy())
        c.ptr = int((c.pstat != NOT_YET).sum())
        c.plan = list(self.plan)
        c.held = set(self.held)
        c.hold_answers = dict(self.hold_answers)
        return c

    def pending_change(self):
        """A platform change that control has decided but not yet announced: (train, minute) or None."""
        t = self.minute
        for k, x in enumerate(self.plan):
            if self.tplat_new[k] >= 0 and x["decided_at"] <= t and self.tchange[k] > t * 60:
                return k, self.tchange[k] / 60
        return None

    # ---- requests to railway operations; they may be refused
    def request_train_hold(self, minutes=5):
        t = self.minute * 60
        c = [k for k in range(len(self.tdep)) if self.tarr[k] <= t < self.tdep[k] and k not in self.held]
        # a train cannot be held if the next one is due at the same platform
        c = [
            k
            for k in c
            if not any(
                j != k
                and self.tplat[j] == self.tplat[k]
                and self.tdep[k] <= self.tarr[j] < self.tdep[k] + (minutes + 3) * 60
                for j in range(len(self.tdep))
            )
        ]
        if not c:
            return None
        k = min(c, key=lambda i: self.tdep[i])
        self.held.add(k)
        ok = self._req_rng[k, 0] < 0.6  # acceptance probability (assumed)
        if ok:
            self.tdep[k] += minutes * 60
        self.hold_answers[k] = bool(ok)
        return bool(ok)

    def request_keep_platform(self):
        p = self.pending_change()
        if p is None:
            return None
        k = p[0]
        ok = self._req_rng[k, 1] < 0.4  # acceptance probability (assumed)
        if ok:
            self.tplat_new[k] = -1
            self.tchange[k] = 1e9
        self.plan[k] = dict(
            self.plan[k], decided_at=1e6 if not ok else self.plan[k]["decided_at"], keep_asked=True
        )
        return bool(ok)

    # ---- stepping
    def step(self, controls=None, minutes=1):
        if controls is not None:
            if controls.staff != self.controls.staff:
                self.staff_since = self.minute
            self.controls = controls
        for _ in range(int(minutes)):
            self.part(STEPS_PER_MIN - LAG_STEPS)
            self.N_lag = self.N.copy()
            self.part(LAG_STEPS)
            self.minutes_over += int((self.N / self.st.area)[1:].max() >= limit("danger_density"))

    def part(self, nsteps):
        """Advance a few 5 s steps under the current controls."""
        c = self.controls
        t = self.minute * 60
        if c.stagger:  # staggering only affects announcements that have not been made yet
            self.tstag[(self.tchange > t)] = 1
            self.tstag_ann[(self.tann > t)] = 1
        else:
            self.tstag[(self.tchange > t)] = 0
            self.tstag_ann[(self.tann > t)] = 0
        staff = c.staff if self.minute - self.staff_since >= STAFF_DELAY_MIN else 0
        self.tstep, self.ptr = advance(nsteps, *self._args(staff))

    def _args(self, staff=None):
        """Arguments shared by both compiled entry points, in their order."""
        c, st, b = self.controls, self.st, self.beh
        nxt = routing_table(c.oneway, self.closed_fob)
        free = routing_table(TWO_WAY, self.closed_fob)
        tail = (
            b.comply,
            b.react_scale,
            b.counter_loss,
            b.floor,
            b.staff_gain,
            b.stair_cap,
            b.stagger_comply,
            limit("danger_density"),
            limit("warning_density"),
            limit("holding_density"),
            STAGGER_S,
        )
        head = (
            DT,
            self.tstep,
            self.ptr,
            st.kind,
            st.area,
            st.length,
            st.fob,
            st.pa,
            st.pb,
            st.pw,
            st.pid,
            nxt,
            free,
            *self._special,
            *[getattr(self, k) for k in self.PAX],
            *[getattr(self, k) for k in self.TR],
            self.plat_cell,
            *[getattr(self, k) for k in self.ACC],
            float(c.entry),
            c.hold,
            c.reroute,
        )
        return head + ((staff,) if staff is not None else ()) + tail

    def run_ahead(self, minutes=15):
        """Fast-forward this copy and return the highest density per zone in each 5-minute window."""
        t = self.minute * 60
        on = 1.0 if self.controls.stagger else 0.0
        self.tstag[self.tchange > t] = on
        self.tstag_ann[self.tann > t] = on
        peaks = np.zeros((max(3, (minutes + 4) // 5), self.st.n))
        self.tstep, self.ptr = rollout(
            minutes,
            STEPS_PER_MIN,
            DURATION_MIN * STEPS_PER_MIN,
            self.controls.staff,
            int((self.staff_since + STAFF_DELAY_MIN) * STEPS_PER_MIN),
            peaks,
            *self._args(),
        )
        return peaks

    # ---- audit and results
    def audit(self):
        """Every passenger must be in exactly one explained state, and zone counts must match the ledger."""
        st = self.st
        counts = np.bincount(self.pcell[self.pstat == INSIDE], minlength=st.n).astype(float)
        spawned = int((self.pstat != NOT_YET).sum())
        parts = dict(
            inside=int((self.pstat == INSIDE).sum()),
            boarded=int((self.pstat == BOARDED).sum()),
            left_station=int((self.pstat == EXITED).sum()),
            not_yet=int((self.pstat == NOT_YET).sum()),
        )
        out = self.pstat == EXITED
        dep = self.pkind < ARRIVING
        reasons = dict(
            arrived_and_left=int((out & ~dep).sum()),
            missed_train=int((out & dep & (self.pout == OUT_MISSED)).sum()),
            no_space=int((out & dep & (self.pout == OUT_NO_SPACE)).sum()),
            unexplained=int((out & dep & (self.pout == 0)).sum()),
        )
        inside_cells = st.kind != 0
        ok = (
            np.allclose(counts[inside_cells], self.N[inside_cells])
            and spawned == self.ptr
            and parts["inside"] + parts["boarded"] + parts["left_station"] == spawned
            and reasons["unexplained"] == 0
        )
        return dict(ok=bool(ok), spawned=spawned, **parts, **reasons)

    def metrics(self):
        dep = self.pkind < ARRIVING
        m = self.st.monitored
        came = self.pstat != NOT_YET
        return dict(
            peak_density=float(self.peak[m].max()),
            danger_person_min=float(self.pm_d[m].sum()),
            warning_person_min=float(self.pm_w[m].sum()),
            people_exposed=int(self.pexp.sum()),
            missed_trains=int((dep & (self.pout == OUT_MISSED)).sum()),
            no_space=int((dep & (self.pout == OUT_NO_SPACE)).sum()),
            wait_min=float((self.ptq[came] + self.pth[came]).mean() / 60) if came.any() else 0.0,
            passengers=int(came.sum()),
        )
