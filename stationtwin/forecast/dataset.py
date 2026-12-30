"""Training data. The target is counterfactual: what would the station's density be over the next 15 minutes if
the controls stayed exactly as they are now? Learning from the futures that were actually controlled would teach
the model that alarms fix themselves."""
import argparse
import numpy as np
from joblib import Parallel, delayed
from ..config import ROOT
from ..decision.loop import Evening
from ..decision.rules import NoAction, Playbook
from ..safety.actions import ACTIONS
from ..sim.demand import SCENARIOS, perturbed_behaviour
from .base import rollout_peaks
from .features import featurize

OUT = ROOT / "data/generated"
SPLITS = dict(train=10_000, calib=20_000, test=30_000)


class Explorer:
    """Random allowed actions now and then, so the models see every control in use."""

    def __init__(self, seed):
        self.r = np.random.default_rng(seed)

    def decide(self, ctx):
        return str(self.r.choice(ACTIONS)) if self.r.random() < .15 else "noop"


def one_run(i, base, every=1):
    seed = base + i; sc = SCENARIOS[i % len(SCENARIOS)]
    policy = [NoAction(), Explorer(seed), Playbook(float(np.random.default_rng(seed).uniform(1.5, 4)))][(i // len(SCENARIOS)) % 3]
    e = Evening(sc, seed, behaviour=perturbed_behaviour(seed)); X, Y, T = [], [], []
    while not e.done:
        e.minute(policy)
        if e.real.minute >= 10 and e.real.minute <= 225 and int(e.real.minute) % every == 0:
            e.ctx.belief.controls = e.real.controls                      # controls after this minute's action
            e.twin.sim.controls = e.real.controls
            X.append(featurize(e.ctx)); Y.append(rollout_peaks(e.real.future_copy(15)).T); T.append(e.real.minute)
    m = e.real.st.monitored
    return np.array(X, np.float32)[:, m], np.array(Y, np.float32)[:, m], np.full(len(T), i % len(SCENARIOS)), np.full(len(T), seed)


def build(split, runs, jobs=-1, every=1):
    OUT.mkdir(parents=True, exist_ok=True)
    R = Parallel(jobs)(delayed(one_run)(i, SPLITS[split], every) for i in range(runs))
    X, Y, s, g = (np.concatenate([r[k] for r in R]) for k in range(4))
    np.savez(OUT / f"{split}.npz", X=X, Y=Y, scenario=s, seed=g)
    print(split, runs, "runs", X.shape, "share of cells at or above 4/m2:", round(float((Y >= 4).mean()), 4))


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--train", type=int, default=630); p.add_argument("--calib", type=int, default=105)
    p.add_argument("--test", type=int, default=210); a = p.parse_args()
    for k in SPLITS:
        build(k, getattr(a, k))
