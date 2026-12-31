import numpy as np
import pytest

from stationtwin.decision.loop import Evening
from stationtwin.decision.rules import ForecastPlaybook, NoAction
from stationtwin.explain.engine import explain, retrieve, verify
from stationtwin.forecast.features import FEATURES, featurize
from stationtwin.forecast.models import apply_offsets, conformal_offsets, load
from stationtwin.sim.demand import SCENARIOS

FACTS = dict(
    action="reroute_fob2",
    action_label="Direct passengers to FOB 2",
    zone="FOB 1 landing, concourse",
    minute=95,
    clock="18:35",
    density_now=2.1,
    danger_limit=4.0,
    horizon=10,
    forecast=4.6,
    forecast_low=3.2,
    forecast_high=5.9,
)
DOCS = retrieve("Direct passengers to FOB 2 FOB 1 landing")


def test_estimate_beats_raw_counts():
    raw = est = 0
    for sc in SCENARIOS:
        e = Evening(sc, 123, keep=True)
        e.run(NoAction())
        m = e.real.st.monitored
        raw += np.mean([np.abs(x["raw"] - x["true"])[m].mean() for x in e.trace])
        est += np.mean([np.abs(x["est"] - x["true"])[m].mean() for x in e.trace])
    assert est < raw


def test_twin_never_learns_of_a_change_before_control_does():
    e = Evening("platform_change", 7)
    k = next(i for i, x in enumerate(e.real.plan) if x["new_plat"] >= 0)
    at = e.real.plan[k]["decided_at"]
    assert e.twin.sim.plan[k]["new_plat"] == -1
    while e.real.minute < at - 1:
        e.observe()
        assert e.twin.sim.tplat_new[k] == -1 and not e.ctx.belief.pending_change
    while e.real.minute < at + 1:
        e.observe()
    assert e.ctx.belief.pending_change


def test_features_are_finite_and_complete():
    e = Evening("festival", 9)
    for _ in range(70):
        ctx = e.observe()
    X = featurize(ctx)
    assert X.shape == (e.real.st.n, len(FEATURES)) and np.isfinite(X).all()


def test_conformal_band_reaches_its_target_on_fresh_data():
    r = np.random.default_rng(0)

    def make(n):
        return (lambda y: (np.repeat((y + r.normal(0, 0.3, y.shape))[..., None], 3, -1).clip(0), y))(
            r.uniform(0, 5, (n, 35, 3))
        )

    p, y = make(400)
    off = conformal_offsets(p, y)
    p, y = make(400)
    q = apply_offsets(p, off)
    assert abs(((y >= q[..., 0]) & (y <= q[..., 2])).mean() - 0.8) < 0.03


@pytest.mark.parametrize("name", ["last_value", "twin_rollout", "gradient_boosting", "gnn"])
def test_saved_forecasters_run_in_the_loop(name):
    if name == "gradient_boosting":
        pytest.importorskip("lightgbm")
    e = Evening("two_trains", 11, load(name))
    for _ in range(100):
        e.minute(ForecastPlaybook())
    f = e.ctx.forecast
    assert (
        (f.lower <= f.median + 1e-6).all()
        and (f.median <= f.upper + 1e-6).all()
        and f.upper.shape == (3, e.real.st.n)
    )


def test_good_explanation_passes_and_bad_ones_fail():
    good = explain(None, "reroute_fob2", facts=FACTS)["text"]
    assert not verify(good, FACTS, DOCS)
    for bad in (
        "Direct passengers to FOB 2. Density will reach 4.9.",
        "Direct passengers to FOB 2, which saves two hundred people.",
        "Direct passengers to FOB 2 [NDMA-9].",
        "Direct passengers to FOB 2 and pause entry.",
        "Density is 2.1.",
        "Direct passengers to FOB 2. This will prevent an accident.",
        "Direct passengers to FOB 2 at 18:40.",
    ):
        assert verify(bad, FACTS, DOCS), bad


class Fake:
    name = "fake-llm"

    def __init__(self, text):
        self.text = text

    def __call__(self, prompt):
        return self.text


def test_llm_text_is_used_only_when_supported():
    ok = explain(
        None,
        "reroute_fob2",
        facts=FACTS,
        llm=Fake(
            "Direct passengers to FOB 2. The landing may reach 4.6 people/m² in 10 minutes, above the limit of 4."
        ),
    )
    assert ok["written_by"] == "fake-llm"
    bad = explain(
        None, "reroute_fob2", facts=FACTS, llm=Fake("Direct passengers to FOB 2. 700 people are at risk.")
    )
    assert bad["written_by"] == "template" and bad["rejected"] and "700" not in bad["text"]


def test_numpy_network_equals_the_pytorch_one():
    torch = pytest.importorskip("torch")
    from stationtwin.forecast.models import MODELS
    from stationtwin.forecast.networks import STGNN, GNNForecaster
    from stationtwin.forecast.numpy_gnn import NumpyGNN

    d = torch.load(MODELS / "gnn.pt", map_location="cpu", weights_only=True)
    net = STGNN(**d["cfg"])
    net.load_state_dict(d["state"])
    x = np.random.default_rng(0).normal(0, 3, (4, d["cfg"]["n_nodes"], d["cfg"]["n_feat"])).astype(np.float32)
    assert (
        np.abs(GNNForecaster(net).predict_nodes(x) - NumpyGNN(MODELS / "gnn.npz").predict_nodes(x)).max()
        < 1e-4
    )


def test_network_stays_sane_on_inputs_it_never_saw():
    """Version 2 bug: a feature that was constant in training blew up when it first changed."""
    from stationtwin.forecast.models import MODELS
    from stationtwin.forecast.numpy_gnn import NumpyGNN

    x = np.zeros((1, 35, len(FEATURES)), np.float32)
    x[..., 0:46] = 1e4
    assert np.abs(NumpyGNN(MODELS / "gnn.npz").predict_nodes(x)).max() < 30


def test_a_swapped_model_file_is_refused(monkeypatch):
    from stationtwin.forecast import models

    fake = {"selected": "gnn", "files": {"gnn_offsets.npy": "0" * 64}}
    monkeypatch.setattr(models, "registry", lambda: fake)
    with pytest.raises(models.ModelMismatch):
        models.load("gnn")


def test_dashboard_runs_without_the_research_packages():
    """The page must not need PyTorch, pandas, LightGBM or scikit-learn."""
    import subprocess
    import sys

    code = "import sys, stationtwin.dashboard.server; print([m for m in ('torch','pandas','lightgbm','sklearn','matplotlib') if m in sys.modules])"
    assert (
        subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, check=True
        ).stdout.strip()
        == "[]"
    )


def test_ensemble_members_disagree_but_share_the_cameras():
    e = Evening("festival", 4)
    for _ in range(90):
        e.observe()
    n = np.array([m.sim.N for m in e.twin.members])
    assert len(n) == 3 and n.std(0).max() > 0
    assert np.abs(e.ctx.belief.density - e.real.density)[e.real.st.monitored].mean() < 0.2
