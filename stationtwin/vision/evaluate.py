"""Step 11: error of a pretrained crowd counter (DM-Count, trained on UCF-QNRF) on a public dataset it has not
seen (ShanghaiTech). Counts only: no faces, no identities, no tracking, and no images are stored in this repository.

    python -m stationtwin.vision.evaluate --data path/to/ShanghaiTech   (see docs/data_and_licences.md)
"""

import argparse
import json
import re
import time
import urllib.request
from pathlib import Path

import numpy as np
import torch
from torch import nn

from ..config import ROOT

WEIGHTS = "https://github.com/tersekmatija/lwcc_weights/releases/download/v0.1/DM-Count_QNRF.pth"


class DMCount(nn.Module):
    """VGG-19 density regressor from Wang et al. 2020 (github.com/cvlab-stonybrook/DM-Count, MIT)."""

    def __init__(self):
        super().__init__()
        L, c = [], 3
        for v in (
            64,
            64,
            "M",
            128,
            128,
            "M",
            256,
            256,
            256,
            256,
            "M",
            512,
            512,
            512,
            512,
            "M",
            512,
            512,
            512,
            512,
        ):
            if v == "M":
                L.append(nn.MaxPool2d(2, 2))
            else:
                L += [nn.Conv2d(c, v, 3, padding=1), nn.ReLU(True)]
                c = v
        self.features = nn.Sequential(*L)
        self.reg_layer = nn.Sequential(
            nn.Conv2d(512, 256, 3, padding=1), nn.ReLU(True), nn.Conv2d(256, 128, 3, padding=1), nn.ReLU(True)
        )
        self.density_layer = nn.Sequential(nn.Conv2d(128, 1, 1), nn.ReLU())

    def forward(self, x):
        x = nn.functional.interpolate(self.features(x), scale_factor=2, mode="bilinear", align_corners=True)
        return self.density_layer(self.reg_layer(x))


def model():
    f = ROOT / "data/vision/DM-Count_QNRF.pth"
    f.parent.mkdir(parents=True, exist_ok=True)
    if not f.exists():
        urllib.request.urlretrieve(WEIGHTS, f)
    m = DMCount()
    m.load_state_dict(torch.load(f, map_location="cpu", weights_only=True)["model"])
    return m.eval()


def count(net, path, long_side=1000):
    from PIL import Image

    im = Image.open(path).convert("RGB")
    k = min(1.0, long_side / max(im.size))
    im = im.resize((int(im.size[0] * k), int(im.size[1] * k)))
    x = (
        torch.tensor(np.asarray(im), dtype=torch.float32) / 255 - torch.tensor([0.485, 0.456, 0.406])
    ) / torch.tensor([0.229, 0.224, 0.225])
    with torch.no_grad():
        return float(net(x.permute(2, 0, 1)[None]).sum())


def main():
    from scipy.io import loadmat

    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--n", type=int, default=320)
    a = parser.parse_args()
    net = model()
    res: dict = dict(
        model="DM-Count (UCF-QNRF weights)",
        dataset="ShanghaiTech test images (Zhang et al. 2016)",
        note="Real public photos, not simulated and not from any railway.",
    )
    rows: list[tuple] = []
    for part in ("part_A", "part_B"):
        d = Path(a.data) / part / "test_data"
        im = sorted((d / "images").glob("*.jpg"), key=lambda p: int(re.findall(r"\d+", p.stem)[0]))
        pick = [im[i] for i in np.random.default_rng(0).permutation(len(im))[: a.n]]
        counts, found = [], []
        t = time.time()
        for p in pick:
            g = loadmat(d / "ground-truth" / f"GT_{p.stem}.mat")["image_info"][0, 0][0, 0][0]
            counts.append(len(g))
            found.append(count(net, p))
        T, P = np.array(counts), np.array(found)
        e = P - T
        rows += [(part, int(t0), round(float(p0), 1)) for t0, p0 in zip(T, P)]
        res[part] = dict(
            images=len(T),
            mean_people=round(float(T.mean()), 1),
            mae=round(float(np.abs(e).mean()), 1),
            rmse=round(float((e**2).mean() ** 0.5), 1),
            mean_relative_error=round(float((np.abs(e) / T).mean()), 3),
            bias=round(float(e.sum() / T.sum()), 3),
            seconds_per_image=round((time.time() - t) / len(T), 2),
        )
        print(part, res[part], flush=True)
    (ROOT / "data/real").mkdir(parents=True, exist_ok=True)
    (ROOT / "data/real/counting_errors.csv").write_text(
        "set,people,predicted\n" + "\n".join(",".join(map(str, r)) for r in rows) + "\n"
    )
    (ROOT / "results/vision.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
