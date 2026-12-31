"""Speed and memory of the parts a user feels: python -m stationtwin.bench -> results/benchmark.json"""

from __future__ import annotations

import json
import os
import platform
import sys
import time

import numpy as np

from .config import ROOT


def rss_mb() -> float:
    """Resident memory of this process. Linux only; NaN elsewhere."""
    try:
        with open("/proc/self/status") as f:
            return next(int(x.split()[1]) / 1024 for x in f if x.startswith("VmRSS"))
    except OSError:
        return float("nan")


def main() -> None:
    t0 = time.perf_counter()
    from .dashboard.session import DEMO_SCENARIO, DEMO_SEED, Session
    from .forecast.models import load
    from .sim.model import StationSim

    fc = load()
    imported = time.perf_counter() - t0
    out: dict = dict(
        python=platform.python_version(),
        cores=os.cpu_count(),
        start_up_s=round(imported, 2),
        memory_loaded_mb=round(rss_mb()),
    )
    s = StationSim("festival", 1)
    s.step()
    t = time.perf_counter()
    while not s.done:
        s.step()
    out["simulated_evening_s"] = round(time.perf_counter() - t, 3)
    out["times_faster_than_real_time"] = int(239 * 60 / out["simulated_evening_s"])
    out["memory_one_session_mb"] = 0
    sessions = [Session(DEMO_SCENARIO, DEMO_SEED + i, fc) for i in range(4)]
    ms = []
    for x in sessions:
        while not x.ev.done:
            t = time.perf_counter()
            x.step(1, auto=True)
            x.state()
            ms.append((time.perf_counter() - t) * 1e3)
        if x is sessions[0]:
            out["memory_one_session_mb"] = round(rss_mb())
    out["memory_four_sessions_mb"] = round(rss_mb())
    out["one_minute_step_ms"] = dict(
        median=round(float(np.median(ms)), 1),
        p95=round(float(np.quantile(ms, 0.95)), 1),
        worst=round(max(ms), 1),
    )
    out["pytorch_loaded"] = "torch" in sys.modules
    (ROOT / "results/benchmark.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
