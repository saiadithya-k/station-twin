"""Train, calibrate and compare all forecasters on unseen runs, then record which one wins.

CPU default:   python -m stationtwin.forecast.train
GPU, larger:   python -m stationtwin.forecast.train --hidden 256 --layers 5 --epochs 60 --batch 512
"""
import argparse
import json
import time
import numpy as np
import torch
from ..config import ROOT
from ..sim.demand import SCENARIOS
from .dataset import OUT
from .features import FEATURES, F_TWIN
from .models import (GBMForecaster, GNNForecaster, STGNN, QUANTILES, apply_offsets, conformal_offsets, pinball, save, MODELS)

LAG0 = FEATURES.index("density_lag0")


def data(split):
    d = np.load(OUT / f"{split}.npz"); return d["X"], d["Y"], d["scenario"], d["seed"]


def train_gbm(X, Y, cols, rounds=350, rows=900_000):
    import lightgbm as lgb
    rng = np.random.default_rng(0); D = GBMForecaster.design(X, cols); y = Y.reshape(-1, 3)
    busy = (y.max(1) > .5) | (X[..., F_TWIN].reshape(len(y), -1).max(1) > .5)
    b = np.where(busy)[0]; q = np.where(~busy)[0]
    b = rng.choice(b, min(len(b), rows * 2 // 3), replace=False); q = rng.choice(q, min(len(q), rows // 3), replace=False)
    ix = np.concatenate([b, q]); w = np.concatenate([np.full(len(b), busy.sum() / len(b)), np.full(len(q), (~busy).sum() / len(q))])
    models = []
    for h in range(3):
        ds = lgb.Dataset(D[ix], y[ix, h], weight=w / w.mean(), categorical_feature=[D.shape[1] - 1], free_raw_data=False)
        models.append([lgb.train(dict(objective="quantile", alpha=a, num_leaves=63, learning_rate=.06, min_data_in_leaf=100,
                                      feature_fraction=.8, bagging_fraction=.8, bagging_freq=1, verbose=-1, seed=0), ds, rounds)
                       for a in QUANTILES])
    return GBMForecaster(models, cols)


def train_gnn(X, Y, Xv, Yv, hidden, layers, epochs, batch, lr=2e-3):
    dev = "cuda" if torch.cuda.is_available() else "cpu"; torch.manual_seed(0)
    if dev == "cpu":
        torch.set_num_threads(max(1, torch.get_num_threads()))
    print("GNN device:", dev, torch.cuda.get_device_name(0) if dev == "cuda" else "")
    net = STGNN(X.shape[1], X.shape[2], hidden, layers).to(dev)
    f = X.reshape(-1, X.shape[2]); net.mu.copy_(torch.tensor(f.mean(0))); net.sd.copy_(torch.tensor(f.std(0) + 1e-3))
    opt = torch.optim.AdamW(net.parameters(), lr, weight_decay=1e-4); steps = epochs * (len(X) // batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps + 1)
    Xt, Yt = torch.tensor(X), torch.tensor(Y); best, keep, curve = 1e9, None, []
    amp = dev == "cuda"
    for ep in range(epochs):
        net.train(); order = torch.randperm(len(X)); t0 = time.time()
        for i in range(len(X) // batch):
            ix = order[i * batch:(i + 1) * batch]; x, y = Xt[ix].to(dev), Yt[ix].to(dev)
            with torch.autocast(dev, enabled=amp):
                loss = (pinball(net(x), y) * (1 + y[..., None])).mean()      # crowded cells matter more
            opt.zero_grad(); loss.backward(); torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step(); sched.step()
        net.eval()
        with torch.no_grad():
            v = np.mean([pinball(net(torch.tensor(Xv[i:i + 512]).to(dev)), torch.tensor(Yv[i:i + 512]).to(dev)).mean().item()
                         for i in range(0, len(Xv), 512)])
        curve.append(v); print(f"epoch {ep + 1}/{epochs} validation pinball {v:.5f} ({time.time() - t0:.0f}s)", flush=True)
        if v < best:
            best, keep = v, {k: a.detach().cpu().clone() for k, a in net.state_dict().items()}
    net.load_state_dict(keep); return GNNForecaster(net.cpu()), curve


def score(p, Y, danger=4.0):
    """p: calibrated [moments, cells, horizon, 3]."""
    out = {}; q = np.array(QUANTILES)
    for h, name in enumerate(("5", "10", "15")):
        y = Y[..., h]; m = p[:, :, h]; e = y[..., None] - m; dense = y >= 2
        hit, up = y >= danger, m[..., 2] >= danger; med = m[..., 1] >= danger
        r = dict(mae=np.abs(e[..., 1]).mean(), mae_dense=np.abs(e[..., 1])[dense].mean(),
                 pinball=np.maximum(q * e, (q - 1) * e).mean(), coverage=((y >= m[..., 0]) & (y <= m[..., 2])).mean(),
                 coverage_dense=((y >= m[..., 0]) & (y <= m[..., 2]))[dense].mean(), width=(m[..., 2] - m[..., 0]).mean(),
                 recall_upper=(hit & up).sum() / hit.sum(), precision_upper=(hit & up).sum() / max(up.sum(), 1),
                 recall_median=(hit & med).sum() / hit.sum(), precision_median=(hit & med).sum() / max(med.sum(), 1))
        out[name] = {k: round(float(v), 4) for k, v in r.items()}
    return out


def main():
    a = argparse.ArgumentParser(); a.add_argument("--hidden", type=int, default=64); a.add_argument("--layers", type=int, default=3)
    a.add_argument("--epochs", type=int, default=14); a.add_argument("--batch", type=int, default=256); a = a.parse_args()
    X, Y, _, g = data("train"); Xc, Yc, _, gc = data("calib"); Xt, Yt, sc, gt = data("test")
    assert not (set(g) & set(gc) or set(g) & set(gt) or set(gc) & set(gt)), "splits must not share runs"
    allc = list(range(X.shape[2])); nophys = allc[:F_TWIN.start]
    preds, tr = {}, {}
    t = time.time(); gbm = train_gbm(X, Y, allc); tr["gradient_boosting"] = time.time() - t
    gb2 = train_gbm(X, Y, nophys, rounds=350); gb2.name = "gradient_boosting_no_twin"
    v = np.random.default_rng(0).permutation(np.unique(g))[:len(np.unique(g)) // 10]; m = np.isin(g, v)   # whole runs for early stopping
    t = time.time(); gnn, curve = train_gnn(X[~m], Y[~m], X[m], Y[m], a.hidden, a.layers, a.epochs, a.batch); tr["gnn"] = time.time() - t
    rep = lambda A: np.repeat(A[..., None], 3, -1)
    simple = dict(last_value=lambda X: rep(np.repeat(X[..., LAG0][..., None], 3, -1)), twin_rollout=lambda X: rep(X[..., F_TWIN]))
    res = dict(note="All data simulated. Test = runs never used for training or calibration.", train_runs=len(np.unique(g)),
               calibration_runs=len(np.unique(gc)), test_runs=len(np.unique(gt)), test_moments=len(Xt),
               gnn=dict(hidden=a.hidden, layers=a.layers, epochs=a.epochs, parameters=sum(p.numel() for p in gnn.net.parameters()),
                        device="cuda" if torch.cuda.is_available() else "cpu", validation_curve=[round(float(c), 5) for c in curve]),
               train_seconds={k: round(x) for k, x in tr.items()}, models={}, per_scenario={})
    fns = dict(simple, gradient_boosting_no_twin=gb2.predict_nodes, gradient_boosting=gbm.predict_nodes, gnn=gnn.predict_nodes)
    for name, f in fns.items():
        off = conformal_offsets(f(Xc), Yc); p = apply_offsets(f(Xt), off); preds[name] = p
        res["models"][name] = score(p, Yt)
        res["per_scenario"][name] = {s: round(float(np.mean([np.abs(p[sc == i, :, h, 1] - Yt[sc == i, :, h]).mean() for h in range(3)])), 4)
                                     for i, s in enumerate(SCENARIOS)}
        save(name, dict(gradient_boosting=gbm, gradient_boosting_no_twin=gb2, gnn=gnn).get(name), off)
    mean = {k: float(np.mean([v[h]["pinball"] for h in ("5", "10", "15")])) for k, v in res["models"].items()}
    best = min(mean, key=mean.get); res["mean_pinball"] = {k: round(v, 5) for k, v in mean.items()}
    # uncertainty of the winner's lead, resampling whole runs
    runs = np.unique(gt); rng = np.random.default_rng(1); second = sorted(mean, key=mean.get)[1]
    q = np.array(QUANTILES); pl = {k: np.maximum(q * (Yt[..., None] - preds[k]), (q - 1) * (Yt[..., None] - preds[k])).mean((1, 2, 3)) for k in (best, second)}
    d = np.array([(pl[second] - pl[best])[gt == r].mean() for r in runs]); bs = [rng.choice(d, len(d)).mean() for _ in range(2000)]
    res["selected"] = best; res["lead_over_second"] = dict(second=second, mean=round(float(d.mean()), 6), ci95=[round(float(x), 6) for x in np.quantile(bs, [.025, .975])])
    (ROOT / "results/forecast_comparison.json").write_text(json.dumps(res, indent=1))
    (MODELS / "selected.json").write_text(json.dumps(dict(selected=best)))
    for k, v in res["models"].items():
        print(f"{k:28s}", {h: (v[h]["pinball"], v[h]["mae"], v[h]["mae_dense"], v[h]["coverage"], v[h]["recall_upper"], v[h]["precision_upper"]) for h in v})
    print("selected", best, res["lead_over_second"])


if __name__ == "__main__":
    main()
