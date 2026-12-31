"""Step 9: every table and chart in the README and report.

    python -m stationtwin.experiments            # everything, resumes where it stopped
    python -m stationtwin.experiments --quick    # 3 runs per scenario, to check the pipeline
    python -m stationtwin.experiments --figures  # only redraw from saved results

Seeds: 2000s tune the thresholds, 40000s are the unseen evaluation runs. Every policy meets the same evenings.
"""
import argparse
import json
import time
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from .config import ROOT, limit
from .decision.loop import Evening
from .decision.objective import WEIGHTS
from .decision.rules import ForecastPlaybook, NoAction, Playbook, Preventive
from .forecast.base import Oracle
from .sim.demand import SCENARIOS, SCENARIO_LABELS, perturbed_behaviour

RES = ROOT / "results"
EVAL, TUNE = 40_000, 2_000
TRIGGERS = (1.5, 2.0, 2.5, 3.0, 3.5, 4.0)
F_TRIGGERS = (2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0)
RUSH = [s for s in SCENARIOS if s != "normal"]
_cache = {}


def forecaster(name="selected"):
    if name == "oracle":
        return Oracle()
    if name not in _cache:
        from .forecast.models import load
        _cache[name] = load(None if name == "selected" else name)
    return _cache[name]


def tuned():
    return json.loads((RES / "tuned.json").read_text())


def make(policy):
    """name -> (policy, forecaster)"""
    if policy == "no_action":
        return NoAction(), None
    if policy == "reactive_limit":
        return Playbook(4.0), None
    if policy.startswith("tune_r_"):
        return Playbook(float(policy[7:])), None
    if policy.startswith(("tune_f_", "tune_o_", "tune_m_")):
        t, h = policy[7:].split("_"); return ForecastPlaybook(float(t), int(h), policy[5] != "m"), forecaster("oracle" if policy[5] == "o" else "selected")
    if policy == "always_stagger":
        return Preventive(), None
    t = tuned()
    if policy == "stagger_reactive":
        return Preventive(Playbook(t["reactive"]), policy), None
    if policy == "stagger_forecast":
        c = t["forecast"]; return Preventive(ForecastPlaybook(c["trigger"], c["horizon"]), policy), forecaster()
    if policy == "reactive_tuned":
        return Playbook(t["reactive"]), None
    if policy == "forecast_at_limit":          # acts when the middle forecast says the limit will be crossed within 10 minutes
        return ForecastPlaybook(4.0, 10, False, policy), forecaster()
    if policy in ("forecast_rule", "forecast_rule_no_uncertainty", "oracle_rule"):
        c = t[dict(oracle_rule="oracle", forecast_rule="forecast").get(policy, "median")]
        return (ForecastPlaybook(c["trigger"], c["horizon"], policy != "forecast_rule_no_uncertainty", policy),
                forecaster("oracle" if policy == "oracle_rule" else "selected"))
    from .decision.search import SearchPolicy
    if policy == "search":
        return SearchPolicy(), forecaster()
    if policy == "search_no_uncertainty":
        return SearchPolicy(members=1), forecaster()
    if policy in ("rl", "rl_no_forecast"):
        if policy not in _cache:
            from .decision.rl import RLPolicy
            _cache[policy] = RLPolicy(policy, policy == "rl")
        return _cache[policy], forecaster()
    raise ValueError(policy)


BEHAVIOURS = dict(
    nominal={}, low_compliance=dict(comply=.3), narrow_stairs=dict(stair_cap=.75), more_people=dict(demand=1.25),
    fast_reaction=dict(react_scale=.4),
    ignore_calls=dict(stagger_comply=.4))


def one(policy, sc, seed, behaviour="nominal"):
    import torch
    torch.set_num_threads(1)
    p, f = make(policy)
    m = Evening(sc, seed, f, perturbed_behaviour(seed, **BEHAVIOURS[behaviour])).run(p)
    m["objective"] = (WEIGHTS["danger"] * m["danger_person_min"] + WEIGHTS["warning"] * m["warning_person_min"] + WEIGHTS["missed"] * m["missed_trains"]
                      + WEIGHTS["waiting"] * m["wait_min"] * m["passengers"] + WEIGHTS["change"] * m["actions"])
    return dict(policy=policy, scenario=sc, seed=seed, behaviour=behaviour, **m)


def table(name, policies, scenarios, seeds, behaviours=("nominal",)):
    """Run what is missing and append to results/<name>.csv."""
    f = RES / f"{name}.csv"; old = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["policy", "scenario", "seed", "behaviour"])
    have = set(zip(old.policy, old.scenario, old.seed, old.behaviour))
    for p in policies:
        todo = [(p, s, d, b) for b in behaviours for s in scenarios for d in seeds if (p, s, d, b) not in have]
        if todo:
            t = time.time(); R = Parallel(-1)(delayed(one)(*x) for x in todo)
            old = pd.concat([old, pd.DataFrame(R)], ignore_index=True) if len(old) else pd.DataFrame(R)
            old.to_csv(f, index=False, float_format="%.4f"); print(name, p, len(todo), "runs", round(time.time() - t), "s", flush=True)
    return old


def tune(n):
    seeds = range(TUNE, TUNE + n); f = RES / "tuning.csv"
    if (RES / "tuned.json").exists():
        return
    pol = [f"tune_r_{t}" for t in TRIGGERS] + [f"tune_f_{t}_{h}" for t in F_TRIGGERS for h in (5, 10, 15)] + \
          [f"tune_o_{t}_{h}" for t in TRIGGERS[2:] for h in (10, 15)] + \
          [f"tune_m_{t}_{h}" for t in TRIGGERS[1:] for h in (10, 15)]
    d = table("tuning", pol, RUSH, seeds); g = d.groupby("policy").objective.mean()
    pick = lambda k: min((p for p in g.index if p.startswith(k)), key=lambda p: g[p])
    th = lambda p: dict(trigger=float(p[7:].split("_")[0]), horizon=int(p.split("_")[-1]))
    out = dict(reactive=float(pick("tune_r_")[7:]), forecast=th(pick("tune_f_")), oracle=th(pick("tune_o_")), median=th(pick("tune_m_")), runs_per_setting=n * len(RUSH),
               objective={k: round(float(v), 1) for k, v in g.items()})
    (RES / "tuned.json").write_text(json.dumps(out, indent=1)); print("tuned", {k: out[k] for k in ("reactive", "forecast", "median", "oracle")})


# ---- alarms, measured on evenings where nobody acts, so that a prevented crush cannot look like a false alarm
def alarm_run(fname, sc, seed, level):
    e = Evening(sc, seed, None if fname == "reactive" else forecaster(fname), perturbed_behaviour(seed), keep=True)
    p = NoAction()
    while not e.done:
        e.minute(p)
    m = e.real.st.monitored; T = np.array([x["true"][m] for x in e.trace])
    if fname == "reactive":
        A = np.array([x["est"][m] for x in e.trace]) >= level
    else:
        A = np.array([x["fc"][1 if level == "median" else 2][:, m].max(0) for x in e.trace]) >= limit("danger_density")
    D = T >= limit("danger_density"); ev = []
    for c in range(D.shape[1]):
        t = np.where(D[:, c])[0]
        for i in t:                                            # an event starts after 10 quiet minutes
            if not D[max(0, i - 10):i, c].any():
                a = np.where(A[max(0, i - 16):i + 1, c])[0]
                # lead = minutes since the alarm came on and stayed on (gaps up to 2 minutes allowed)
                lead = np.nan
                if len(a):
                    k = len(a) - 1; hi = i - max(0, i - 16)
                    if hi - a[k] <= 2:
                        while k > 0 and a[k] - a[k - 1] <= 3:
                            k -= 1
                        lead = hi - a[k]
                ev.append(lead)
    # alarm episodes with no danger in the following 16 minutes in that zone
    fa = n = 0
    for c in range(A.shape[1]):
        t = np.where(A[:, c])[0]; starts = [i for k, i in enumerate(t) if k == 0 or i - t[k - 1] > 5]
        for s in starts:
            n += 1; fa += not D[s:s + 17, c].any()
    ev = np.array(ev, float)
    return dict(alarm=f"{fname}:{level}", scenario=sc, seed=seed, events=len(ev), missed=int(np.isnan(ev).sum() + (ev == 0).sum()),
                lead_sum=float(np.nansum(ev)), lead_n=int((ev > 0).sum()), alarms=n, false_alarms=int(fa))


def alarms(n):
    f = RES / "alarms.csv"
    if f.exists():
        return
    jobs = [(a, sc, EVAL + i, l) for a, l in (("reactive", 4.0), ("reactive", 3.0), ("reactive", 2.0), ("last_value", "upper"), ("twin_rollout", "upper"),
                                              ("gradient_boosting", "upper"), ("gnn", "upper"), ("gradient_boosting", "median"), ("gnn", "median"))
            for sc in RUSH for i in range(n)]
    pd.DataFrame(Parallel(-1)(delayed(alarm_run)(*j) for j in jobs)).to_csv(f, index=False); print("alarms done", flush=True)


def sensors(n):
    """Step 6: does the estimate beat the raw reading?"""
    f = RES / "estimation.csv"
    if f.exists():
        return

    def run(sc, seed):
        e = Evening(sc, seed, None, perturbed_behaviour(seed), keep=True)
        while not e.done:
            e.minute(NoAction())
        m = e.real.st.monitored; T, E, R = (np.array([x[k][m] for x in e.trace]) for k in ("true", "est", "raw")); d = T >= 2
        return dict(scenario=sc, seed=seed, raw=np.abs(R - T).mean(), est=np.abs(E - T).mean(),
                    raw_dense=np.abs(R - T)[d].mean() if d.any() else np.nan, est_dense=np.abs(E - T)[d].mean() if d.any() else np.nan)
    pd.DataFrame(Parallel(-1)(delayed(run)(s, EVAL + i) for s in SCENARIOS for i in range(n))).to_csv(f, index=False, float_format="%.5f")


MAIN = ["no_action", "reactive_limit", "reactive_tuned", "forecast_at_limit", "forecast_rule", "forecast_rule_no_uncertainty", "oracle_rule",
        "rl", "rl_no_forecast", "always_stagger", "stagger_reactive", "stagger_forecast", "search", "search_no_uncertainty"]
SHIFT = ["no_action", "reactive_limit", "reactive_tuned", "forecast_rule", "always_stagger", "rl", "search"]

if __name__ == "__main__":
    a = argparse.ArgumentParser(); a.add_argument("--quick", action="store_true"); a.add_argument("--figures", action="store_true")
    a.add_argument("--runs", type=int, default=30); a = a.parse_args()
    from . import report
    if a.quick:
        RES = report.RES = ROOT / "results/quick"; RES.mkdir(parents=True, exist_ok=True)
        (RES / "tuned.json").write_text((ROOT / "results/tuned.json").read_text())
        a.runs = 3
    n = a.runs
    if not a.figures:
        sensors(n); tune(8); alarms(n)
        table("main", MAIN, SCENARIOS, range(EVAL, EVAL + n))
        table("shift", SHIFT, RUSH[:5], range(EVAL + 500, EVAL + 500 + max(3, n // 3)), [b for b in BEHAVIOURS if b != "nominal"])
    report.build()
