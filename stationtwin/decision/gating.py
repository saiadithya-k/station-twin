"""Published baseline: feedback gating of pedestrian inflow.

Control law from Molyneaux, Scarinci and Bierlaire (hEART 2018), equation 1:
    q(k) = q(k-1) - Kp [rho(k) - rho(k-1)] + Ki [target - rho(k)]
There the gates stand at a platform access and density is measured in the zone behind them. Here the controlled inflow
is station entry and the measured zone is the more crowded concourse landing. Two adaptations are needed and stated in
the report: q is a share of full entry instead of people per second, and it is rounded to the three entry levels that
the safety layer allows. The paper gives no gain values, so gains and target are tuned like every other policy's.
"""

from __future__ import annotations

import numpy as np

from ..safety.actions import apply
from ..sim.station import build_station


class FeedbackGating:
    needs_forecast = False
    name = "feedback_gating"

    def __init__(self, target: float = 2.0, kp: float = 0.2, ki: float = 0.1):
        self.target, self.kp, self.ki = target, kp, ki
        self.q, self.last = 1.0, 0.0
        st = build_station()
        self.zone = [st.ix("A1c"), st.ix("A2c")]

    def decide(self, ctx) -> str:
        rho = float(np.max(ctx.belief.density[self.zone]))
        self.q = float(np.clip(self.q - self.kp * (rho - self.last) + self.ki * (self.target - rho), 0, 1))
        self.last = rho
        want = "entry_open" if self.q > 0.75 else "entry_slow" if self.q > 0.25 else "entry_pause"
        b = ctx.belief
        return want if apply(b.controls, want) != b.controls and ctx.shield.check(want, b)[0] else "noop"
