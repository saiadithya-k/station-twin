import numpy as np
import pytest

pd = pytest.importorskip("pandas")

from stationtwin.stats import compare, holm  # noqa: E402


def frame(shift, n=60, seed=0):
    r = np.random.default_rng(seed)
    base = r.gamma(2, 500, n)
    rows = [
        dict(policy=p, scenario=f"s{i % 3}", seed=i, condition="nominal", danger_person_min=v)
        for i in range(n)
        for p, v in (("b", base[i]), ("a", base[i] * shift + r.normal(0, 30)))
    ]
    return pd.DataFrame(rows)


def test_finds_a_real_difference_and_its_size():
    c = compare(frame(0.7), "a", "b")
    assert 0.25 < c["reduction"] < 0.35 and c["low"] > 0.2 and c["p"] < 0.001 and c["evenings"] == 60


def test_does_not_invent_a_difference():
    ps = [compare(frame(1.0, seed=s), "a", "b", n=1000)["p"] for s in range(40)]
    assert np.mean(np.array(ps) < 0.05) <= 0.15


def test_holm_is_monotone_and_never_smaller_than_raw():
    r = holm([dict(p=p) for p in (0.01, 0.04, 0.03, 0.5)])
    assert (
        all(x["p_holm"] >= x["p"] for x in r)
        and np.isclose(r[0]["p_holm"], 0.04)
        and np.isclose(r[2]["p_holm"], 0.09)
    )
