"""The complete list of things the system may recommend. Policies can only pick from this list."""

from dataclasses import replace

from ..sim.model import Controls

ACTIONS = (
    "noop",
    "entry_open",
    "entry_slow",
    "entry_pause",
    "hold_on",
    "hold_off",
    "oneway_1out_2in",
    "oneway_2out_1in",
    "oneway_off",
    "reroute_fob1",
    "reroute_fob2",
    "reroute_off",
    "stagger_on",
    "stagger_off",
    "staff_fob1",
    "staff_fob2",
    "ask_train_hold",
    "ask_keep_platform",
)
LABELS = dict(
    noop="No change",
    entry_open="Open entry fully",
    entry_slow="Slow entry to half rate",
    entry_pause="Pause entry",
    hold_on="Send early passengers to the holding area",
    hold_off="Release the holding area",
    oneway_1out_2in="One-way loop: FOB 1 to platforms, FOB 2 to exit",
    oneway_2out_1in="One-way loop: FOB 2 to platforms, FOB 1 to exit",
    oneway_off="Return FOBs to two-way",
    reroute_fob1="Direct passengers to FOB 1",
    reroute_fob2="Direct passengers to FOB 2",
    reroute_off="Stop directing passengers",
    stagger_on="Announce platforms coach by coach",
    stagger_off="Return to normal announcements",
    staff_fob1="Send staff to FOB 1",
    staff_fob2="Send staff to FOB 2",
    ask_train_hold="Ask operations to hold the train 5 minutes",
    ask_keep_platform="Ask operations to keep the original platform",
)
_SET: dict[str, dict] = dict(
    entry_open=dict(entry=1.0),
    entry_slow=dict(entry=0.5),
    entry_pause=dict(entry=0.0),
    hold_on=dict(hold=True),
    hold_off=dict(hold=False),
    oneway_1out_2in=dict(oneway=1),
    oneway_2out_1in=dict(oneway=2),
    oneway_off=dict(oneway=0),
    reroute_fob1=dict(reroute=1),
    reroute_fob2=dict(reroute=2),
    reroute_off=dict(reroute=0),
    stagger_on=dict(stagger=True),
    stagger_off=dict(stagger=False),
    staff_fob1=dict(staff=1),
    staff_fob2=dict(staff=2),
)
FAMILY = {a: (next(iter(_SET[a])) if a in _SET else a) for a in ACTIONS}
# allowed when sensors are failing or the forecast is too uncertain: gentle, reversible, nobody is redirected
SAFE_WHEN_BLIND = {
    "noop",
    "entry_slow",
    "hold_on",
    "stagger_on",
    "staff_fob1",
    "staff_fob2",
    "ask_train_hold",
    "ask_keep_platform",
}


def apply(controls: Controls, action: str) -> Controls:
    return replace(controls, **_SET[action]) if action in _SET else controls


def execute(sim, action):
    """Carry out an action on a simulator. Returns the railway's answer for requests, else None."""
    if action == "ask_train_hold":
        return sim.request_train_hold()
    if action == "ask_keep_platform":
        return sim.request_keep_platform()
    new = apply(sim.controls, action)
    if new != sim.controls:
        if new.staff != sim.controls.staff:
            sim.staff_since = sim.minute
        sim.controls = new
    return None
