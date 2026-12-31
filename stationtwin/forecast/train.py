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
from .dataset import OUT, SHIFTS, SPLITS
from .features import F_TWIN, FEATURES, HIST
from .models import MODELS, QUANTILES, GBMForecaster, apply_offsets, conformal_offsets
from .networks import STGNN, GNNForecaster, pinball, save

LAG0 = FEATURES.index("density_lag0")
F_LOW, F_HIGH = (
    slice(FEATURES.index(f"twin_{k}_5"), FEATURES.index(f"twin_{k}_5") + 3) for k in ("low", "high")
)


def data(split):
    d = np.load(OUT / f"{split}.npz")
    return d["X"], d["Y"], d["scenario"], d["seed"]


def train_gbm(X, Y, cols, rounds=220, rows=450_000):
    import lightgbm as lgb

    rng = np.random.default_rng(0)
    D = GBMForecaster.design(X, cols)
    y = Y.reshape(-1, 3)
    busy = (y.max(1) > 0.5) | (X[..., F_TWIN].reshape(len(y), -1).max(1) > 0.5)
    b = np.where(busy)[0]
    q = np.where(~busy)[0]
    b = rng.choice(b, min(len(b), rows * 2 // 3), replace=False)
    q = rng.choice(q, min(len(q), rows // 3), replace=False)
    ix = np.concatenate([b, q])
    w = np.concatenate([np.full(len(b), busy.sum() / len(b)), np.full(len(q), (~busy).sum() / len(q))])
    models = []
    for h in range(3):
        ds = lgb.Dataset(
            D[ix], y[ix, h], weight=w / w.mean(), categorical_feature=[D.shape[1] - 1], free_raw_data=False
        )
        models.append(
            [
                lgb.train(
                    dict(
                        objective="quantile",
                        alpha=a,
                        num_leaves=63,
                        learning_rate=0.06,
                        min_data_in_leaf=100,
                        feature_fraction=0.8,
                        bagging_fraction=0.8,
                        bagging_freq=1,
                        verbose=-1,
                        seed=0,
                    ),
                    ds,
                    rounds,
                )
                for a in QUANTILES
            ]
        )
    return GBMForecaster(models, cols)


def train_gnn(X, Y, Xv, Yv, hidden, layers, epochs, batch, lr=2e-3):
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(0)
    if dev == "cpu":
        torch.set_num_threads(max(1, torch.get_num_threads()))
    print("GNN device:", dev, torch.cuda.get_device_name(0) if dev == "cuda" else "")
    net = STGNN(X.shape[1], X.shape[2], hidden, layers).to(dev)
    f = X.reshape(-1, X.shape[2])
    net.mu.copy_(torch.tensor(f.mean(0)))
    net.sd.copy_(torch.tensor(np.maximum(f.std(0), 0.05)))
    opt = torch.optim.AdamW(net.parameters(), lr, weight_decay=1e-4)
    steps = epochs * (len(X) // batch)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, lr, total_steps=steps + 1)
    Xt, Yt = torch.tensor(X), torch.tensor(Y)
    best, keep, curve = 1e9, None, []
    amp = dev == "cuda"
    for ep in range(epochs):
        net.train()
        order = torch.randperm(len(X))
        t0 = time.time()
        for i in range(len(X) // batch):
            ix = order[i * batch : (i + 1) * batch]
            x, y = Xt[ix].to(dev), Yt[ix].to(dev)
            with torch.autocast(dev, enabled=amp):
                loss = (pinball(net(x), y) * (1 + 2 * y[..., None])).mean()  # crowded cells matter more
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            sched.step()
        net.eval()
        with torch.no_grad():
            v = np.mean(
                [
                    pinball(net(torch.tensor(Xv[i : i + 512]).to(dev)), torch.tensor(Yv[i : i + 512]).to(dev))
                    .mean()
                    .item()
                    for i in range(0, len(Xv), 512)
                ]
            )
        curve.append(v)
        print(f"epoch {ep + 1}/{epochs} validation pinball {v:.5f} ({time.time() - t0:.0f}s)", flush=True)
        if v < best:
            best, keep = v, {k: a.detach().cpu().clone() for k, a in net.state_dict().items()}
    net.load_state_dict(keep)
    return GNNForecaster(net.cpu()), curve


def score(p, Y, danger=4.0):
    """p: calibrated [moments, cells, horizon, 3]."""
    out = {}
    q = np.array(QUANTILES)
    for h, name in enumerate(("5", "10", "15")):
        y = Y[..., h]
        m = p[:, :, h]
        e = y[..., None] - m
        dense = y >= 2
        hit, up = y >= danger, m[..., 2] >= danger
        med = m[..., 1] >= danger
        r = dict(
            mae=np.abs(e[..., 1]).mean(),
            mae_dense=np.abs(e[..., 1])[dense].mean(),
            pinball=np.maximum(q * e, (q - 1) * e).mean(),
            coverage=((y >= m[..., 0]) & (y <= m[..., 2])).mean(),
            coverage_dense=((y >= m[..., 0]) & (y <= m[..., 2]))[dense].mean(),
            width=(m[..., 2] - m[..., 0]).mean(),
            coverage_warned=((y >= m[..., 0]) & (y <= m[..., 2]))[m[..., 2] >= 2].mean(),
            recall_upper=(hit & up).sum() / hit.sum(),
            precision_upper=(hit & up).sum() / max(up.sum(), 1),
            recall_median=(hit & med).sum() / hit.sum(),
            precision_median=(hit & med).sum() / max(med.sum(), 1),
        )
        out[name] = {k: round(float(v), 4) for k, v in r.items()}
    return out


def register(best, a):
    """Model registry: what was selected, how it was trained, and a hash of every file so a mix-up is noticed at start-up."""
    import hashlib
    from datetime import datetime, timezone

    from .numpy_gnn import export

    d = torch.load(MODELS / "gnn.pt", map_location="cpu", weights_only=True)
    export(d["state"], d["cfg"]["layers"], HIST, MODELS / "gnn.npz")

    def sha(f):
        return hashlib.sha256(f.read_bytes()).hexdigest()

    files = {
        f.name: sha(f)
        for f in sorted(MODELS.iterdir())
        if f.suffix in (".npz", ".npy", ".joblib", ".pt", ".zip")
    }
    (MODELS / "selected.json").write_text(
        json.dumps(
            dict(
                selected=best,
                version=datetime.now(timezone.utc).strftime("%Y.%m.%d-%H%M"),
                settings=vars(a),
                features=FEATURES,
                training_data_sha256=sha(OUT / "train.npz"),
                files=files,
            ),
            indent=1,
        )
    )


def unseen_conditions(fns, X, Y, s_train, Xc, Yc, Xt, Yt, s_test, a):
    """Two harder tests than new random seeds: changed passenger behaviour, and a whole scenario type left out of training."""
    out = dict(behaviour={}, left_out_scenario={})
    Xs, Ys, _, gs = data("shift")
    kind = ((gs - SPLITS["shift"]) // len(SCENARIOS)) % len(SHIFTS)
    q = np.array(QUANTILES)

    def pin(p, y):
        return float(np.maximum(q * (y[..., None] - p), (q - 1) * (y[..., None] - p)).mean())

    def dense(p, y):
        return float(((y >= p[..., 0]) & (y <= p[..., 2]))[p[..., 2] >= 2].mean())

    for name, f in fns.items():
        off = conformal_offsets(f(Xc), Yc)
        p = apply_offsets(f(Xs), off)
        out["behaviour"][name] = {
            str(list(SHIFTS[k])[0]): dict(
                pinball=round(pin(p[kind == k], Ys[kind == k]), 5),
                coverage_warned=round(dense(p[kind == k], Ys[kind == k]), 3),
            )
            for k in range(len(SHIFTS))
        }
    for sc in ("platform_change", "long_delay", "fob_closed"):
        k = SCENARIOS.index(sc)
        m = s_train != k
        v = np.random.default_rng(0).random(len(X)) < 0.05
        net, _ = train_gnn(
            X[m & ~v], Y[m & ~v], X[m & v], Y[m & v], a.hidden, a.layers, max(4, a.epochs // 2), a.batch
        )
        t = s_test == k
        res = {}
        for lab, f in (
            ("trained_without_it", net.predict_nodes),
            ("trained_with_it", fns["gnn"]),
            ("twin_rollout", fns["twin_rollout"]),
        ):
            c = np.load(OUT / "calib.npz")["scenario"] != k
            off = conformal_offsets(f(Xc[c]), Yc[c])
            p = apply_offsets(f(Xt[t]), off)
            res[lab] = dict(pinball=round(pin(p, Yt[t]), 5), coverage_warned=round(dense(p, Yt[t]), 3))
        out["left_out_scenario"][sc] = res
        print("left out", sc, res, flush=True)
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--hidden", type=int, default=64)
    parser.add_argument("--layers", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=14)
    parser.add_argument("--batch", type=int, default=256)
    a = parser.parse_args()
    X, Y, str_, g = data("train")
    Xc, Yc, _, gc = data("calib")
    Xt, Yt, sc, gt = data("test")
    assert not (set(g) & set(gc) or set(g) & set(gt) or set(gc) & set(gt)), "splits must not share runs"
    allc = list(range(X.shape[2]))
    nophys = allc[: F_LOW.start]
    single = [c for c in allc if c not in range(F_LOW.start, F_TWIN.start)]
    preds, tr = {}, {}
    t = time.time()
    gbm = train_gbm(X, Y, allc)
    tr["gradient_boosting"] = time.time() - t
    gb2 = train_gbm(X, Y, nophys)
    gb2.name = "gradient_boosting_no_twin"
    gb3 = train_gbm(X, Y, single)
    gb3.name = "gradient_boosting_no_spread"  # ensemble mean only, disagreement removed
    v = np.random.default_rng(0).permutation(np.unique(g))[: len(np.unique(g)) // 10]
    m = np.isin(g, v)  # whole runs for early stopping
    t = time.time()
    gnn, curve = train_gnn(X[~m], Y[~m], X[m], Y[m], a.hidden, a.layers, a.epochs, a.batch)
    tr["gnn"] = time.time() - t

    def rep(A):
        return np.repeat(A[..., None], 3, -1)

    simple = dict(
        last_value=lambda X: rep(np.repeat(X[..., LAG0][..., None], 3, -1)),
        twin_rollout=lambda X: np.sort(np.stack([X[..., F_LOW], X[..., F_TWIN], X[..., F_HIGH]], -1), -1),
    )
    res = dict(
        note="All data simulated. Test = runs never used for training or calibration.",
        train_runs=len(np.unique(g)),
        calibration_runs=len(np.unique(gc)),
        test_runs=len(np.unique(gt)),
        test_moments=len(Xt),
        gnn=dict(
            hidden=a.hidden,
            layers=a.layers,
            epochs=a.epochs,
            parameters=sum(p.numel() for p in gnn.net.parameters()),
            device="cuda" if torch.cuda.is_available() else "cpu",
            validation_curve=[round(float(c), 5) for c in curve],
        ),
        train_seconds={k: round(x) for k, x in tr.items()},
        models={},
        per_scenario={},
    )
    fns = dict(
        simple,
        gradient_boosting_no_twin=gb2.predict_nodes,
        gradient_boosting_no_spread=gb3.predict_nodes,
        gradient_boosting=gbm.predict_nodes,
        gnn=gnn.predict_nodes,
    )
    for name, f in fns.items():
        off = conformal_offsets(f(Xc), Yc)
        p = apply_offsets(f(Xt), off)
        preds[name] = p
        res["models"][name] = score(p, Yt)
        res["per_scenario"][name] = {
            s: round(
                float(np.mean([np.abs(p[sc == i, :, h, 1] - Yt[sc == i, :, h]).mean() for h in range(3)])), 4
            )
            for i, s in enumerate(SCENARIOS)
        }
        save(
            name,
            dict(
                gradient_boosting=gbm, gradient_boosting_no_twin=gb2, gradient_boosting_no_spread=gb3, gnn=gnn
            ).get(name),
            off,
        )
    mean = {k: float(np.mean([v[h]["pinball"] for h in ("5", "10", "15")])) for k, v in res["models"].items()}
    order = sorted(mean, key=lambda k: mean[k])
    best, second = order[:2]
    res["mean_pinball"] = {k: round(v, 5) for k, v in mean.items()}
    # uncertainty of the winner's lead, resampling whole runs
    runs = np.unique(gt)
    rng = np.random.default_rng(1)
    q = np.array(QUANTILES)
    pl = {
        k: np.maximum(q * (Yt[..., None] - preds[k]), (q - 1) * (Yt[..., None] - preds[k])).mean((1, 2, 3))
        for k in (best, second)
    }
    d = np.array([(pl[second] - pl[best])[gt == r].mean() for r in runs])
    bs = [rng.choice(d, len(d)).mean() for _ in range(2000)]
    if (
        np.quantile(bs, 0.025) <= 0
    ):  # a tie on the main score: take the one that is better where it is crowded

        def dense(k):
            return np.mean([res["models"][k][h]["mae_dense"] for h in ("5", "10", "15")])

        best = min((best, second), key=dense)
        res["tie_broken_by"] = "mean absolute error in dense zones"
    res["selected"] = best
    res["lead_over_second"] = dict(
        lowest_loss=order[0],
        second=order[1],
        mean=round(float(d.mean()), 6),
        ci95=[round(float(x), 6) for x in np.quantile(bs, [0.025, 0.975])],
    )
    res["unseen_conditions"] = unseen_conditions(fns, X, Y, str_, Xc, Yc, Xt, Yt, sc, a)
    (ROOT / "results/forecast_comparison.json").write_text(json.dumps(res, indent=1))
    register(best, a)
    for k, v in res["models"].items():
        print(
            f"{k:28s}",
            {
                h: (
                    v[h]["pinball"],
                    v[h]["mae"],
                    v[h]["mae_dense"],
                    v[h]["coverage"],
                    v[h]["recall_upper"],
                    v[h]["precision_upper"],
                )
                for h in v
            },
        )
    print("selected", best, res["lead_over_second"])


if __name__ == "__main__":
    main()
