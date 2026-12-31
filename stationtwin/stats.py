"""Paired statistics used by the report: bootstrap intervals, a sign-flip permutation test and Holm's correction."""

from __future__ import annotations

import numpy as np
import pandas as pd

KEYS = ["scenario", "seed", "condition"]


def mean_ci(x, n: int = 4000, seed: int = 0) -> tuple[float, float, float]:
    x = np.asarray(x, float)
    b = x[np.random.default_rng(seed).integers(0, len(x), (n, len(x)))].mean(1)
    return float(x.mean()), float(np.quantile(b, 0.025)), float(np.quantile(b, 0.975))


def pairs(d: pd.DataFrame, a: str, b: str, col: str) -> pd.DataFrame:
    """The two policies' values side by side on the evenings both have met."""
    x = [d[d.policy == p].set_index(KEYS)[col].rename(n) for p, n in ((a, "a"), (b, "b"))]
    return pd.concat(x, axis=1).dropna()


def compare(
    d: pd.DataFrame, a: str, b: str, col: str = "danger_person_min", n: int = 10_000, seed: int = 0
) -> dict:
    """How much lower `a` is than `b`. Evenings are resampled within scenario; the p-value flips the sign of paired differences."""
    j = pairs(d, a, b, col)
    if j.empty:
        raise ValueError(f"No common evenings for {a} and {b}")
    r = np.random.default_rng(seed)
    groups = [g[["a", "b"]].to_numpy() for _, g in j.groupby(level=["scenario", "condition"])]
    boot = np.array(
        [np.mean([g[r.integers(0, len(g), len(g))].mean(0) for g in groups], 0) for _ in range(3000)]
    )
    ma, mb = np.mean([g.mean(0) for g in groups], 0)
    red = 1 - boot[:, 0] / np.maximum(boot[:, 1], 1e-9)
    diff = (j.a - j.b).to_numpy()
    flips = r.choice([-1.0, 1.0], (n, len(diff))) @ diff / len(diff)
    p = (1 + np.sum(np.abs(flips) >= abs(diff.mean()) - 1e-12)) / (n + 1)
    return dict(
        first=a,
        second=b,
        first_mean=float(ma),
        second_mean=float(mb),
        reduction=float(1 - ma / max(mb, 1e-9)),
        low=float(np.quantile(red, 0.025)),
        high=float(np.quantile(red, 0.975)),
        p=float(p),
        evenings=len(j),
        better=int((diff < 0).sum()),
        worse=int((diff > 0).sum()),
    )


def holm(rows: list[dict]) -> list[dict]:
    """Adds `p_holm`, the p-value corrected for testing all of these comparisons."""
    order, run = np.argsort([x["p"] for x in rows]), 0.0
    for k, i in enumerate(order):
        run = max(run, min(1.0, (len(rows) - k) * rows[i]["p"]))
        rows[i]["p_holm"] = run
    return rows
