"""Step 11 test set: explanations for situations from simulated evenings, plus deliberately corrupted texts.

python -m stationtwin.explain.evaluate                    # template and verifier
python -m stationtwin.explain.evaluate --ollama llama3.2  # also a real local LLM
"""

import argparse
import json
import re

import numpy as np

from ..config import ROOT
from ..decision.loop import Evening
from ..decision.rules import ForecastPlaybook
from ..forecast.models import load
from ..safety.actions import ACTIONS, LABELS
from ..sim.demand import SCENARIOS
from .engine import OllamaLLM, explain, fact_sheet, retrieve, verify


def situations(per=30):
    out = []
    fc = load()
    for i, sc in enumerate(SCENARIOS):
        e = Evening(sc, 60_000 + i, fc)
        p = ForecastPlaybook(3.0, 15)
        rng = np.random.default_rng(i)
        mine = []
        while not e.done:
            ctx = e.observe()
            a = p.decide(ctx)
            mine.append(fact_sheet(ctx, a))
            e.act(a)
        busy = [f for f in mine if f["action"] != "noop"]
        quiet = [f for f in mine if f["action"] == "noop"]
        k = min(len(busy), per // 2)
        out += [busy[j] for j in rng.permutation(len(busy))[:k]] + [
            quiet[j] for j in rng.permutation(len(quiet))[: per - k]
        ]
    return out


def corrupt(text, facts, rng):
    """One realistic LLM mistake: a changed number, an invented number, a wrong source, another action or a promise."""
    kind = int(rng.integers(5))
    if kind == 0:
        m = [x for x in re.finditer(r"(?<![\w.\-])\d+\.\d", text)]
        x = m[int(rng.integers(len(m)))]
        return (
            "changed number",
            text[: x.start()] + f"{float(x.group()) + rng.choice([.3, .7, 1.1]):.1f}" + text[x.end() :],
        )
    if kind == 1:
        return "invented number", text + f" This protects about {int(rng.integers(210, 990))} passengers."
    if kind == 2:
        return "invented source", text + " This follows national guidance [NDMA-9]."
    if kind == 3:
        other = [
            a
            for a in ACTIONS
            if a not in ("noop", facts["action"]) and LABELS[a].lower() not in facts["action_label"].lower()
        ]
        return (
            "other action",
            text + f" You could also {LABELS[other[int(rng.integers(len(other)))]].lower()}.",
        )
    return "safety promise", text + " This will prevent any accident."


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ollama")
    a = parser.parse_args()
    rng = np.random.default_rng(0)
    S = situations()
    llm = OllamaLLM(a.ollama) if a.ollama else None
    bad = 0
    caught: dict[str, list[int]] = {}
    by: dict[str, int] = {}
    rej: list[str] = []
    for f in S:
        r = explain(None, f["action"], facts=f, llm=llm)
        docs = retrieve(f"{f['action_label']} {f['zone']} ")
        bad += bool(verify(r["text"], f, docs))
        by[r["written_by"]] = by.get(r["written_by"], 0) + 1
        rej += r["rejected"][:1]
        k, t = corrupt(explain(None, f["action"], facts=f)["text"], f, rng)
        c = caught.setdefault(k, [0, 0])
        c[0] += bool(verify(t, f, docs))
        c[1] += 1
    out = dict(
        situations=len(S),
        shown_with_unsupported_content=bad,
        written_by=by,
        first_reasons_llm_text_was_rejected=rej[:20],
        corrupted_texts_caught={k: f"{v[0]}/{v[1]}" for k, v in caught.items()},
        llm_note=(
            None
            if llm
            else "No real LLM was run in this evaluation; the figures cover the template and the verifier."
        ),
    )
    (ROOT / "results/explanations.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
