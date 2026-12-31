"""Independent safety audit.

The shield decides with estimates. This monitor is separate code that looks at the *true* simulated station after every
minute and counts what actually went wrong, so that a mistake in the shield, or a camera error that misleads it, shows up.
"""

from __future__ import annotations

from collections import Counter

import numpy as np

from ..config import limit
from ..sim.model import Controls, StationSim
from ..sim.station import routing_table

HARD_RULES = (
    "no_way_out",
    "closed_fob_used",
    "reversed_while_occupied_as_seen",
    "too_many_changes",
    "paused_too_long",
)


class SafetyMonitor:
    def __init__(self, sim: StationSim) -> None:
        self.sim = sim
        self.count: Counter[str] = Counter()
        self.prev: Controls = sim.controls
        self.changes: list[tuple[float, bool]] = []
        self.paused = 0.0
        st = sim.st
        self.on_fob = {k: np.where(st.fob == k)[0] for k in (1, 2)}
        self.stairs = np.where((st.fob > 0) & ((st.kind == 2) | (st.kind == 3)))[0]

    def after_action(self, action: str, by_shield: bool, estimate: np.ndarray, truth: np.ndarray) -> None:
        """Call right after the controls of this minute are set. `truth` is the density when the action was taken."""
        now, old, sim = self.sim.controls, self.prev, self.sim
        if action != "noop":
            self.changes.append((sim.minute, by_shield))
        recent = [1 for t, forced in self.changes if sim.minute - t < 10 and not forced]
        self.count["too_many_changes"] += len(recent) > limit("max_changes_per_10min")
        table = routing_table(now.oneway, sim.closed_fob)
        self.count["no_way_out"] += bool((table[:, 0, sim.st.monitored] < 0).any())
        self.count["closed_fob_used"] += bool(
            sim.closed_fob and (now.oneway or now.reroute == sim.closed_fob)
        )
        if old.oneway and now.oneway != old.oneway:
            self.count["reversed_while_occupied_as_seen"] += bool(
                estimate[self.stairs].max() >= limit("clear_density")
            )
            self.count["reversed_while_occupied_in_truth"] += bool(
                truth[self.stairs].max() >= limit("clear_density")
            )
        if now.reroute and now.reroute != old.reroute:
            self.count["sent_to_crowded_fob_in_truth"] += bool(
                truth[self.on_fob[now.reroute]].max() >= limit("target_zone_density")
            )
            self.count["reroutes"] += 1
        self.paused = self.paused + 1 if now.entry == 0 else 0
        self.count["paused_too_long"] += self.paused > limit("max_entry_pause_min") + 1
        self.prev = now

    def summary(self) -> dict[str, int]:
        names = (*HARD_RULES, "reversed_while_occupied_in_truth", "sent_to_crowded_fob_in_truth", "reroutes")
        return {f"viol_{k}": int(self.count[k]) for k in names}
