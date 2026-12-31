"""PyTorch side of the forecaster: the network, its loss, and saving. Only needed for training."""

import joblib
import numpy as np
import torch
from torch import nn

from ..sim.station import build_station
from .features import F_TWIN, HIST, adjacency
from .models import MODELS, QUANTILES, GBMForecaster
from .numpy_gnn import CLIP


class STGNN(nn.Module):
    """Spatio-temporal graph network: a small temporal convolution over each cell's history, then message passing
    along walkable links plus one learned adjacency, then ordered quantiles for three horizons."""

    def __init__(self, n_nodes, n_feat, hidden=64, layers=3, dropout=0.1):
        super().__init__()
        self.cfg = dict(n_nodes=n_nodes, n_feat=n_feat, hidden=hidden, layers=layers, dropout=dropout)
        st = build_station()
        m = st.monitored
        A = torch.tensor(adjacency()[np.ix_(m, m)], dtype=torch.float32)
        self.register_buffer("A", A / A.sum(1, keepdim=True).clamp(min=1))
        self.register_buffer("mu", torch.zeros(n_feat))
        self.register_buffer("sd", torch.ones(n_feat))
        self.temporal = nn.Sequential(
            nn.Conv1d(1, 16, 3, padding=1),
            nn.GELU(),
            nn.Conv1d(16, 16, 3, padding=1, stride=2),
            nn.GELU(),
            nn.Flatten(1),
            nn.Linear(16 * ((HIST + 1) // 2), hidden),
        )
        self.static = nn.Linear(n_feat - HIST, hidden)
        self.node = nn.Parameter(torch.randn(n_nodes, hidden) * 0.1)
        self.e1 = nn.Parameter(torch.randn(n_nodes, 10))
        self.e2 = nn.Parameter(torch.randn(n_nodes, 10))
        self.mix = nn.ModuleList([nn.Linear(3 * hidden, hidden) for _ in range(layers)])
        self.norm = nn.ModuleList([nn.LayerNorm(hidden) for _ in range(layers)])
        self.drop = nn.Dropout(dropout)
        self.head = nn.Sequential(nn.Linear(hidden, hidden), nn.GELU(), nn.Linear(hidden, 12))

    def forward(self, x):  # [batch, nodes, features]
        twin = x[..., F_TWIN]
        z = ((x - self.mu) / self.sd).clamp(-CLIP, CLIP)
        B, N, _ = z.shape
        h = (
            self.temporal(z[..., :HIST].reshape(B * N, 1, HIST)).reshape(B, N, -1)
            + self.static(z[..., HIST:])
            + self.node
        )
        L = torch.softmax(torch.relu(self.e1 @ self.e2.T), 1)
        for mix, norm in zip(self.mix, self.norm):
            h = norm(h + self.drop(torch.nn.functional.gelu(mix(torch.cat([h, self.A @ h, L @ h], -1)))))
        gate, delta, down, up = self.head(h).reshape(B, N, 3, 4).unbind(-1)
        mid = torch.sigmoid(gate) * twin + delta  # start from the twin's physics and learn the correction
        lo = mid - torch.nn.functional.softplus(down)
        hi = mid + torch.nn.functional.softplus(up)
        return torch.stack([lo, mid, hi], -1)  # [batch, nodes, horizon, quantile]


def pinball(pred, y, q=QUANTILES):
    e = y[..., None] - pred
    t = torch.as_tensor(q, dtype=pred.dtype, device=pred.device)
    return torch.maximum(t * e, (t - 1) * e)


class GNNForecaster:
    name = "gnn"

    def __init__(self, net):
        self.net = net.eval()

    def predict_nodes(self, X):
        with torch.no_grad():
            return np.concatenate(
                [
                    np.sort(self.net(torch.as_tensor(X[i : i + 512])).cpu().numpy(), -1)
                    for i in range(0, len(X), 512)
                ]
            )


def save(name, base, offsets):
    MODELS.mkdir(exist_ok=True)
    np.save(MODELS / f"{name}_offsets.npy", offsets)
    if isinstance(base, GBMForecaster):
        joblib.dump(
            dict(models=[[m.model_to_string() for m in r] for r in base.models], cols=base.cols),
            MODELS / f"{name}.joblib",
            compress=3,
        )
    elif isinstance(base, GNNForecaster):
        torch.save(dict(cfg=base.net.cfg, state=base.net.state_dict()), MODELS / f"{name}.pt")
