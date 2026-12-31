"""Baselines and the forecast-triggered rule. The reactive rule and the forecast rule run the *same* playbook with
the same tuning; the only difference is which density they look at. That isolates the value of the forecast.
"""

import numpy as np

from ..safety.actions import apply
from ..sim.station import build_station


class NoAction:
    name = "no_action"
    needs_forecast = False

    def decide(self, ctx):
        return "noop"


class Playbook:
    """Threshold rule. `signal(ctx)` returns the density per cell that is compared with the trigger level."""

    needs_forecast = False

    def __init__(self, trigger=4.0, release_gap=1.5, name="reactive_limit", order="reroute"):
        self.order = order  # "reroute" first, "stagger" first, or "gentle" (no rerouting, no entry pause)
        self.on, self.off, self.name = trigger, max(0.5, trigger - release_gap), name
        self.quiet = 0
        st = build_station()
        self.st = st
        self.watch = st.monitored

    def signal(self, ctx):
        return ctx.belief.density

    def candidates(self, cell, ctx):
        st = self.st
        k = int(st.fob[cell])
        if k:
            o = 3 - k
            conc = st.names[cell].endswith("c")
            first = (
                ["stagger_on", f"reroute_fob{o}"]
                if ctx.belief.pending_change
                else [f"reroute_fob{o}", "stagger_on"]
            )
            out = first + [f"staff_fob{k}", "hold_on"]
            if ctx.belief.pending_change:
                out.insert(0, "ask_keep_platform")
            if conc:
                out += ["entry_slow", "entry_pause"]
            else:
                out += ["ask_train_hold", "entry_slow"]
            return self.arrange(out)
        if st.names[cell] in ("GATE", "CONC", "FORE", "HOLD", "RENT"):
            return self.arrange(["hold_on", "entry_slow", "stagger_on", "entry_pause"])
        return self.arrange(["entry_slow", "hold_on", "ask_train_hold", "entry_pause"])

    def arrange(self, actions):
        if self.order == "gentle":
            actions = [a for a in actions if not a.startswith("reroute") and a != "entry_pause"]
        if self.order in ("stagger", "gentle"):
            actions = [a for a in ("ask_keep_platform", "stagger_on") if a in actions] + [
                a for a in actions if a not in ("ask_keep_platform", "stagger_on")
            ]
        return actions

    def decide(self, ctx):
        s = self.signal(ctx)
        b = ctx.belief
        order = self.watch[np.argsort(-s[self.watch])]
        hot = [c for c in order if s[c] >= self.on]
        if hot:
            self.quiet = 0
            for cell in hot[:3]:
                for a in self.candidates(cell, ctx):
                    if a == "entry_slow" and b.controls.entry < 1:
                        continue  # never relax entry while something is crowded
                    if ctx.shield.check(a, b)[0]:
                        return a
            return "noop"
        self.quiet = self.quiet + 1 if s[self.watch].max() < self.off else 0
        if self.quiet >= 3:
            for a in ("entry_open", "reroute_off", "oneway_off", "hold_off", "stagger_off"):
                if apply(b.controls, a) != b.controls and ctx.shield.check(a, b)[0]:
                    return a
        return "noop"


class ForecastPlaybook(Playbook):
    """Same playbook, triggered by the forecast instead of by the present."""

    needs_forecast = True

    def __init__(self, trigger=4.0, horizon=10, use_uncertainty=True, name="forecast_rule", **kw):
        super().__init__(trigger, name=name, **kw)
        self.h, self.unc = horizon, use_uncertainty

    def signal(self, ctx):
        f = ctx.forecast
        i = [j for j, h in enumerate(f.horizons) if h <= self.h]
        q = f.upper if self.unc else f.median
        return np.maximum(ctx.belief.density, q[i].max(0))


class Preventive:
    """Fixed measure: announce platforms coach by coach all evening. Optionally another policy acts on top of it."""

    def __init__(self, inner=None, name="always_stagger"):
        self.inner, self.name, self.needs_forecast = inner, name, inner is not None and inner.needs_forecast

    def decide(self, ctx):
        if not ctx.belief.controls.stagger and ctx.shield.check("stagger_on", ctx.belief)[0]:
            return "stagger_on"
        a = self.inner.decide(ctx) if self.inner else "noop"
        return "noop" if a == "stagger_off" else a
