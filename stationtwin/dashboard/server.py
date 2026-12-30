"""Operator dashboard. Run: python -m stationtwin.dashboard  ->  http://localhost:8000

One simulated evening is shown twice: with the operator's decisions, and a shadow copy where nobody acts.
"""
import os
import threading
from pathlib import Path
import numpy as np
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from ..config import limits_table, limit
from ..decision.loop import Evening
from ..decision.search import SearchPolicy
from ..explain.engine import OllamaLLM, explain
from ..forecast.models import load
from ..safety.actions import ACTIONS, LABELS, execute
from ..sim.demand import SCENARIOS, SCENARIO_LABELS
from ..sim.model import StationSim

HERE = Path(__file__).parent
app = FastAPI(title="Station Twin")
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
LOCK = threading.Lock()


class Session:
    def __init__(self, scenario="platform_change", seed=70_001):
        self.scenario, self.seed = scenario, seed
        self.ev = Evening(scenario, seed, FORECASTER); self.shadow = StationSim(scenario, seed)
        self.policy = SearchPolicy(); self.pending = None; self.log = []; self.series = []; self.ctx = None; self.snooze = {}
        self.step(30)

    def step(self, minutes=1, auto=False):
        for _ in range(minutes):
            if self.ev.done:
                break
            self.ctx = ctx = self.ev.observe(); self.shadow.step(); r = self.ev.real
            forced, why = ctx.shield.forced(ctx.belief)
            if forced:
                ctx.shield.commit(forced, ctx.belief); execute(r, forced); ctx.belief.controls = r.controls; self.note(forced, "Safety layer", why)
            a = self.policy.decide(ctx)
            if a != "noop" and self.snooze.get(a, -99) > r.minute:
                a = "noop"
            self.pending = None
            if a != "noop":
                e = explain(ctx, a, self.policy.table, LLM)
                n = dict((x, v) for x, v, _ in self.policy.table)
                self.pending = dict(action=a, label=LABELS[a], explanation=e, options=[
                    dict(action=x, label=LABELS[x], harm=round(v), full=bool(f)) for x, v, f in self.policy.table[:5]] +
                    ([dict(action="noop", label=LABELS["noop"], harm=round(n["noop"]), full=True)] if "noop" not in [t[0] for t in self.policy.table[:5]] else []))
            m = r.st.monitored
            self.series.append(dict(minute=int(r.minute), est=np.round(ctx.belief.density, 2).tolist(), shadow_max=round(float(self.shadow.density[m].max()), 2),
                                    with_max=round(float(r.density[m].max()), 2)))
            if auto and self.pending:
                self.decide(self.pending["action"], "Automatic approval")
        return self.state()

    def note(self, action, who, detail=""):
        self.log.insert(0, dict(minute=int(self.ev.real.minute), label=LABELS[action], who=who, detail=detail))

    def decide(self, action, who="Operator"):
        ctx = self.ctx; done, blocked, answer = self.ev.act(action, who); ctx.belief.controls = self.ev.real.controls
        if blocked:
            self.note(action, "Blocked by safety layer", blocked[1]); return False, blocked[1]
        reply = {True: "Operations agreed", False: "Operations refused", None: ""}[answer]
        self.note(action, who, reply); self.pending = None
        return True, reply

    def reject(self):
        if self.pending:
            a = self.pending["action"]; self.snooze[a] = self.ev.real.minute + 5; self.note(a, "Rejected by operator", "Not suggested again for 5 minutes"); self.pending = None

    def whatif(self, action):
        """Roll the digital twin 15 minutes ahead with and without one action. The station itself is untouched."""
        ctx = self.ctx; ok, rule, why = ctx.shield.check(action, ctx.belief); out = dict(allowed=ok, reason=why, label=LABELS[action])
        for k, a in (("without", "noop"), ("with", action)):
            s = ctx.twin.sim.future_copy(15); s.controls = ctx.belief.controls; pm = s.pm_d.sum(); execute(s, a); top = []; peak = np.zeros(s.st.n)
            for _ in range(15):
                s.part(12); d = np.where(s.st.kind == 0, 0, s.density); peak = np.maximum(peak, d); top.append(round(float(d.max()), 2))
            c = int(peak.argmax()); out[k] = dict(curve=top, peak=round(float(peak.max()), 1), zone=s.st.labels[c], danger_person_min=round(float(s.pm_d.sum() - pm)))
        return out

    def state(self):
        r, ctx = self.ev.real, self.ctx; f, b, c = ctx.forecast, ctx.belief, r.controls; st = r.st; m = st.monitored; t = r.minute
        hot = [int(i) for i in m[np.argsort(-np.maximum(b.density, f.upper.max(0))[m])] if max(b.density[i], f.upper[:, i].max()) >= limit("warning_density")][:5]
        alerts = [dict(cell=st.names[i], zone=st.labels[i], now=round(float(b.density[i]), 1), level="danger" if b.density[i] >= limit("danger_density") else "forecast"
                       if f.upper[:, i].max() >= limit("danger_density") else "watch", forecast=round(float(f.median[:, i].max()), 1), high=round(float(f.upper[:, i].max()), 1),
                       minutes=int(f.horizons[int(f.upper[:, i].argmax())])) for i in hot]
        trains = []
        for k, x in enumerate(self.ev.twin.sim.plan):
            arr, dep = r.tarr[k] / 60, r.tdep[k] / 60
            if -1 <= dep - t <= 60:
                known = self.ev.twin.sim.tplat_new[k]
                trains.append(dict(id=f"T{k + 1:02d}", platform=int(r.tplat[k]) + 1, moving_to=int(known) + 1 if known >= 0 else None, arrives=round(arr), departs=round(dep),
                                   here=bool(arr <= t < dep), load=x["reserved"] + x["waitlisted"], late=int(x.get("delayed", 0))))
        pc = ctx.twin.sim.pending_change()
        met = lambda s: dict(danger_person_min=round(float(s.pm_d[m].sum())), exposed=int(s.pexp.sum()), minutes_over=int(s.minutes_over), missed=int(((s.pout == 1)).sum()))
        return dict(minute=int(t), done=self.ev.done, scenario=self.scenario, scenario_label=SCENARIO_LABELS[self.scenario], seed=self.seed, closed_fob=r.closed_fob,
                    now=np.round(b.density, 2).tolist(), forecast=dict(horizons=list(f.horizons), lower=np.round(f.lower, 2).tolist(), median=np.round(f.median, 2).tolist(), upper=np.round(f.upper, 2).tolist()),
                    shadow=np.round(self.shadow.density, 2).tolist(), alerts=alerts, trains=sorted(trains, key=lambda x: x["departs"])[:7], pending=self.pending, log=self.log[:30],
                    controls=dict(entry=c.entry, hold=c.hold, oneway=c.oneway, reroute=c.reroute, stagger=c.stagger, staff=c.staff), blind=bool(ctx.shield.blind(b)),
                    sensors_missing=round(float(b.missing), 2), missing_cells=[st.names[i] for i in m if not ctx.twin.trust[i]], platform_change=None if pc is None else dict(train=f"T{pc[0] + 1:02d}", announced_in=round(pc[1] - t)),
                    allowed={a: ctx.shield.check(a, b)[0] for a in ACTIONS if a != "noop"}, series=self.series[-60:], with_actions=met(r), without_actions=met(self.shadow))


FORECASTER = load()
LLM = OllamaLLM(os.environ["OLLAMA_MODEL"]) if os.environ.get("OLLAMA_MODEL") else None
S = Session()


class Start(BaseModel):
    scenario: str = "platform_change"
    seed: int = 70_001


class Step(BaseModel):
    minutes: int = 1
    auto: bool = False


class Act(BaseModel):
    action: str


@app.get("/")
def index():
    return FileResponse(HERE / "static/index.html")


@app.get("/api/layout")
def layout():
    st = S.ev.real.st
    return dict(names=st.names, labels=st.labels, area=st.area.tolist(), kind=st.kind.tolist(), scenarios=SCENARIO_LABELS,
                actions=[dict(id=a, label=LABELS[a]) for a in ACTIONS if a != "noop"], limits=limits_table(), forecaster=FORECASTER.name, explainer=LLM.name if LLM else "template")


@app.get("/api/state")
def state():
    with LOCK:
        return S.state()


@app.post("/api/start")
def start(x: Start):
    global S
    if x.scenario not in SCENARIOS or not 0 <= x.seed < 10 ** 6:
        raise HTTPException(422, "Unknown scenario, or seed outside 0 to 999999")
    with LOCK:
        S = Session(x.scenario, x.seed); return S.state()


@app.post("/api/step")
def step(x: Step):
    with LOCK:
        return S.step(max(1, min(30, x.minutes)), x.auto)


def _known(a):
    if a not in ACTIONS:
        raise HTTPException(422, "Unknown action")


@app.post("/api/approve")
def approve(x: Act):
    _known(x.action)
    with LOCK:
        ok, detail = S.decide(x.action); return dict(ok=ok, detail=detail, state=S.state())


@app.post("/api/reject")
def reject():
    with LOCK:
        S.reject(); return S.state()


@app.post("/api/whatif")
def whatif(x: Act):
    _known(x.action)
    with LOCK:
        return S.whatif(x.action)
