"""Small in-process monitoring: request counts and times, decisions, and live forecast coverage."""

from __future__ import annotations

import threading
from collections import Counter, defaultdict
from typing import Any


class Monitor:
    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.requests: Counter[tuple[str, int]] = Counter()
        self.seconds: defaultdict[str, float] = defaultdict(float)
        self.slowest: defaultdict[str, float] = defaultdict(float)
        self.decisions: Counter[str] = Counter()

    def record(self, path: str, status: int, seconds: float) -> None:
        with self.lock:
            self.requests[(path, status)] += 1
            self.seconds[path] += seconds
            self.slowest[path] = max(self.slowest[path], seconds)

    def prometheus(self, forecast: list[dict[str, Any]]) -> str:
        with self.lock:
            out = ["# TYPE stationtwin_requests_total counter"]
            out += [
                f'stationtwin_requests_total{{path="{p}",status="{s}"}} {n}'
                for (p, s), n in sorted(self.requests.items())
            ]
            out += ["# TYPE stationtwin_request_seconds_sum counter"]
            out += [
                f'stationtwin_request_seconds_sum{{path="{p}"}} {v:.4f}'
                for p, v in sorted(self.seconds.items())
            ]
            out += ["# TYPE stationtwin_request_seconds_max gauge"]
            out += [
                f'stationtwin_request_seconds_max{{path="{p}"}} {v:.4f}'
                for p, v in sorted(self.slowest.items())
            ]
            out += ["# TYPE stationtwin_decisions_total counter"]
            out += [
                f'stationtwin_decisions_total{{result="{k}"}} {v}' for k, v in sorted(self.decisions.items())
            ]
        known = [f["inside_band"] for f in forecast if f["inside_band"] is not None]
        out += ["# TYPE stationtwin_sessions gauge", f"stationtwin_sessions {len(forecast)}"]
        if known:
            out += [
                "# TYPE stationtwin_forecast_inside_band gauge",
                f"stationtwin_forecast_inside_band {sum(known) / len(known):.3f}",
            ]
        return "\n".join(out) + "\n"
