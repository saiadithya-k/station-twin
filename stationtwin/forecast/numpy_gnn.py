"""The graph network in plain NumPy, so the dashboard needs neither PyTorch nor a GPU.

Weights are exported from the trained PyTorch model. tests/test_learning_and_explanations.py checks that both give the
same output.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.special import erf, expit

CLIP = 5.0  # inputs never seen in training must not blow up: limit them to 5 standard deviations


def gelu(x: np.ndarray) -> np.ndarray:
    return 0.5 * x * (1 + erf(x / np.sqrt(2)))


def softplus(x: np.ndarray) -> np.ndarray:
    return np.logaddexp(0, x)


def export(state: dict, layers: int, hist: int, path: Path) -> None:
    """Save a PyTorch state dict as a compressed NumPy archive."""
    np.savez_compressed(path, layers=layers, hist=hist, **{k: v.cpu().numpy() for k, v in state.items()})


class NumpyGNN:
    name = "gnn"

    def __init__(self, path: Path):
        with np.load(path) as f:
            self.w = {k: f[k] for k in f.files}
        self.layers, self.hist = int(self.w["layers"]), int(self.w["hist"])
        raw = np.maximum(self.w["e1"] @ self.w["e2"].T, 0)
        exp = np.exp(raw - raw.max(1, keepdims=True))
        self.learned = exp / exp.sum(1, keepdims=True)

    def _linear(self, name: str, x: np.ndarray) -> np.ndarray:
        return x @ self.w[f"{name}.weight"].T + self.w[f"{name}.bias"]

    def _conv(self, name: str, x: np.ndarray, stride: int) -> np.ndarray:
        """1-D convolution, kernel 3, padding 1. x: [batch, channels, time]."""
        p = np.pad(x, ((0, 0), (0, 0), (1, 1)))
        w = np.lib.stride_tricks.sliding_window_view(p, 3, axis=2)[:, :, ::stride]
        return (
            np.einsum("bctk,ock->bot", w, self.w[f"{name}.weight"], optimize=True)
            + self.w[f"{name}.bias"][None, :, None]
        )

    def predict_nodes(self, x: np.ndarray) -> np.ndarray:
        """x: [batch, nodes, features] -> [batch, nodes, 3 horizons, 3 quantiles]."""
        w = self.w
        b, n, _ = x.shape
        twin = x[..., -3:]
        z = np.clip((x - w["mu"]) / w["sd"], -CLIP, CLIP)
        h = gelu(self._conv("temporal.0", z[..., : self.hist].reshape(b * n, 1, self.hist), 1))
        h = gelu(self._conv("temporal.2", h, 2)).reshape(b * n, -1)
        h = (
            self._linear("temporal.5", h).reshape(b, n, -1)
            + self._linear("static", z[..., self.hist :])
            + w["node"]
        )
        for i in range(self.layers):
            m = np.concatenate([h, w["A"] @ h, self.learned @ h], -1)
            h = h + gelu(self._linear(f"mix.{i}", m))
            mean, var = h.mean(-1, keepdims=True), h.var(-1, keepdims=True)
            h = (h - mean) / np.sqrt(var + 1e-5) * w[f"norm.{i}.weight"] + w[f"norm.{i}.bias"]
        o = self._linear("head.2", gelu(self._linear("head.0", h))).reshape(b, n, 3, 4)
        mid = expit(o[..., 0]) * twin + o[..., 1]
        return np.sort(np.stack([mid - softplus(o[..., 2]), mid, mid + softplus(o[..., 3])], -1), -1)
