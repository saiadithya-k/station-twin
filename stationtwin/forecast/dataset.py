"""Training data. The target is counterfactual: what would the station's density be over the next 15 minutes if
the controls stayed exactly as they are now? Learning from the futures that were actually controlled would teach
the model that alarms fix themselves."""

import argparse

import numpy as np
from joblib import Parallel, delayed

from ..config import ROOT
from ..decision.loop import Evening
from ..decision.rules import NoAction, Playbook, Preventive
from ..safety.actions import ACTIONS
from ..sim.demand import SCENARIOS, perturbed_behaviour
from .base import rollout_peaks
from .features import featurize

OUT = ROOT / "data/generated"
SPLITS = dict(train=10_000, calib=20_000, test=30_000, shift=35_000)
SHIFTS = (
    dict(demand=1.3),
    dict(stair_cap=0.75),
    dict(react_scale=0.4),
    dict(comply=0.2, stagger_comply=0.1),
)  # conditions never trained on


class Explorer:
    """Random allowed actions now and then, so the models see every control in use."""

    def __init__(self, seed):
        self.r = np.random.default_rng(seed)

    def decide(self, ctx):
        return str(self.r.choice(ACTIONS)) if self.r.random() < 0.15 else "noop"


def one_run(i, base, every=1):
    seed = base + i
    sc = SCENARIOS[i % len(SCENARIOS)]
    rule = Playbook(float(np.random.default_rng(seed).uniform(1.5, 4)))
    policy = [NoAction(), Explorer(seed), rule, Preventive(rule)][(i // len(SCENARIOS)) % 4]
    odd = SHIFTS[(i // len(SCENARIOS)) % 4] if base == SPLITS["shift"] else {}
    e = Evening(sc, seed, behaviour=perturbed_behaviour(seed, **odd))
    X, Y, T = [], [], []
    while not e.done:
        e.minute(policy)
        if e.real.minute >= 10 and e.real.minute <= 225 and int(e.real.minute) % every == 0:
            e.ctx.belief.controls = e.real.controls  # controls after this minute's action
            X.append(featurize(e.ctx))
            Y.append(rollout_peaks(e.real.future_copy(15)).T)
            T.append(e.real.minute)
    m = e.real.st.monitored
    return (
        np.array(X, np.float32)[:, m],
        np.array(Y, np.float32)[:, m],
        np.full(len(T), i % len(SCENARIOS)),
        np.full(len(T), seed),
    )


def build(split, runs, jobs=-1, every=1):
    OUT.mkdir(parents=True, exist_ok=True)
    R = Parallel(jobs)(delayed(one_run)(i, SPLITS[split], every) for i in range(runs))
    X, Y, s, g = (np.concatenate([r[k] for r in R]) for k in range(4))
    np.savez(OUT / f"{split}.npz", X=X, Y=Y, scenario=s, seed=g)
    print(split, runs, "runs", X.shape, "share of cells at or above 4/m2:", round(float((Y >= 4).mean()), 4))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--train", type=int, default=560)
    p.add_argument("--calib", type=int, default=105)
    p.add_argument("--test", type=int, default=175)
    p.add_argument("--shift", type=int, default=84)
    a = p.parse_args()
    for k in SPLITS:
        build(k, getattr(a, k))
