"""The independent monitor compares orders with the true crowd. No hard rule may ever break, even when half the cameras lie."""

import numpy as np
import pytest

from stationtwin.decision.loop import Evening
from stationtwin.safety.actions import ACTIONS
from stationtwin.safety.monitor import HARD_RULES
from stationtwin.sim.demand import perturbed_behaviour


class Reckless:
    """Presses a random button every minute."""

    def __init__(self, seed):
        self.r = np.random.default_rng(seed)

    def decide(self, ctx):
        return str(self.r.choice(ACTIONS))


CASES = [
    ("festival", dict(), dict()),
    ("fob_closed", dict(demand=1.6), dict(faulty=True)),
    ("platform_change", dict(stair_cap=0.7), dict(camera_loss=0.6)),
    ("long_delay", dict(comply=0.1, stagger_comply=0.0), dict(camera_error=3.0)),
]


@pytest.mark.parametrize(
    "scenario,behaviour,cameras",
    CASES,
    ids=["ordinary", "busy_faulty_closed", "cameras_lost", "cameras_wrong"],
)
def test_no_hard_rule_breaks_under_a_reckless_operator(scenario, behaviour, cameras):
    for seed in (3, 4):
        m = Evening(scenario, seed, None, perturbed_behaviour(seed, **behaviour), **cameras).run(
            Reckless(seed)
        )
        broken = {k: m[f"viol_{k}"] for k in HARD_RULES if m[f"viol_{k}"]}
        assert not broken, broken
        assert m["actions"] > 5
