"""Real laboratory trajectories -> measured speed, density and flow.

Source: Forschungszentrum Juelich corridor experiments, as shipped with PedPy (github.com/PedestrianDynamics/PedPy).
Files are downloaded, not redistributed. Only the summary points in data/real/ are kept in this repository.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np

from ..config import ROOT

SRC = "docs/source/notebooks/demo-data"
# name -> (file, unit in metres, fps, axis people walk along, corridor width m, direction kind)
CORRIDORS = {
    **{
        f"uo-{w}": (f"uni-directional/uo-{w}.txt", 0.01, 16, 1, 1.8, "one-way")
        for w in (
            "050-180-180",
            "060-180-180",
            "070-180-180",
            "100-180-180",
            "145-180-180",
            "180-180-070",
            "180-180-095",
            "180-180-120",
            "180-180-180",
        )
    },
    **{
        f"uni-500-{k}": (f"uni-directional/traj_UNI_CORR_500_{k}.txt", 1.0, 25, 0, 5.0, "one-way")
        for k in ("01", "03", "08")
    },
    **{
        f"bi-400-{k}": (f"bi-directional/bi_corr_400_b_{k}.txt", 0.01, 25, 0, 4.0, "two-way")
        for k in ("03", "08")
    },
}


def fetch(dest: Path) -> Path:
    if not (dest / SRC).exists():
        subprocess.run(
            ["git", "clone", "-q", "--depth", "1", "https://github.com/PedestrianDynamics/PedPy", str(dest)],
            check=True,
        )
    return dest / SRC


def measure(path: Path, unit: float, fps: float, axis: int, width: float, length: float = 2.0) -> dict:
    """Density = people in a 2 m long box across the corridor. Speed = displacement over 1 s. Flow = density x speed."""
    a = np.loadtxt(path, comments="#", usecols=(0, 1, 2, 3))
    ids, fr, along, across = (
        a[:, 0].astype(int),
        a[:, 1].astype(int),
        a[:, 2 + axis] * unit,
        a[:, 3 - axis] * unit,
    )
    order = np.lexsort((fr, ids))
    ids, fr, along, across = ids[order], fr[order], along[order], across[order]
    k = int(round(fps / 2))
    ok = np.zeros(len(ids), bool)
    v = np.zeros(len(ids))
    ok[k:-k] = (ids[2 * k :] == ids[: -2 * k]) & (fr[2 * k :] - fr[: -2 * k] == 2 * k)
    v[k:-k] = (along[2 * k :] - along[: -2 * k]) * fps / (2 * k)
    mid = np.median(along)
    inside = np.abs(along - mid) <= length / 2
    seen_width = np.quantile(across[inside], 0.995) - np.quantile(across[inside], 0.005)
    n = np.bincount(fr[inside], minlength=fr.max() + 1)
    good = inside & ok
    s = np.bincount(fr[good], weights=np.abs(v[good]), minlength=fr.max() + 1)
    m = np.bincount(fr[good], minlength=fr.max() + 1)
    f = np.where((n >= 2) & (m >= 1))[0]
    f = f[:: int(fps)]  # one independent-ish sample per second
    rho = n[f] / (width * length)
    return dict(
        density=rho,
        speed=s[f] / m[f],
        flow=rho * s[f] / m[f],
        seen_width=float(seen_width),
        people=int(len(np.unique(ids))),
    )


def collect(src: Path) -> dict:
    out = {}
    for name, (file, unit, fps, axis, width, kind) in CORRIDORS.items():
        r = measure(src / file, unit, fps, axis, width)
        out[name] = dict(kind=kind, width=width, **r)
    return out


def bins(points: list[dict], edges: np.ndarray) -> list[dict]:
    d, v = np.concatenate([p["density"] for p in points]), np.concatenate([p["speed"] for p in points])
    rows = []
    for lo, hi in zip(edges, edges[1:]):
        m = (d >= lo) & (d < hi)
        if m.sum() >= 15:
            rows.append(
                dict(
                    density=round(float(d[m].mean()), 3),
                    speed=round(float(v[m].mean()), 3),
                    low=round(float(np.quantile(v[m], 0.1)), 3),
                    high=round(float(np.quantile(v[m], 0.9)), 3),
                    seconds=int(m.sum()),
                )
            )
    return rows


def main(clone: str = "/tmp/pedpy") -> dict:
    data = collect(fetch(Path(clone)))
    edges = np.arange(0.25, 5.5, 0.25)
    res = dict(
        source="Forschungszentrum Juelich corridor experiments via PedPy (MIT repository); original archive https://ped.fz-juelich.de/da",
        note="Real people in a laboratory in Germany, not in a railway station.",
        runs={
            k: dict(
                kind=v["kind"],
                width=v["width"],
                people=v["people"],
                seen_width=round(v["seen_width"], 2),
                max_density=round(float(v["density"].max()), 2),
            )
            for k, v in data.items()
        },
        one_way=bins([v for v in data.values() if v["kind"] == "one-way"], edges),
        two_way=bins([v for v in data.values() if v["kind"] == "two-way"], edges),
    )
    (ROOT / "data/real").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/real/pedestrian_speed_density.json").write_text(json.dumps(res, indent=1))
    return res


if __name__ == "__main__":
    r = main()
    for k, v in r["runs"].items():
        print(k, v)
    for k in ("one_way", "two_way"):
        print(
            k, [(x["density"], x["speed"], round(x["density"] * x["speed"], 2), x["seconds"]) for x in r[k]]
        )
