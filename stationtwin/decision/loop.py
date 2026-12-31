"""One simulated evening under one policy: station -> cameras -> twin -> forecast -> policy -> shield -> station."""

import time
from collections import deque
from dataclasses import dataclass
from typing import Any

import numpy as np

from ..safety.actions import execute
from ..safety.monitor import SafetyMonitor
from ..safety.shield import Belief, Shield
from ..sensing.sensors import CameraCounts
from ..sensing.twin import TwinEnsemble
from ..sim.model import StationSim

MEMBERS = 3  # twins in the ensemble; 5 gave no further gain in the pilot
HIST = 10  # minutes of estimated history given to the forecasters


@dataclass
class Context:
    belief: Belief
    forecast: Any  # a Forecast, or None for policies that do not use one
    shield: Shield
    twin: TwinEnsemble
    history: np.ndarray  # [HIST, cells] estimated density
    real: Any = None  # only the oracle upper bound may read this


class Evening:
    def __init__(
        self,
        scenario,
        seed,
        forecaster=None,
        behaviour=None,
        keep=False,
        members=MEMBERS,
        faulty=None,
        camera_error=1.0,
        camera_loss=0.0,
    ):
        self.real = StationSim(scenario, seed, behaviour)
        self.cam = CameraCounts(
            self.real.st,
            seed,
            faulty=scenario == "faulty_sensors" if faulty is None else faulty,
            error_scale=camera_error,
            loss=camera_loss,
        )
        self.monitor = SafetyMonitor(self.real)
        self.twin = TwinEnsemble(self.real, members)
        self.shield = Shield()
        self.fc = forecaster
        self.hist = deque([np.zeros(self.real.st.n)] * HIST, maxlen=HIST)
        self.raw = np.zeros(self.real.st.n)
        self.events = []
        self.keep = keep
        self.trace = []
        self.decision_ms = []
        self.ctx: Any = None
        self.changes = 0

    @property
    def done(self):
        return self.real.done

    def observe(self):
        """Advance the station one minute and update everything the system knows."""
        r = self.real
        r.step()
        z = self.cam.read(r)
        self.raw = np.where(np.isnan(z), self.raw, z)
        est = self.twin.update(r, z)
        est = np.where(r.st.kind == 0, 0, est)
        self.hist.append(est)
        t = r.minute * 60
        b = Belief(
            r.minute,
            est,
            est.copy(),
            r.controls,
            r.closed_fob,
            self.twin.missing,
            0.0,
            self.twin.sim.pending_change() is not None,
            bool(((r.tarr <= t) & (r.tdep > t + 60) & ~np.isin(np.arange(len(r.tdep)), list(r.held))).any()),
        )
        self.ctx = Context(b, None, self.shield, self.twin, np.array(self.hist), r)
        if self.fc is not None:
            f = self.fc(self.ctx)
            self.ctx.forecast = f
            b.upper = np.maximum(est, f.upper[:2].max(0))
            b.uncertainty = f.width
        return self.ctx

    def act(self, action, source="policy"):
        a, blocked = self.shield.filter(action, self.ctx.belief, source)
        answer = execute(self.real, a)
        if a != "noop":
            self.changes += 1
            self.events.append((self.real.minute, a, source, answer))
        return a, blocked, answer

    def minute(self, policy):
        ctx = self.observe()
        t0 = time.perf_counter()
        forced, why = self.shield.forced(ctx.belief)
        if forced:
            truth = self.real.density
            self.shield.commit(forced, ctx.belief)
            execute(self.real, forced)
            self.changes += 1
            self.monitor.after_action(forced, True, ctx.belief.density, truth)
            self.events.append((self.real.minute, forced, "safety layer", None))
            a = forced
        else:
            a = self.act(policy.decide(ctx))[0]
            self.monitor.after_action(a, False, ctx.belief.density, self.real.density)
        self.decision_ms.append((time.perf_counter() - t0) * 1e3)
        if self.keep:
            f = ctx.forecast
            self.trace.append(
                dict(
                    true=self.real.density.copy(),
                    est=ctx.belief.density,
                    raw=self.raw / self.real.st.area,
                    fc=None if f is None else np.stack([f.lower, f.median, f.upper]),
                    action=a,
                )
            )
        return a

    def run(self, policy):
        while not self.done:
            self.minute(policy)
        m = self.real.metrics()
        if not self.real.audit()["ok"]:
            raise RuntimeError("Passenger ledger does not balance")
        m.update(
            minutes_over_limit=self.over_minutes(),
            actions=self.changes,
            blocked=len(self.shield.log),
            decision_ms=float(np.mean(self.decision_ms)),
            decision_ms_p95=float(np.quantile(self.decision_ms, 0.95)),
            **self.monitor.summary(),
        )
        return m

    def over_minutes(self):
        return float(self.real.minutes_over)
