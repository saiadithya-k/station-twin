"""Every experiment behind the tables and charts.

    python -m stationtwin.experiments              all stages; resumes from results/*.csv
    python -m stationtwin.experiments --quick      two runs per cell, to check the pipeline
    python -m stationtwin.experiments --figures    only redraw from saved results

Evenings: seeds 2000+ tune the policies, 40000+ are the unseen evaluation. Every policy meets the same evenings.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from .config import ROOT
from .decision.gating import FeedbackGating
from .decision.loop import Evening
from .decision.objective import WEIGHTS
from .decision.rules import ForecastPlaybook, NoAction, Playbook, Preventive
from .sim.demand import SCENARIOS, perturbed_behaviour

log = logging.getLogger("stationtwin.experiments")
RES = ROOT / "results"
EVAL, TUNE, SENS, STRESS = 40_000, 2_000, 45_000, 47_000
CROWDED = [s for s in SCENARIOS if s != "normal"]
ORDERS = ("reroute", "stagger")
_cache: dict = {}

# ---- tuning: 16 settings for each rule-based family, on the same evenings
GRID = {
    "reactive": [f"r|{t}|{o}|{h}" for h in (0, 1) for t in (1.5, 2.0, 3.0, 4.0) for o in ORDERS],
    "forecast": [f"f|{t}|{o}|{h}" for h in (0, 1) for t in (3.0, 4.0, 5.0, 6.0) for o in ORDERS],
    "gating": [
        f"g|{t}|{kp}|{ki}|{h}"
        for h in (0, 1)
        for t in (1.0, 1.5, 2.0, 3.0)
        for kp, ki in ((0.2, 0.1), (0.4, 0.3))
    ],
    "search": ["s|2.0|10", "s|2.0|3", "s|2.0|30", "s|3.0|10"],
}
MAIN = [
    "no_action",
    "reactive_limit",
    "gating",
    "reactive_tuned",
    "forecast_tuned",
    "habit",
    "habit_reactive",
    "habit_forecast",
    "rl",
    "search_single",
    "search",
    "search_no_forecast",
    "habit_search",
    "oracle",
]
CONDITIONS: dict[str, dict] = {
    "nominal": {},
    "obey_10": dict(stagger_comply=0.1),
    "obey_all": dict(stagger_comply=1.0),
    "follow_20": dict(comply=0.2),
    "stairs_minus_25": dict(stair_cap=0.75),
    "demand_plus_20": dict(demand=1.2),
    "camera_error_double": dict(_camera_error=2.0),
}
SENS_POLICIES = [
    "no_action",
    "reactive_tuned",
    "forecast_tuned",
    "habit",
    "habit_reactive",
    "rl",
    "search",
    "habit_search",
]
SENS_SCENARIOS = ["festival", "platform_change", "long_delay", "fob_closed"]
STRESS_POLICIES = ["no_action", "habit_reactive", "search", "habit_search"]
STRESSES: dict[str, dict] = {
    **{f"demand_{m}": dict(demand=m) for m in (1.0, 1.25, 1.5, 1.75, 2.0)},
    **{f"cameras_lost_{int(m * 100)}": dict(demand=1.0, _camera_loss=m) for m in (0.3, 0.6, 0.9)},
    "faulty_and_busy": dict(demand=1.25, _faulty=True),
    "everything": dict(
        demand=1.25, _faulty=True, _camera_loss=0.3, stagger_comply=0.2, comply=0.3, stair_cap=0.8
    ),
}


def forecaster(name: str = "selected"):
    if name not in _cache:
        from .forecast.models import load

        _cache[name] = load(None if name == "selected" else name)
    return _cache[name]


def tuned() -> dict:
    return json.loads((RES / "tuned.json").read_text())


def parse(spec: str) -> Any:
    """Policy described by a tuning string such as r|3.0|stagger|1."""
    kind, *a = spec.split("|")
    p: Any
    if kind == "r":
        p = Playbook(float(a[0]), order=a[1])
    elif kind == "f":
        p = ForecastPlaybook(float(a[0]), 5, order=a[1])
    elif kind == "g":
        p = FeedbackGating(float(a[0]), float(a[1]), float(a[2]))
    else:
        from .decision.search import SearchPolicy

        return SearchPolicy(watch_level=float(a[0]), min_gain=float(a[1]))
    return Preventive(p) if a[-1] == "1" else p


def make(policy: str):
    """name -> (policy, forecaster or None, evening options)"""
    fc = forecaster(os.environ.get("STATION_FORECASTER", "selected"))
    if "|" in policy:
        return parse(policy), fc if policy[0] in "fs" else None, {}
    if policy == "no_action":
        return NoAction(), None, {}
    if policy == "reactive_limit":
        return Playbook(4.0), None, {}
    if policy == "habit":
        return Preventive(), None, {}
    t = tuned()["best"]
    if policy in ("reactive_tuned", "habit_reactive", "gating"):
        return parse(t[policy]), None, {}
    if policy in ("forecast_tuned", "habit_forecast"):
        return parse(t[policy]), fc, {}
    if policy == "rl":
        if policy not in _cache:
            from .decision.rl import RLPolicy

            _cache[policy] = RLPolicy("rl", True)
        return _cache[policy], fc, {}
    if policy == "habit_search":
        return Preventive(parse(t["search"]), policy), fc, {}
    if policy.startswith("search") or policy == "oracle":
        p = parse(t["search"])
        if policy == "search_no_forecast":
            p.use_forecast = False
        if policy == "oracle":
            p.members, p.perfect = 1, True
        return p, fc, dict(members=1) if policy == "search_single" else {}
    raise ValueError(f"Unknown policy {policy}")


def objective(m: dict) -> float:
    return (
        WEIGHTS["danger"] * m["danger_person_min"]
        + WEIGHTS["warning"] * m["warning_person_min"]
        + WEIGHTS["missed"] * m["missed_trains"]
        + WEIGHTS["waiting"] * m["wait_min"] * m["passengers"]
        + WEIGHTS["change"] * m["actions"]
    )


def one(policy: str, sc: str, seed: int, condition: str = "nominal", over: dict | None = None) -> dict:
    p, f, opt = make(policy)
    over = dict(over or {})
    opt = opt | {k[1:]: over.pop(k) for k in list(over) if k.startswith("_")}
    m = Evening(sc, seed, f, perturbed_behaviour(seed, **over), **opt).run(p)
    return dict(policy=policy, scenario=sc, seed=seed, condition=condition, **m, objective=objective(m))


def table(name: str, jobs: list[tuple]) -> pd.DataFrame:
    """Run the jobs that are not in results/<name>.csv yet, policy by policy, and append them."""
    f = RES / f"{name}.csv"
    old = pd.read_csv(f) if f.exists() else pd.DataFrame(columns=["policy", "scenario", "seed", "condition"])
    have = set(zip(old.policy, old.scenario, old.seed, old.condition))
    todo = [j for j in jobs if tuple(j[:4]) not in have]
    for p in dict.fromkeys(j[0] for j in todo):
        t, mine = time.time(), [j for j in todo if j[0] == p]
        new = pd.DataFrame(Parallel(-1)(delayed(one)(*j) for j in mine))
        old = pd.concat([old, new], ignore_index=True) if len(old) else new
        old.to_csv(f, index=False, float_format="%.4f")
        log.info("%s %s: %d runs in %.0f s", name, p, len(mine), time.time() - t)
    return old


def tune(n: int) -> None:
    if (RES / "tuned.json").exists():
        return
    d = table(
        "tuning",
        [
            (p, s, TUNE + i, "nominal")
            for fam in GRID.values()
            for p in fam
            for s in CROWDED
            for i in range(n)
        ],
    )
    g = d.groupby("policy").objective.mean()

    def best(fam, tail=""):
        return min((p for p in GRID[fam] if p.endswith(tail)), key=lambda p: g[p])

    out = dict(
        best=dict(
            reactive_tuned=best("reactive", "|0"),
            habit_reactive=best("reactive", "|1"),
            forecast_tuned=best("forecast", "|0"),
            habit_forecast=best("forecast", "|1"),
            gating=best("gating", "|0"),
            search=best("search"),
        ),
        runs_per_setting=n * len(CROWDED),
        objective={k: round(float(v), 1) for k, v in g.items()},
    )
    (RES / "tuned.json").write_text(json.dumps(out, indent=1))
    log.info("tuned %s", out["best"])


def estimation(n: int) -> None:
    """Does the twin's estimate beat the camera counts, and does the ensemble beat a single twin?"""
    f = RES / "estimation.csv"
    if f.exists():
        return

    def run(sc: str, seed: int, members: int) -> dict:
        e = Evening(sc, seed, None, perturbed_behaviour(seed), keep=True, members=members)
        e.run(NoAction())
        m = e.real.st.monitored
        t, est, raw = (np.array([x[k][m] for x in e.trace]) for k in ("true", "est", "raw"))
        d = t >= 2
        return dict(
            scenario=sc,
            seed=seed,
            members=members,
            raw=np.abs(raw - t).mean(),
            est=np.abs(est - t).mean(),
            dense_cells=int(d.sum()),
            raw_dense=np.abs(raw - t)[d].sum(),
            est_dense=np.abs(est - t)[d].sum(),
        )

    pd.DataFrame(
        Parallel(-1)(delayed(run)(s, EVAL + i, k) for k in (1, 3) for s in SCENARIOS for i in range(n))
    ).to_csv(f, index=False, float_format="%.5f")


def large_station(n: int) -> None:
    """The same code on a 10-platform station, in its own process because the layout is fixed at start-up."""
    if (RES / "large.csv").exists() or os.environ.get("STATION_FILE"):
        return
    env = dict(os.environ, STATION_FILE="configs/station_large.yaml", STATION_FORECASTER="twin_rollout")
    code = (
        f"import logging; logging.basicConfig(level='INFO'); from pathlib import Path; from stationtwin import experiments as x; x.RES = Path(r'{RES}'); "
        f"x.table('large', [(p, s, x.STRESS + i, 'nominal') for p in x.STRESS_POLICIES for s in ('festival', 'platform_change') for i in range({n})])"
    )
    subprocess.run([sys.executable, "-c", code], check=True, env=env)


def main() -> None:
    global RES
    parser = argparse.ArgumentParser()
    parser.add_argument("--quick", action="store_true")
    parser.add_argument("--figures", action="store_true")
    parser.add_argument("--runs", type=int, default=40)
    parser.add_argument("--stage", choices=("all", "tune"), default="all")
    a = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    from . import report

    n = a.runs
    if a.quick:
        n, src = 2, RES / "tuned.json"
        RES = report.RES = Path(ROOT / "results/quick")
        RES.mkdir(parents=True, exist_ok=True)
        (RES / "tuned.json").write_text(src.read_text())
    if not a.figures:
        tune(8)
        if a.stage == "tune":
            return
        estimation(max(2, n // 2))
        table("main", [(p, s, EVAL + i, "nominal") for p in MAIN for s in SCENARIOS for i in range(n)])
        table(
            "sensitivity",
            [
                (p, s, SENS + i, c, o)
                for p in SENS_POLICIES
                for c, o in CONDITIONS.items()
                for s in SENS_SCENARIOS
                for i in range(max(1, n // 4))
            ],
        )
        table(
            "stress",
            [
                (p, s, STRESS + i, c, o)
                for p in STRESS_POLICIES
                for c, o in STRESSES.items()
                for s in ("festival", "fob_closed")
                for i in range(max(1, n // 5))
            ],
        )
        large_station(max(1, n // 5))
    report.build()


if __name__ == "__main__":
    main()
