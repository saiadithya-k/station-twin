"""Forecasters as they are used: conformal calibration, model registry and loading. No PyTorch here."""

import hashlib
import json

import numpy as np

from ..config import ROOT
from ..sim.station import build_station
from .base import Forecast, LastValue, TwinRollout
from .features import featurize

QUANTILES = (0.1, 0.5, 0.9)
MODELS = ROOT / "models"


class GBMForecaster:
    name = "gradient_boosting"

    def __init__(self, models, cols):
        self.models, self.cols = models, cols

    @staticmethod
    def design(X, cols):
        """Rows = cells x moments; the cell's identity is a categorical column."""
        S, N, F = X.shape
        return np.column_stack(
            [X[..., cols].reshape(S * N, -1), np.tile(np.arange(N, dtype=np.float32), S)]
        ).astype(np.float32)

    def predict_nodes(self, X):
        D = self.design(X, self.cols)
        S, N = X.shape[:2]
        out = np.stack(
            [
                np.stack([m.predict(D, num_threads=1 if len(D) < 5000 else 0) for m in row], -1)
                for row in self.models
            ],
            -2,
        )
        return np.sort(out.reshape(S, N, 3, 3), -1)


BINS = np.array([0.0, 0.3, 1.0, 2.0, 3.0, 4.5, 99])  # by the model's own upper value


def conformal_offsets(pred, y, alpha=0.2):
    """Conformalised quantile regression, separately by horizon and by how crowded the forecast is, so that the
    band is honest in dense zones and not only on average. Returns [horizon, bin, side]."""
    off = np.zeros((3, len(BINS) - 1, 2))
    for h in range(3):
        b = np.digitize(pred[:, :, h, 2], BINS) - 1
        b = np.clip(b, 0, len(BINS) - 2)
        for k in range(len(BINS) - 1):
            m = b == k
            n = m.sum()
            if n < 50:
                continue
            q = min(1, (1 - alpha / 2) * (1 + 1 / n))
            off[h, k] = (
                np.quantile(pred[:, :, h, 0][m] - y[:, :, h][m], q),
                np.quantile(y[:, :, h][m] - pred[:, :, h, 2][m], q),
            )
    return off


def apply_offsets(pred, off):
    b = np.clip(np.digitize(pred[..., 2], BINS) - 1, 0, len(BINS) - 2)
    h = np.arange(3)
    out = pred.copy()
    out[..., 0] = np.clip(pred[..., 0] - off[h, b, 0], 0, None)
    out[..., 2] = np.clip(pred[..., 2] + off[h, b, 1], 0, None)
    out[..., 1] = np.clip(pred[..., 1], 0, None)
    return np.sort(out, -1)


class Forecaster:
    """What the control loop calls: raw model + conformal band -> Forecast over all cells."""

    def __init__(self, base, offsets):
        self.base, self.offsets, self.name = base, offsets, base.name
        self.m = build_station().monitored
        self.n = build_station().n

    def __call__(self, ctx):
        if hasattr(self.base, "raw"):
            raw = self.base.raw(ctx)  # [horizon, cells] or [horizon, cells, low/middle/high]
            raw = np.repeat(raw[..., None], 3, -1) if raw.ndim == 2 else raw
            p = raw[:, self.m].transpose(1, 0, 2)[None]
        else:
            X = featurize(ctx)
            ctx.features = X
            p = self.base.predict_nodes(X[None, self.m])
        p = apply_offsets(p, self.offsets)[0]
        full = np.zeros((3, 3, self.n))
        full[:, :, self.m] = p.transpose(2, 1, 0)
        return Forecast(*full)


class ModelMismatch(RuntimeError):
    """A model file is not the one that was registered."""


def registry() -> dict:
    """What is deployed: selected model, version, training settings and file hashes."""
    return json.loads((MODELS / "selected.json").read_text())


def verify_files(name: str) -> None:
    """Refuse to start with a model file that differs from the registered one."""
    known = registry().get("files", {})
    for file in (f"{name}_offsets.npy", f"{name}.npz", f"{name}.joblib"):
        f = MODELS / file
        if f.exists() and file in known and hashlib.sha256(f.read_bytes()).hexdigest() != known[file]:
            raise ModelMismatch(f"{file} does not match models/selected.json. Restore it or retrain.")


def load(name: str | None = None) -> Forecaster:
    """Load a calibrated forecaster. Without a name: the one that won on unseen evenings."""
    name = name or registry()["selected"]
    verify_files(name)
    off = np.load(MODELS / f"{name}_offsets.npy")
    if name == "last_value":
        return Forecaster(LastValue(), off)
    if name == "twin_rollout":
        return Forecaster(TwinRollout(), off)
    if name == "gnn":
        from .numpy_gnn import NumpyGNN

        return Forecaster(NumpyGNN(MODELS / "gnn.npz"), off)
    import joblib
    import lightgbm as lgb

    d = joblib.load(MODELS / f"{name}.joblib")
    base = GBMForecaster([[lgb.Booster(model_str=s) for s in r] for r in d["models"]], d["cols"])
    base.name = name
    return Forecaster(base, off)
