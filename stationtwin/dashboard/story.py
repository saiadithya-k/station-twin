"""Records the guided demo: python -m stationtwin.dashboard.story

It plays one simulated evening twice, with recommendations approved and with nobody acting, and keeps four moments. The
page replays these real states; nothing in the demo is written by hand except the captions' fixed words.
"""

from __future__ import annotations

import json
from typing import Any

import numpy as np

from ..config import ROOT, limit
from ..forecast.models import load
from .session import DEMO_SCENARIO, DEMO_SEED, Session


def clock(minute: int) -> str:
    return f"{17 + minute // 60:02d}:{minute % 60:02d}"


def averages() -> dict[str, Any] | None:
    f = ROOT / "results/summary.json"
    if not f.exists():
        return None
    s = json.loads(f.read_text(encoding="utf-8"))
    if "planned" not in s:
        return None
    planned = {(c["first"], c["second"]): c for c in s["planned"]}
    a, b = planned[("search", "no_action")], planned[("search", "habit_reactive")]
    keep = ("reduction", "low", "high", "p_holm", "evenings", "first_mean", "second_mean")
    return dict(
        no_action={k: a[k] for k in keep},
        best_simple={k: b[k] for k in keep},
        worst=s["worst_evening"]["search"],
    )


def record(scenario: str = DEMO_SCENARIO, seed: int = DEMO_SEED) -> dict[str, Any]:
    s = Session(scenario, seed, load(), warmup=1)
    st, states, picks = s.ev.real.st, {}, {}
    truth = []
    while not s.ev.done:
        s.step(1)
        minute = int(s.ev.real.minute)
        state = s.state()
        states[minute] = state
        truth.append(np.where(st.kind == 0, 0, s.shadow.density).copy())
        if s.pending:
            harm = {o["action"]: o["harm"] for o in s.pending["options"]}
            gain = harm.get("noop", 0) - harm[s.pending["action"]]
            picks[minute] = dict(state=state, action=s.pending["action"], gain=gain)
            s.decide(s.pending["action"])
    m = np.array(truth)
    first = min(states)
    over = (m * st.area * (m >= limit("danger_density"))).sum(1)
    window = np.convolve(over, np.ones(10), "same")
    worst = int(window.argmax())
    start = worst
    while start > 0 and m[max(0, start - 3) : start + 1].max() >= limit("danger_density"):
        start -= 1
    peak_minute = first + int(start + np.argmax(over[start : worst + 10]))
    zone = int(m[peak_minute - first].argmax())
    before = [k for k in picks if first + start - 25 <= k <= first + start + 1]
    decision = max(before or picks, key=lambda k: picks[k]["gain"])  # the order that mattered most
    final = states[max(states)]
    warn = max(first, min(decision - 1, first + start - 6))
    out = dict(
        note="Recorded from one simulated evening, chosen because the effect is easy to see.",
        scenario=final["scenario_label"],
        seed=seed,
        beats=[
            dict(
                key="problem",
                minute=peak_minute,
                clock=clock(peak_minute),
                view="shadow",
                focus=st.names[zone],
                zone=st.labels[zone],
                density=round(float(m[peak_minute - first, zone]), 1),
                state=states[peak_minute],
            ),
            dict(
                key="prediction",
                minute=warn,
                clock=clock(warn),
                view="2",
                focus=st.names[zone],
                zone=st.labels[zone],
                state=states[warn],
                before=peak_minute - warn,
            ),
            dict(
                key="decision",
                minute=decision,
                clock=clock(decision),
                view="now",
                focus=st.names[zone],
                state=picks[decision]["state"],
            ),
            dict(
                key="result",
                minute=final["minute"],
                clock=clock(final["minute"]),
                view="now",
                focus=st.names[zone],
                state=final,
            ),
        ],
        averages=averages(),
    )
    return out


def main() -> None:
    d = record()
    f = ROOT / "stationtwin/dashboard/static/story.json"
    f.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    for b in d["beats"]:
        print(
            b["key"], b["clock"], b.get("zone", ""), b["state"]["pending"] and b["state"]["pending"]["label"]
        )
    print(
        d["beats"][-1]["state"]["with_actions"],
        d["beats"][-1]["state"]["without_actions"],
        f.stat().st_size // 1024,
        "KB",
    )


if __name__ == "__main__":
    main()
