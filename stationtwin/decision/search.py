"""Simulation search: try every action the shield allows on copies of the digital twin and keep the cheapest."""

from dataclasses import replace

import numpy as np

from ..safety.actions import ACTIONS, execute
from .objective import cost, tally

ACCEPT = 0.5  # assumed chance that operations agree to a request


class SearchPolicy:
    needs_forecast = True

    def __init__(
        self,
        horizon=15,
        members=3,
        watch_level=2.0,
        use_forecast=True,
        min_gain=10.0,
        loop_gain=300.0,
        name="search",
    ):
        self.loop_gain = (
            loop_gain  # a one-way loop cannot be undone until the stairs clear, so it must promise much more
        )
        self.perfect = False  # upper bound only: plan on the real station itself
        self.min_gain = min_gain  # smaller expected gains are not worth disturbing people (assumed)
        self.h, self.members, self.level, self.use_forecast, self.name = (
            horizon,
            members,
            watch_level,
            use_forecast,
            name,
        )
        self.table = []

    def variants(self, ctx):
        """The futures an action is tried on. With an ensemble: one per twin. With a single twin: ways the station might differ from the twin: weaker compliance, faster reactions, narrower effective stairs."""
        sims = [ctx.real] if self.perfect else [m.sim for m in ctx.twin.members]
        if len(sims) > 1:
            return [(s, s.beh) for s in sims[: self.members]]
        b = sims[0].beh
        alt = [
            b,
            replace(b, comply=0.5, react_scale=0.75, stair_cap=0.92),
            replace(b, comply=0.85, react_scale=1.25, speed=0.94),
        ]
        return [(sims[0], x) for x in alt[: self.members]]

    def evaluate(self, ctx, action, i):
        sim, beh = self.futures[i]

        def one(a):
            key = (a, i)
            if key not in self.memo:
                s = sim.future_copy(self.h)
                s.beh = beh
                s.controls = ctx.belief.controls
                t0 = tally(s)
                execute(s, a)
                s.run_ahead(self.h)
                self.memo[key] = cost(t0, tally(s), a != "noop")
            return self.memo[key]

        j = one(action)
        return ACCEPT * j + (1 - ACCEPT) * (one("noop") + 5) if action.startswith("ask_") else j

    def decide(self, ctx):
        b = ctx.belief
        self.table = []
        self.memo = {}
        worst = max(b.density.max(), b.upper.max() if self.use_forecast else 0)
        idle = b.controls == type(b.controls)()
        if worst < self.level and (idle or int(b.minute) % 5):
            return "noop"  # nothing building up; see every five minutes if something can be undone
        allowed = [a for a in ACTIONS if ctx.shield.check(a, b)[0]]
        self.futures = self.variants(ctx)
        first = {a: self.evaluate(ctx, a, 0) for a in allowed}
        top = sorted(first, key=lambda k: first[k])[:4]
        if "noop" not in top:
            top.append("noop")
        score = {}
        for a in top:
            c = np.array([first[a]] + [self.evaluate(ctx, a, i) for i in range(1, len(self.futures))])
            score[a] = float(c.mean())
        self.table = sorted(
            ((a, float(score.get(a, first[a])), a in score) for a in allowed), key=lambda r: r[1]
        )

        def need(a):
            return (
                self.loop_gain
                if a.startswith("oneway_") and a != "oneway_off"
                else 0.0 if a == "noop" else self.min_gain
            )

        return min(score, key=lambda a: score[a] + need(a))
