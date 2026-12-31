"""One objective shared by simulation search and RL, so the comparison between them is fair. Weights are assumed."""

import numpy as np

from ..sim.core import OUT_MISSED

WEIGHTS = dict(danger=1.0, warning=0.25, missed=3.0, waiting=0.05, change=5.0)


def tally(sim):
    m = sim.st.monitored
    return np.array(
        [
            sim.pm_d[m].sum(),
            sim.pm_w[m].sum(),
            float((sim.pout == OUT_MISSED).sum()),
            float(sim.ptq.sum() + sim.pth.sum()) / 60,
        ]
    )


def cost(before, after, changed):
    d, w, miss, wait = after - before
    return (
        WEIGHTS["danger"] * d
        + WEIGHTS["warning"] * w
        + WEIGHTS["missed"] * miss
        + WEIGHTS["waiting"] * wait
        + WEIGHTS["change"] * float(changed)
    )
