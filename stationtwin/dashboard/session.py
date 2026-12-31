"""One visitor's evening: the station, its twin, the operator's decisions and a shadow copy where nobody acts."""

from __future__ import annotations

import logging
import re
import threading
import time
from collections import OrderedDict, deque
from typing import Any

import numpy as np

from ..config import limit
from ..decision.loop import Context, Evening
from ..decision.search import SearchPolicy
from ..explain.engine import explain
from ..safety.actions import ACTIONS, LABELS, execute
from ..sim.demand import SCENARIO_LABELS
from ..sim.model import StationSim

log = logging.getLogger("stationtwin.dashboard")
DEMO_SCENARIO, DEMO_SEED = "platform_change", 70_072


class ForecastWatch:
    """Monitors the forecaster while it is in use: does the 80% band still hold what happens five minutes later?"""

    def __init__(self) -> None:
        self.waiting: deque[tuple[int, np.ndarray, np.ndarray]] = deque()
        self.recent: deque[np.ndarray] = deque(maxlen=5)
        self.hits: deque[bool] = deque(maxlen=400)

    def add(self, minute: int, density: np.ndarray, lower: np.ndarray, upper: np.ndarray) -> None:
        self.recent.append(density)
        if self.waiting and self.waiting[0][0] <= minute:
            _, lo, hi = self.waiting.popleft()
            peak = np.max(self.recent, axis=0)
            busy = hi >= 1.0
            self.hits.extend(((peak >= lo - 0.15) & (peak <= hi + 0.15))[busy].tolist())
        self.waiting.append((minute + 5, lower, upper))

    def report(self) -> dict[str, Any]:
        share = float(np.mean(self.hits)) if len(self.hits) >= 30 else None
        state = "collecting" if share is None else "ok" if share >= 0.65 else "poor"
        return dict(
            checked=len(self.hits),
            inside_band=None if share is None else round(share, 2),
            target=0.8,
            state=state,
        )


class Session:
    ctx: Context

    def __init__(self, scenario: str, seed: int, forecaster: Any, llm: Any = None, warmup: int = 30) -> None:
        self.scenario, self.seed, self.llm = scenario, seed, llm
        self.lock = threading.Lock()
        self.used = time.monotonic()
        self.ev = Evening(scenario, seed, forecaster)
        self.shadow = StationSim(scenario, seed)
        self.policy = SearchPolicy()
        self.watch = ForecastWatch()
        self.pending: dict[str, Any] | None = None
        self.log: list[dict[str, Any]] = []
        self.series: list[dict[str, Any]] = []
        self.snooze: dict[str, float] = {}
        self.done_so_far: list[tuple[str, int | str]] = []  # what the visitor did, enough to repeat it
        self.step(warmup)

    # ---- an evening can be rebuilt from its number and the visitor's clicks
    def recipe(self) -> str:
        ops = ".".join(f"{kind}{value}" for kind, value in self.done_so_far)
        return f"{self.scenario}~{self.seed}~{ops}"

    def remember(self, kind: str, value: int | str = "") -> None:
        last = self.done_so_far[-1] if self.done_so_far else None
        if last and kind in "sa" and last[0] == kind:
            self.done_so_far[-1] = (kind, int(last[1]) + int(value))
        else:
            self.done_so_far.append((kind, value))

    def visitor_step(self, minutes: int, auto: bool) -> None:
        before = self.ev.real.minute
        self.step(minutes, auto)
        if moved := int(self.ev.real.minute - before):
            self.remember("a" if auto else "s", moved)

    def visitor_decide(self, action: str) -> tuple[bool, str]:
        self.remember("d", ACTIONS.index(action))
        return self.decide(action)

    def visitor_reject(self) -> None:
        if self.pending:
            self.remember("r")
        self.reject()

    # ---- time
    def step(self, minutes: int = 1, auto: bool = False) -> None:
        for _ in range(minutes):
            if self.ev.done:
                break
            self.ctx = ctx = self.ev.observe()
            self.shadow.step()
            real = self.ev.real
            f = ctx.forecast
            self.watch.add(int(real.minute), ctx.belief.density, f.lower[0], f.upper[0])
            forced, why = ctx.shield.forced(ctx.belief)
            if forced:
                ctx.shield.commit(forced, ctx.belief)
                execute(real, forced)
                ctx.belief.controls = real.controls
                self.note(forced, "Safety layer", why)
            self.recommend()
            m = real.st.monitored
            self.series.append(
                dict(
                    minute=int(real.minute),
                    est=np.round(ctx.belief.density, 2).tolist(),
                    shadow_max=round(float(self.shadow.density[m].max()), 2),
                    with_max=round(float(real.density[m].max()), 2),
                )
            )
            if auto and self.pending:
                self.decide(self.pending["action"], "Automatic approval")

    def recommend(self) -> None:
        ctx = self.ctx
        self.pending = None
        a = self.policy.decide(ctx)
        if a == "noop" or self.snooze.get(a, -99) > self.ev.real.minute:
            return
        table = self.policy.table
        shown = [t for t in table if t[2]]  # options that were tried on every twin
        self.pending = dict(
            action=a,
            label=LABELS[a],
            explanation=explain(ctx, a, table, self.llm),
            options=[dict(action=x, label=LABELS[x], harm=round(v)) for x, v, _ in shown],
        )

    # ---- operator
    def note(self, action: str, who: str, detail: str = "") -> None:
        self.log.insert(
            0, dict(minute=int(self.ev.real.minute), label=LABELS[action], who=who, detail=detail)
        )

    def decide(self, action: str, who: str = "Operator") -> tuple[bool, str]:
        _, blocked, answer = self.ev.act(action, who)
        self.ctx.belief.controls = self.ev.real.controls
        if blocked:
            self.note(action, "Blocked by safety layer", blocked[1])
            return False, blocked[1]
        reply = {True: "Operations agreed", False: "Operations refused", None: ""}[answer]
        self.note(action, who, reply)
        self.pending = None
        return True, reply

    def reject(self) -> None:
        if self.pending:
            a = self.pending["action"]
            self.snooze[a] = self.ev.real.minute + 5
            self.note(a, "Rejected by operator", "Not suggested again for 5 minutes")
            self.pending = None

    def whatif(self, action: str) -> dict[str, Any]:
        """Run every twin 15 minutes ahead with and without one action. The station itself is untouched."""
        ctx = self.ctx
        ok, _, why = ctx.shield.check(action, ctx.belief)
        out: dict[str, Any] = dict(allowed=ok, reason=why, label=LABELS[action])
        for key, a in (("without", "noop"), ("with", action)):
            peaks, harm = [], []
            for member in ctx.twin.members:
                s = member.sim.future_copy(15)
                s.controls = ctx.belief.controls
                before = s.pm_d.sum()
                execute(s, a)
                peaks.append(s.run_ahead(15).max(0))
                harm.append(float(s.pm_d.sum() - before))
            mean = np.mean(peaks, axis=0)
            c = int(mean.argmax())
            tops = [round(float(p.max()), 1) for p in peaks]
            out[key] = dict(
                peak=round(float(mean.max()), 1),
                low=min(tops),
                high=max(tops),
                zone=ctx.twin.st.labels[c],
                danger_person_min=round(float(np.mean(harm))),
            )
        return out

    # ---- everything the page needs
    def state(self) -> dict[str, Any]:
        real, ctx = self.ev.real, self.ctx
        f, b, c, st = ctx.forecast, ctx.belief, real.controls, real.st
        m, t = st.monitored, real.minute
        change = ctx.twin.sim.pending_change()
        return dict(
            minute=int(t),
            done=self.ev.done,
            scenario=self.scenario,
            scenario_label=SCENARIO_LABELS[self.scenario],
            seed=self.seed,
            closed_fob=real.closed_fob,
            now=np.round(b.density, 2).tolist(),
            forecast=dict(
                horizons=list(f.horizons),
                lower=np.round(f.lower, 2).tolist(),
                median=np.round(f.median, 2).tolist(),
                upper=np.round(f.upper, 2).tolist(),
            ),
            shadow=np.round(self.shadow.density, 2).tolist(),
            alerts=self._alerts(),
            trains=self._trains(),
            pending=self.pending,
            log=self.log[:30],
            controls=dict(
                entry=c.entry,
                hold=c.hold,
                oneway=c.oneway,
                reroute=c.reroute,
                stagger=c.stagger,
                staff=c.staff,
            ),
            blind=bool(ctx.shield.blind(b)),
            sensors_missing=round(float(b.missing), 2),
            missing_cells=[st.names[i] for i in m if not ctx.twin.trust[i]],
            platform_change=(
                None
                if change is None
                else dict(train=f"T{change[0] + 1:02d}", announced_in=round(change[1] - t))
            ),
            allowed={a: ctx.shield.check(a, b)[0] for a in ACTIONS if a != "noop"},
            series=self.series[-60:],
            forecast_health=self.watch.report(),
            with_actions=self._score(real),
            without_actions=self._score(self.shadow),
        )

    def _score(self, s: StationSim) -> dict[str, int]:
        return dict(
            danger_person_min=round(float(s.pm_d[s.st.monitored].sum())),
            exposed=int(s.pexp.sum()),
            minutes_over=int(s.minutes_over),
            missed=int((s.pout == 1).sum()),
        )

    def _alerts(self) -> list[dict[str, Any]]:
        b, f, st = self.ctx.belief, self.ctx.forecast, self.ctx.twin.st
        worst = np.maximum(b.density, f.upper.max(0))
        order = [
            int(i)
            for i in st.monitored[np.argsort(-worst[st.monitored])]
            if worst[i] >= limit("warning_density")
        ]
        out = []
        for i in order[:5]:
            danger = limit("danger_density")
            level = (
                "danger"
                if b.density[i] >= danger
                else "forecast" if f.upper[:, i].max() >= danger else "watch"
            )
            out.append(
                dict(
                    cell=st.names[i],
                    zone=st.labels[i],
                    level=level,
                    now=round(float(b.density[i]), 1),
                    forecast=round(float(f.median[:, i].max()), 1),
                    high=round(float(f.upper[:, i].max()), 1),
                    minutes=int(f.horizons[int(f.upper[:, i].argmax())]),
                )
            )
        return out

    def _trains(self) -> list[dict[str, Any]]:
        """The board as the control room knows it, so a delay nobody has reported yet does not leak onto the page."""
        s, t = self.ev.twin.sim, self.ev.real.minute
        out = []
        for k, x in enumerate(s.plan):
            arr, dep = s.tarr[k] / 60, s.tdep[k] / 60
            if -1 <= dep - t <= 60:
                to = int(s.tplat_new[k])
                late = round(arr - (x["arr"] - x.get("delayed", 0)))
                out.append(
                    dict(
                        id=f"T{k + 1:02d}",
                        platform=int(s.tplat[k]) + 1,
                        moving_to=to + 1 if to >= 0 else None,
                        arrives=round(arr),
                        departs=round(dep),
                        here=bool(self.ev.real.tarr[k] <= t * 60 < self.ev.real.tdep[k]),
                        load=x["reserved"] + x["waitlisted"],
                        late=late,
                    )
                )
        return sorted(out, key=lambda r: r["departs"])[:7]


RECIPE = re.compile(r"([a-z_]{1,30})~(\d{1,6})~((?:[sad]\d{1,3}|r)(?:\.(?:[sad]\d{1,3}|r)){0,300})?")


def minutes_in(recipe: str) -> int:
    return sum(int(n) for n in re.findall(r"[sa](\d{1,3})", recipe.rpartition("~")[2]))


def rebuild(recipe: str, forecaster: Any, llm: Any = None) -> Session | None:
    """Repeats an evening from its recipe. Used when a visitor reaches a server that has not seen them before."""
    m = RECIPE.fullmatch(recipe)
    if not m or m[1] not in SCENARIO_LABELS:
        return None
    s = Session(m[1], int(m[2]), forecaster, llm)
    for op in (m[3] or "").split("."):
        if op == "r":
            s.visitor_reject()
        elif op[:1] == "d":
            if int(op[1:]) >= len(ACTIONS):
                return None
            s.visitor_decide(ACTIONS[int(op[1:])])
        elif op:
            s.visitor_step(int(op[1:]), op[0] == "a")
    return s


class SessionStore:
    """Keeps a limited number of visitors apart and forgets the ones who left."""

    def __init__(
        self, forecaster: Any, llm: Any = None, capacity: int = 12, idle_minutes: float = 30
    ) -> None:
        self.forecaster, self.llm, self.capacity, self.idle = forecaster, llm, capacity, idle_minutes * 60
        self.items: OrderedDict[str, Session] = OrderedDict()
        self.lock = threading.Lock()

    def get(self, sid: str, recipe: str = "") -> Session:
        """The visitor's evening. A recipe that differs from ours means another server has moved it on."""
        with self.lock:
            found = self.items.get(sid)
        if found and (not recipe or found.recipe() == recipe):
            return found
        again = rebuild(recipe, self.forecaster, self.llm) if recipe else None
        if again:
            return self.keep(sid, again)
        return found or self.start(sid, DEMO_SCENARIO, DEMO_SEED)

    def start(self, sid: str, scenario: str, seed: int) -> Session:
        return self.keep(sid, Session(scenario, seed, self.forecaster, self.llm))

    def keep(self, sid: str, s: Session) -> Session:
        with self.lock:
            now = time.monotonic()
            for k in [k for k, v in self.items.items() if now - v.used > self.idle]:
                del self.items[k]
            self.items[sid] = s
            self.items.move_to_end(sid)
            while len(self.items) > self.capacity:
                gone, _ = self.items.popitem(last=False)
                log.info("session dropped, store is full", extra=dict(session=gone[:6]))
        return s
