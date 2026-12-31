"""Grounded explanations. The recommendation is already fixed when this code runs: an LLM may only phrase it.

facts (simulator) + retrieved passages (official documents) -> text -> verifier -> shown, or replaced by a template
"""

import json
import re
import urllib.request
from functools import lru_cache

import numpy as np
import yaml

from ..config import ROOT, limit
from ..safety.actions import ACTIONS, LABELS

WORDS = dict(
    zero=0,
    one=1,
    two=2,
    three=3,
    four=4,
    five=5,
    six=6,
    seven=7,
    eight=8,
    nine=9,
    ten=10,
    eleven=11,
    twelve=12,
    fifteen=15,
    twenty=20,
    thirty=30,
    forty=40,
    fifty=50,
    sixty=60,
    hundred=100,
    thousand=1000,
    half=0.5,
    double=2,
    twice=2,
)
NAMES = re.compile(
    r"\b(?:FOB|Platforms?|platforms?)\s\d(?:-\d)?(?:\sto\s\d(?:-\d)?)?|\[[A-Z]+-\d\]|one-way|two-way|coach by coach"
)


@lru_cache
def passages():
    return yaml.safe_load((ROOT / "docs/knowledge/passages.yaml").read_text())


def _terms(text: str) -> list[str]:
    """Words of a text, lightly stemmed, without the commonest ones."""
    stop = {
        "the",
        "a",
        "an",
        "and",
        "or",
        "of",
        "to",
        "in",
        "on",
        "for",
        "is",
        "are",
        "be",
        "at",
        "with",
        "that",
        "their",
        "them",
        "when",
    }
    return [
        w[:-1] if w.endswith("s") and len(w) > 3 else w
        for w in re.findall(r"[a-z]+", text.lower())
        if w not in stop
    ]


@lru_cache
def _index() -> tuple[dict[str, int], np.ndarray, np.ndarray]:
    """TF-IDF over the short document collection."""
    docs = [_terms(p["topics"] + " " + p["text"]) for p in passages()]
    vocab = {w: i for i, w in enumerate(sorted({w for d in docs for w in d}))}
    tf = np.zeros((len(docs), len(vocab)))
    for i, d in enumerate(docs):
        for w in d:
            tf[i, vocab[w]] += 1
    idf = np.log((1 + len(docs)) / (1 + (tf > 0).sum(0))) + 1
    m = tf * idf
    return vocab, idf, m / np.linalg.norm(m, axis=1, keepdims=True)


def retrieve(query: str, k: int = 2) -> list[dict]:
    """The passages closest to the query. Passages that share no word with it are never returned."""
    vocab, idf, m = _index()
    q = np.zeros(len(vocab))
    for w in _terms(query):
        if w in vocab:
            q[vocab[w]] += idf[vocab[w]]
    s = m @ q
    return [passages()[i] for i in np.argsort(-s, kind="stable")[:k] if s[i] > 0]


def fact_sheet(ctx, action, table=None):
    """Every number an explanation is allowed to use, each with a name."""
    st = ctx.twin.st
    b, f = ctx.belief, ctx.forecast
    m = st.monitored
    c = int(m[np.argmax(np.maximum(b.density, f.upper.max(0) if f is not None else 0)[m])])
    facts = dict(
        action=action,
        action_label=LABELS[action],
        zone=st.labels[c],
        minute=int(b.minute),
        clock=f"{17 + int(b.minute) // 60:02d}:{int(b.minute) % 60:02d}",
        density_now=round(float(b.density[c]), 1),
        danger_limit=limit("danger_density"),
    )
    if f is not None:
        h = int(np.argmax(f.median[:, c]))
        facts.update(
            horizon=int(f.horizons[h]),
            forecast=round(float(f.median[h, c]), 1),
            forecast_low=round(float(f.lower[h, c]), 1),
            forecast_high=round(float(f.upper[h, c]), 1),
        )
    if b.missing > 0.1:
        facts["sensors_missing_percent"] = int(round(b.missing * 100))
    if table:
        d = {a: v for a, v, _ in table}
        if action in d and "noop" in d and action != "noop":
            facts.update(harm_score_action=int(round(d[action])), harm_score_no_change=int(round(d["noop"])))
    return facts


def template(facts, docs):
    s = []
    if "forecast" in facts:
        s.append(
            f"{facts['zone']} is at about {facts['density_now']} people/m². Within {facts['horizon']} minutes it is forecast to reach "
            f"{facts['forecast']} (likely range {facts['forecast_low']} to {facts['forecast_high']}); the danger limit is {facts['danger_limit']:g}."
        )
    else:
        s.append(
            f"{facts['zone']} is at about {facts['density_now']} people/m²; the danger limit is {facts['danger_limit']:g}."
        )
    s.append(
        "No change is recommended." if facts["action"] == "noop" else f"Recommended: {facts['action_label']}."
    )
    if "harm_score_action" in facts:
        s.append(
            f"In the twin's rollout this gives a harm score of {facts['harm_score_action']}, against {facts['harm_score_no_change']} with no change (lower is better)."
        )
    if "sensors_missing_percent" in facts:
        s.append(f"Caution: {facts['sensors_missing_percent']}% of cameras are not reporting.")
    if docs:
        s.append(f"{docs[0]['text']} [{docs[0]['id']}]")
    return " ".join(s)


def numbers(text):
    t = NAMES.sub(" ", text).replace(",", "")
    found = []
    clock = re.findall(r"\b\d{1,2}:\d{2}\b", t)
    t = re.sub(r"\b\d{1,2}:\d{2}\b", " ", t)
    found += [float(x) for x in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", t)]
    found += [WORDS[w] for w in re.findall(r"[a-z]+", t.lower()) if w in WORDS and w != "one"]
    return found, clock


def verify(text, facts, docs):
    """Returns a list of problems; empty means every number, source and action is supported."""
    ok = {float(v) for k, v in facts.items() if isinstance(v, (int, float))} | set(
        numbers(facts["action_label"])[0]
    )
    bad = []
    cited = re.findall(r"\[([A-Z]+-\d)\]", text)
    known = {d["id"]: d for d in docs}
    for i in cited:
        if i not in known:
            bad.append(f"unknown source {i}")
        else:
            ok |= set(numbers(known[i]["text"])[0])
    n, clocks = numbers(text)
    bad += [f"unsupported number {x:g}" for x in n if not any(abs(x - y) < 1e-6 for y in ok)]
    bad += [f"unsupported time {c}" for c in clocks if c != facts["clock"]]
    low = text.lower()
    for a in ACTIONS:
        if (
            a not in ("noop", facts["action"])
            and LABELS[a].lower() in low
            and LABELS[a].lower() not in facts["action_label"].lower()
        ):
            bad.append(f"mentions a different action: {LABELS[a]}")
    if facts["action"] != "noop" and facts["action_label"].lower() not in low:
        bad.append("does not state the recommended action")
    if re.search(r"\b(guarantee|certified|will prevent|ensures? safety|no risk)", low):
        bad.append("claims certainty about safety")
    return bad


PROMPT = """You explain a crowd-safety recommendation to a station controller in at most 4 short sentences.
Rules: use only the numbers in FACTS or SOURCES, written exactly as given. State the recommended action word for word. Do not suggest any other action.
Cite a source as [ID] if you use it. Do not promise safety.
FACTS: {facts}
SOURCES: {docs}
Explanation:"""


class OllamaLLM:
    """Local model through Ollama; nothing leaves the laptop."""

    def __init__(self, model="llama3.2", url="http://localhost:11434"):
        self.model, self.url, self.name = model, url, f"ollama:{model}"

    def __call__(self, prompt):
        r = urllib.request.Request(
            self.url + "/api/generate",
            json.dumps(
                dict(
                    model=self.model,
                    prompt=prompt,
                    stream=False,
                    options=dict(temperature=0.1, num_predict=220),
                )
            ).encode(),
            {"Content-Type": "application/json"},
        )
        return json.load(urllib.request.urlopen(r, timeout=60))["response"].strip()


def explain(ctx, action, table=None, llm=None, facts=None):
    facts = facts or fact_sheet(ctx, action, table)
    docs = retrieve(
        f"{facts['action_label']} {facts['zone']} {'platform change' if ctx is not None and ctx.belief.pending_change else ''}"
    )
    problems, by = [], "template"
    if llm is not None:
        try:
            text = llm(
                PROMPT.format(
                    facts=json.dumps(facts),
                    docs=json.dumps([{k: d[k] for k in ("id", "text")} for d in docs]),
                )
            )
            problems = verify(text, facts, docs)
            if not problems:
                by = llm.name
        except Exception as e:  # model missing or too slow: the operator still gets an explanation
            problems = [f"LLM unavailable: {type(e).__name__}"]
    if by == "template":
        text = template(facts, docs)
        assert not verify(text, facts, docs), verify(text, facts, docs)
    return dict(
        text=text,
        written_by=by,
        facts=facts,
        sources=[{k: d[k] for k in ("id", "source", "url")} for d in docs],
        rejected=problems,
    )
