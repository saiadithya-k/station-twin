"""Learned forecasters and conformal calibration."""
import json
import warnings
import joblib
import numpy as np
import torch
from torch import nn
from ..config import ROOT
from ..sim.station import build_station
from .base import Forecast, LastValue, TwinRollout
from .features import FEATURES, F_TWIN, HIST, adjacency, featurize

QUANTILES = (0.1, 0.5, 0.9)
MODELS = ROOT / "models"


class STGNN(nn.Module):
    """Spatio-temporal graph network: a small temporal convolution over each cell's history, then message passing
    along walkable links plus one learned adjacency, then ordered quantiles for three horizons."""

    def __init__(self, n_nodes, n_feat, hidden=64, layers=3, dropout=.1):
        super().__init__()
        self.cfg = dict(n_nodes=n_nodes, n_feat=n_feat, hidden=hidden, layers=layers, dropout=dropout)
        st = build_station(); m = st.monitored
        A = torch.tensor(adjacency()[np.ix_(m, m)], dtype=torch.float32)
        self.register_buffer("A", A / A.sum(1, keepdim=True).clamp(min=1))
        self.register_buffer("mu", torch.zeros(n_feat)); self.register_buffer("sd", torch.ones(n_feat))
        self.temporal = nn.Sequential(nn.Conv1d(1, 16, 3, padding=1), nn.GELU(), nn.Conv1d(16, 16, 3, padding=1, stride=2),
                                      nn.GELU(), nn.Flatten(1), nn.Linear(16 * ((HIST + 1) // 2), hidden))
        self.static = nn.Linear(n_feat - HIST, hidden); self.node = nn.Parameter(torch.randn(n_nodes, hidden) * .1)
        self.e1 = nn.Parameter(torch.randn(n_nodes, 10)); self.e2 = nn.Parameter(torch.randn(n_nodes, 10))
        self.mix = nn.ModuleList([nn.Linear(3 * hidden, hidden) for _ in range(layers)])
        self.norm = nn.ModuleList([nn.LayerNorm(hidden) for _ in range(layers)]); self.drop = nn.Dropout(dropout)
        self.head = nn.Sequential(nn.Linear(hidden, hidden), nn.GELU(), nn.Linear(hidden, 12))

    def forward(self, x):                                  # [batch, nodes, features]
        twin = x[..., F_TWIN]; z = (x - self.mu) / self.sd
        B, N, _ = z.shape
        h = self.temporal(z[..., :HIST].reshape(B * N, 1, HIST)).reshape(B, N, -1) + self.static(z[..., HIST:]) + self.node
        L = torch.softmax(torch.relu(self.e1 @ self.e2.T), 1)
        for mix, norm in zip(self.mix, self.norm):
            h = norm(h + self.drop(torch.nn.functional.gelu(mix(torch.cat([h, self.A @ h, L @ h], -1)))))
        gate, delta, down, up = self.head(h).reshape(B, N, 3, 4).unbind(-1)
        mid = torch.sigmoid(gate) * twin + delta           # start from the twin's physics and learn the correction
        lo = mid - torch.nn.functional.softplus(down); hi = mid + torch.nn.functional.softplus(up)
        return torch.stack([lo, mid, hi], -1)              # [batch, nodes, horizon, quantile]


def pinball(pred, y, q=QUANTILES):
    e = y[..., None] - pred; t = torch.as_tensor(q, dtype=pred.dtype, device=pred.device)
    return torch.maximum(t * e, (t - 1) * e)


class GBMForecaster:
    name = "gradient_boosting"

    def __init__(self, models, cols):
        self.models, self.cols = models, cols

    @staticmethod
    def design(X, cols):
        """Rows = cells x moments; the cell's identity is a categorical column."""
        S, N, F = X.shape
        return np.column_stack([X[..., cols].reshape(S * N, -1), np.tile(np.arange(N, dtype=np.float32), S)]).astype(np.float32)

    def predict_nodes(self, X):
        D = self.design(X, self.cols); S, N = X.shape[:2]
        out = np.stack([np.stack([m.predict(D, num_threads=1 if len(D) < 5000 else 0) for m in row], -1) for row in self.models], -2)
        return np.sort(out.reshape(S, N, 3, 3), -1)


class GNNForecaster:
    name = "gnn"

    def __init__(self, net):
        self.net = net.eval()

    def predict_nodes(self, X):
        with torch.no_grad():
            return np.concatenate([np.sort(self.net(torch.as_tensor(X[i:i + 512])).cpu().numpy(), -1) for i in range(0, len(X), 512)])


BINS = np.array([0.0, 0.5, 1.5, 3.0, 99])


def conformal_offsets(pred, y, alpha=.2):
    """Conformalised quantile regression, separately by horizon and by how crowded the forecast is, so that the
    band is honest in dense zones and not only on average. Returns [horizon, bin, side]."""
    off = np.zeros((3, len(BINS) - 1, 2))
    for h in range(3):
        b = np.digitize(pred[:, :, h, 1], BINS) - 1; b = np.clip(b, 0, len(BINS) - 2)
        for k in range(len(BINS) - 1):
            m = b == k; n = m.sum()
            if n < 50:
                continue
            q = min(1, (1 - alpha / 2) * (1 + 1 / n))
            off[h, k] = (np.quantile(pred[:, :, h, 0][m] - y[:, :, h][m], q), np.quantile(y[:, :, h][m] - pred[:, :, h, 2][m], q))
    return off


def apply_offsets(pred, off):
    b = np.clip(np.digitize(pred[..., 1], BINS) - 1, 0, len(BINS) - 2); h = np.arange(3)
    out = pred.copy()
    out[..., 0] = np.clip(pred[..., 0] - off[h, b, 0], 0, None); out[..., 2] = np.clip(pred[..., 2] + off[h, b, 1], 0, None)
    out[..., 1] = np.clip(pred[..., 1], 0, None)
    return np.sort(out, -1)


class Forecaster:
    """What the control loop calls: raw model + conformal band -> Forecast over all cells."""

    def __init__(self, base, offsets):
        self.base, self.offsets, self.name = base, offsets, base.name
        self.m = build_station().monitored; self.n = build_station().n

    def __call__(self, ctx):
        if hasattr(self.base, "raw"):
            p = np.repeat(self.base.raw(ctx)[:, self.m].T[None, ..., None], 3, -1)
        else:
            X = featurize(ctx); ctx.features = X
            p = self.base.predict_nodes(X[None, self.m])
        p = apply_offsets(p, self.offsets)[0]
        full = np.zeros((3, 3, self.n)); full[:, :, self.m] = p.transpose(2, 1, 0)
        return Forecast(*full)


def save(name, base, offsets):
    MODELS.mkdir(exist_ok=True); np.save(MODELS / f"{name}_offsets.npy", offsets)
    if isinstance(base, GBMForecaster):
        joblib.dump(dict(models=[[m.model_to_string() for m in r] for r in base.models], cols=base.cols), MODELS / f"{name}.joblib", compress=3)
    elif isinstance(base, GNNForecaster):
        torch.save(dict(cfg=base.net.cfg, state=base.net.state_dict()), MODELS / f"{name}.pt")


def load(name=None):
    """Load a calibrated forecaster. Without a name: the one selected on unseen runs in step 7."""
    if name is None:
        name = json.loads((MODELS / "selected.json").read_text())["selected"]
    off = np.load(MODELS / f"{name}_offsets.npy")
    if name == "last_value":
        return Forecaster(LastValue(), off)
    if name == "twin_rollout":
        return Forecaster(TwinRollout(), off)
    if (MODELS / f"{name}.pt").exists():
        d = torch.load(MODELS / f"{name}.pt", map_location="cpu", weights_only=True)
        torch.set_num_threads(1)
        net = STGNN(**d["cfg"]); net.load_state_dict(d["state"]); return Forecaster(GNNForecaster(net), off)
    import lightgbm as lgb
    d = joblib.load(MODELS / f"{name}.joblib"); base = GBMForecaster([[lgb.Booster(model_str=s) for s in r] for r in d["models"]], d["cols"])
    base.name = name
    return Forecaster(base, off)
