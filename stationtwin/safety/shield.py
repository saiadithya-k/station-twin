"""Safety layer. Every action from every policy, including a human's, passes through `Shield.check`."""

from collections import deque
from dataclasses import dataclass, field

import numpy as np

from ..config import limit
from ..sim.model import Controls
from ..sim.station import DECK, OUTSIDE, PLATFORM, STAIRS, blocked_edges, build_station, routing_table
from .actions import ACTIONS, FAMILY, SAFE_WHEN_BLIND, apply


@dataclass
class Belief:
    """What the system believes right now. It never contains the simulator's ground truth in experiments."""

    minute: float
    density: np.ndarray  # estimated people/m2 per cell
    upper: np.ndarray  # upper forecast bound, worst of the next 5 and 10 minutes
    controls: Controls = field(default_factory=Controls)
    closed_fob: int = 0
    missing: float = 0.0  # share of sensors missing or distrusted
    uncertainty: float = 0.0  # forecast interval width at the most crowded cell
    pending_change: bool = False
    train_waiting: bool = False


class Shield:
    def __init__(self):
        self.st = build_station()
        st = self.st
        self.fobcells = {k: np.where(st.fob == k)[0] for k in (1, 2)}
        self.stairs = {
            k: np.where((st.fob == k) & ((st.kind == STAIRS) | (st.kind == DECK)))[0] for k in (1, 2)
        }
        self.entry_zones = [st.ix("GATE"), st.ix("CONC")]
        self.last = {}
        self.recent: deque[float] = deque()
        self.pause_start = None
        self.log = []

    def clone(self):
        c = Shield.__new__(Shield)
        c.__dict__.update(self.__dict__)
        c.last = dict(self.last)
        c.recent = deque(self.recent)
        c.log = []
        return c

    # ---- the rules
    def check(self, action, b: Belief):
        """Returns (allowed, rule, reason)."""
        if action not in ACTIONS:
            return False, "unknown", "Not on the approved action list"
        if action == "noop":
            return True, "", ""
        st, new, cur = self.st, apply(b.controls, action), b.controls
        if new == cur and not action.startswith("ask_"):
            return False, "no_effect", "Already in force"
        if action == "ask_train_hold" and not b.train_waiting:
            return False, "no_effect", "No train is standing at a platform"
        if action == "ask_keep_platform" and not b.pending_change:
            return False, "no_effect", "No platform change is pending"
        # 1. never close every exit or trap people
        if new.oneway and b.closed_fob:
            return False, "exits", "One FOB is closed, so the other must stay two-way"
        table = routing_table(new.oneway, b.closed_fob)
        if (table[:, 0, st.monitored] < 0).any():
            return False, "exits", "Some zone would have no way out"
        # 2. never send people to a zone over its limit
        worst = np.maximum(b.density, b.upper)
        tgt = limit("target_zone_density")
        if action.startswith("reroute_fob"):
            k = int(action[-1])
            if b.closed_fob == k:
                return False, "exits", f"FOB {k} is closed"
            if worst[self.fobcells[k]].max() >= tgt:
                return False, "receiving_zone", f"FOB {k} is or will be above {tgt:g} people/m2"
        if action == "hold_on" and worst[st.ix("HOLD")] >= limit("holding_density"):
            return False, "receiving_zone", "The holding area is at its limit"
        if (
            action in ("entry_slow", "entry_pause")
            and new.entry < cur.entry
            and b.density[st.ix("FORE")] >= limit("holding_density")
        ):
            return False, "receiving_zone", "The forecourt is at its limit"
        if (
            action in ("entry_open", "hold_off") or (action == "entry_slow" and cur.entry == 0)
        ) and b.density[self.entry_zones].max() >= tgt:
            return False, "receiving_zone", "Entrance or concourse is above its limit"
        # 3. never reverse stairs or an FOB until it has cleared
        if new.oneway != cur.oneway:
            top = max(b.density[self.stairs[k]].max() for k in (1, 2))
            need = limit("clear_density") if cur.oneway else tgt
            if top >= need:
                return (
                    False,
                    "not_cleared",
                    f"Stairs or deck still at {top:.1f} people/m2 (needs below {need:g})",
                )
        # 4. keep an emergency route open from every platform
        if new.oneway != cur.oneway and not self._emergency_ok(new, b):
            return False, "emergency_route", "A platform would lose its last uncrowded way out"
        # 5. limit how often actions change
        gap = limit("min_action_gap_min")
        if b.minute - self.last.get(FAMILY[action], -1e9) < gap:
            return False, "rate", f"This control changed less than {gap} minutes ago"
        if sum(1 for t in self.recent if b.minute - t < 10) >= limit("max_changes_per_10min"):
            return False, "rate", "Too many changes in the last 10 minutes"
        # 6. safe rules only when the system cannot see well
        if self.blind(b) and action not in SAFE_WHEN_BLIND:
            return False, "blind", "Sensors missing or forecast too uncertain: only gentle actions allowed"
        return True, "", ""

    def blind(self, b):
        return b.missing > limit("max_missing_sensors") or b.uncertainty > limit("max_uncertainty")

    def _emergency_ok(self, controls, b):
        st = self.st
        blocked = blocked_edges(st, controls.oneway, b.closed_fob)
        packed = b.density >= limit("danger_density")

        def reach(avoid):
            seen = {i for i in range(st.n) if st.kind[i] == OUTSIDE}
            todo = list(seen)
            while todo:
                j = todo.pop()
                for x, y in zip(st.pa, st.pb):
                    for i, jj in ((int(x), int(y)), (int(y), int(x))):
                        if (
                            jj == j
                            and i not in seen
                            and (i, jj) not in blocked
                            and not (avoid and packed[jj] and st.kind[jj] != OUTSIDE)
                        ):
                            seen.add(i)
                            todo.append(i)
            return seen

        clear = reach(True)
        plats = np.where(st.kind == PLATFORM)[0]
        return (
            all(int(p) in clear for p in plats)
            or not packed.any()
            and all(int(p) in reach(False) for p in plats)
        )

    # ---- use
    def mask(self, b):
        return np.array([self.check(a, b)[0] for a in ACTIONS])

    def commit(self, action, b):
        if action == "noop":
            return
        self.last[FAMILY[action]] = b.minute
        self.recent.append(b.minute)
        while self.recent and b.minute - self.recent[0] > 10:
            self.recent.popleft()
        e = apply(b.controls, action).entry
        if e == 0 and b.controls.entry > 0:
            self.pause_start = b.minute
        elif e > 0:
            self.pause_start = None

    def forced(self, b):
        """Corrections the safety layer makes on its own, before any policy is asked."""
        if (
            b.controls.entry == 0
            and self.pause_start is not None
            and b.minute - self.pause_start >= limit("max_entry_pause_min")
        ):
            return "entry_slow", "Entry may not stay paused longer"
        k = b.controls.reroute
        if k and b.density[self.fobcells[k]].max() >= limit("danger_density"):
            return "reroute_off", f"FOB {k} is above the danger limit, so stop sending people there"
        return None, ""

    def filter(self, action, b, source="policy"):
        """Allowed action goes through; a blocked one becomes 'no change' and is logged with the reason."""
        ok, rule, why = self.check(action, b)
        if not ok:
            self.log.append(dict(minute=b.minute, action=action, rule=rule, reason=why, source=source))
            return "noop", (rule, why)
        self.commit(action, b)
        return action, None
