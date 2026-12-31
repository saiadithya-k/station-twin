"""Turns saved results into results/tables.md, results/summary.json and results/figures/*.png."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from .config import ROOT
from .sim.core import LEVEL, walk_speed
from .sim.demand import SCENARIO_LABELS, SCENARIOS
from .stats import compare, holm, mean_ci

RES = ROOT / "results"
CROWDED = [s for s in SCENARIOS if s != "normal"]
INK, MUTE, GRID = "#191919", "#666666", "#e7e7e7"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA, GREY = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#8a8a8a"
NAMES = {
    "no_action": "No action",
    "reactive_limit": "Reactive at the limit (4/m²)",
    "gating": "Feedback gating (published method)",
    "reactive_tuned": "Reactive, tuned",
    "forecast_tuned": "Forecast rule, tuned",
    "habit": "Habit: coach-by-coach calls",
    "habit_reactive": "Habit + reactive, tuned",
    "habit_forecast": "Habit + forecast, tuned",
    "rl": "RL agent",
    "search_single": "Search on one twin",
    "search": "Search on the twin ensemble",
    "search_no_forecast": "Search, forecast removed",
    "habit_search": "Habit + ensemble search",
    "oracle": "Search with perfect knowledge",
}
COLOUR = {
    "no_action": GREY,
    "reactive_limit": ORANGE,
    "gating": ORANGE,
    "reactive_tuned": ORANGE,
    "forecast_tuned": BLUE,
    "habit": YELLOW,
    "habit_reactive": YELLOW,
    "habit_forecast": BLUE,
    "rl": MAGENTA,
    "search_single": AQUA,
    "search": AQUA,
    "search_no_forecast": AQUA,
    "habit_search": AQUA,
    "oracle": GREY,
}
METRICS = {
    "danger_person_min": "Person-min above limit",
    "people_exposed": "People exposed",
    "minutes_over_limit": "Minutes above limit",
    "peak_density": "Highest density",
    "missed_trains": "Missed trains",
    "wait_min": "Wait per person (min)",
    "actions": "Actions",
    "decision_ms": "Decision (ms)",
}
# the planned comparisons; Holm's correction covers all of them together
PLANNED = [
    ("forecast_tuned", "reactive_limit", "Forecast rule vs reacting at the limit"),
    ("forecast_tuned", "reactive_tuned", "Forecast rule vs tuned reacting"),
    ("habit_forecast", "habit_reactive", "Forecast vs reacting, both on top of the habit"),
    ("reactive_tuned", "gating", "Tuned reacting vs published gating"),
    ("habit", "forecast_tuned", "Habit alone vs forecast rule"),
    ("habit_search", "habit_reactive", "Habit + ensemble search vs best simple method"),
    ("habit_search", "habit", "Habit + ensemble search vs habit alone"),
    ("search", "habit_reactive", "Ensemble search vs best simple method"),
    ("search", "search_single", "Ensemble search vs one twin"),
    ("search", "rl", "Ensemble search vs RL"),
    ("rl", "habit", "RL vs habit alone"),
    ("search", "search_no_forecast", "Search: with vs without the forecast"),
    ("search", "no_action", "Ensemble search vs no action"),
]
CONDITION_LABELS = {
    "nominal": "As assumed",
    "obey_10": "10% obey coach calls",
    "obey_all": "All obey coach calls",
    "follow_20": "20% follow directions",
    "stairs_minus_25": "Stairs carry 25% less",
    "demand_plus_20": "20% more people",
    "react_fast": "Fast reactions",
    "counterflow_double": "Double counterflow loss",
    "camera_error_double": "Double camera error",
}
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9.5,
        "axes.edgecolor": "#c2c2c2",
        "axes.labelcolor": MUTE,
        "xtick.color": MUTE,
        "ytick.color": INK,
        "text.color": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.7,
        "axes.axisbelow": True,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
    }
)


def heading(fig, text: str, sub: str) -> None:
    h = fig.get_figheight()
    fig.suptitle(text, x=0.01, ha="left", fontsize=12.5, fontweight="bold", y=1 + 0.12 / h)
    fig.text(0.01, 1 - 0.16 / h, sub, fontsize=9, color=MUTE, va="top")


def save(fig, name: str) -> None:
    f = RES / "figures"
    f.mkdir(parents=True, exist_ok=True)
    fig.savefig(f / f"{name}.png")
    plt.close(fig)


def fmt(k: str, v: float) -> str:
    return (
        f"{v:.2f}"
        if k in ("peak_density", "wait_min")
        else f"{v:,.1f}" if k in ("minutes_over_limit", "decision_ms", "actions") else f"{v:,.0f}"
    )


def md(head: list[str], rows: list[list[str]]) -> list[str]:
    return [
        "| " + " | ".join(head) + " |",
        "|---|" + "---:|" * (len(head) - 1),
        *["| " + " | ".join(r) + " |" for r in rows],
        "",
    ]


def dots(ax, d: pd.DataFrame, pol: Sequence[str], col: str = "danger_person_min") -> None:
    y = np.arange(len(pol))[::-1]
    for yi, p in zip(y, pol):
        m, lo, hi = mean_ci(d[d.policy == p][col])
        ax.plot([lo, hi], [yi, yi], color=COLOUR[p], lw=2, solid_capstyle="round")
        ax.plot(m, yi, "o", color=COLOUR[p], ms=8, mec="white", mew=1.5)
    ax.set_yticks(y, [NAMES[p] for p in pol])
    ax.grid(axis="y", visible=False)
    ax.set_ylim(-0.6, len(pol) - 0.4)
    ax.set_xlim(left=0)


def main_tables(T: list[str], S: dict) -> None:
    d = pd.read_csv(RES / "main.csv")
    pol = [p for p in NAMES if p in set(d.policy)]
    n = int(d.groupby(["policy", "scenario"]).size().min())
    crowded = d[d.scenario.isin(CROWDED)]
    S["evenings_per_scenario"] = n
    S["means"] = {}
    S["worst_evening"] = {p: round(float(crowded[crowded.policy == p].danger_person_min.max())) for p in pol}
    for sc, x in [("crowded", crowded)] + [(s, d[d.scenario == s]) for s in SCENARIOS]:
        T += [
            f"## {'All six crowded scenarios' if sc == 'crowded' else SCENARIO_LABELS[sc]} ({n} unseen evenings{' each' if sc == 'crowded' else ''})",
            "",
        ]
        rows = []
        for p in pol:
            g = x[x.policy == p]
            S["means"].setdefault(sc, {})[p] = {k: round(float(g[k].mean()), 3) for k in METRICS}

            def cell(k):
                return (
                    fmt(k, g[k].mean())
                    if k in ("actions", "decision_ms")
                    else "{} [{}, {}]".format(*(fmt(k, v) for v in mean_ci(g[k])))
                )

            rows.append([NAMES[p], *[cell(k) for k in METRICS]])
        T += md(["Policy", *METRICS.values()], rows)
    todo = [c for c in PLANNED if {c[0], c[1]} <= set(pol)]
    res = holm([compare(crowded, a, b) | dict(label=lab) for a, b, lab in todo])
    S["planned"] = res
    exposed = {(a, b): compare(crowded, a, b, "people_exposed") for a, b, _ in todo}

    def pct(c):
        return f"{c['reduction'] * 100:.0f}% [{c['low'] * 100:.0f}, {c['high'] * 100:.0f}]"

    T += [
        "## Planned comparisons over the six crowded scenarios",
        "",
        "How much lower the first is than the second on the same evenings; negative means worse. p-values come from a paired sign-flip test, "
        f"corrected with Holm's method for all {len(res)} comparisons.",
        "",
    ]
    T += md(
        [
            "Comparison",
            "Less dangerous crowding",
            "Fewer people exposed",
            "Better / worse evenings",
            "p",
            "p, corrected",
        ],
        [
            [
                c["label"],
                pct(c),
                pct(exposed[c["first"], c["second"]]),
                f"{c['better']} / {c['worse']}",
                f"{c['p']:.4f}",
                f"{c['p_holm']:.4f}",
            ]
            for c in res
        ],
    )
    S["planned_exposed"] = {f"{a} vs {b}": v for (a, b), v in exposed.items()}
    fig, ax = plt.subplots(figsize=(9, 0.42 * len(res) + 1.4))
    y = np.arange(len(res))[::-1]
    for yi, c in zip(y, res):
        sure = c["p_holm"] < 0.05
        ax.plot([c["low"] * 100, c["high"] * 100], [yi, yi], color=COLOUR[c["first"]], lw=2)
        ax.plot(
            c["reduction"] * 100,
            yi,
            "o",
            ms=8,
            mew=1.8,
            mec=COLOUR[c["first"]],
            color=COLOUR[c["first"]] if sure else "white",
        )
    ax.axvline(0, color=GREY, lw=1)
    ax.set_yticks(y, [c["label"] for c in res])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Less dangerous crowding (%). Left of zero means worse.")
    heading(
        fig,
        "Planned comparisons",
        f"Simulated, {res[0]['evenings']} paired evenings. Filled = significant after Holm's correction. Lines are 95% intervals.",
    )
    save(fig, "planned_comparisons")
    show = [
        p
        for p in (
            "no_action",
            "gating",
            "reactive_limit",
            "reactive_tuned",
            "forecast_tuned",
            "habit",
            "habit_reactive",
            "rl",
            "search_single",
            "search",
            "habit_search",
            "oracle",
        )
        if p in pol
    ]
    fig, ax = plt.subplots(2, 3, figsize=(12.5, 7), sharey=True)
    for a, sc in zip(ax.ravel(), CROWDED):
        dots(a, d[d.scenario == sc], show)
        a.set_title(SCENARIO_LABELS[sc], loc="left", fontsize=10.5)
        a.set_xlabel("Person-minutes above 4 people/m²")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    heading(
        fig,
        "Dangerous crowding by policy and scenario",
        f"Simulated, {n} unseen evenings per scenario. Dots are means, lines are 95% intervals.",
    )
    save(fig, "main_result")
    viol = [c for c in d.columns if c.startswith("viol_")]
    S["safety_audit_main"] = {c[5:]: int(d[c].sum()) for c in viol} | dict(evenings=len(d))


def sensitivity(T: list[str], S: dict) -> None:
    f = RES / "sensitivity.csv"
    if not f.exists():
        return
    d = pd.read_csv(f)
    pol = [p for p in NAMES if p in set(d.policy)]
    con = [c for c in CONDITION_LABELS if c in set(d.condition)]
    M = d.pivot_table(index="policy", columns="condition", values="danger_person_min").loc[pol, con]
    S["sensitivity"] = M.round(0).to_dict()
    n = int(d.groupby(["policy", "condition"]).size().min())
    T += [
        "## Which assumptions change the conclusions",
        "",
        f"Person-minutes above the limit, {n} evenings per cell. Bold = lowest. No model was retrained or tuned for these conditions.",
        "",
    ]
    T += md(
        ["Policy", *[CONDITION_LABELS[c] for c in con]],
        [
            [
                NAMES[p],
                *[
                    f"**{M.loc[p, c]:,.0f}**" if M.loc[p, c] == M[c].min() else f"{M.loc[p, c]:,.0f}"
                    for c in con
                ],
            ]
            for p in pol
        ],
    )
    S["sensitivity_search_vs_simple"] = {
        c: compare(d[d.condition == c], "search", "habit_reactive") for c in con
    }
    T += ["Ensemble search against the best simple method, per condition (exploratory, no correction):", ""]
    T += md(
        ["Condition", "Less dangerous crowding", "95% interval", "p"],
        [
            [
                CONDITION_LABELS[c],
                f"{r['reduction'] * 100:.0f}%",
                f"{r['low'] * 100:.0f} to {r['high'] * 100:.0f}%",
                f"{r['p']:.3f}",
            ]
            for c, r in S["sensitivity_search_vs_simple"].items()
        ],
    )
    R = M / M.loc["no_action"] * 100
    fig, ax = plt.subplots(figsize=(11.5, 0.45 * len(pol) + 1.6))
    ax.imshow(R.to_numpy(), cmap="Blues", vmin=0, vmax=130, aspect="auto")
    ax.grid(False)
    for i in range(len(pol)):
        for j in range(len(con)):
            v = R.iloc[i, j]
            ax.text(
                j,
                i,
                f"{v:.0f}",
                ha="center",
                va="center",
                color="white" if v > 75 else INK,
                fontweight="bold" if v == R.iloc[:, j].min() else "normal",
            )
    ax.set_yticks(range(len(pol)), [NAMES[p] for p in pol])
    ax.set_xticks(range(len(con)), [CONDITION_LABELS[c].replace(" ", "\n", 1) for c in con], fontsize=8.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    heading(
        fig,
        "Dangerous crowding when an assumption is wrong",
        "Simulated. No action = 100 in each column; lower is better; bold = lowest.",
    )
    save(fig, "sensitivity")


def stress(T: list[str], S: dict) -> None:
    f = RES / "stress.csv"
    if not f.exists():
        return
    d = pd.read_csv(f)
    pol = [p for p in NAMES if p in set(d.policy)]
    con = list(dict.fromkeys(d.condition))
    share = d.assign(exposed_share=d.people_exposed / d.passengers)
    rows = []
    for c in con:
        for p in pol:
            g = share[(share.condition == c) & (share.policy == p)]
            v = {
                k: float(g[k].mean())
                for k in (
                    "danger_person_min",
                    "minutes_over_limit",
                    "exposed_share",
                    "missed_trains",
                    "passengers",
                )
            }
            hard = int(
                g[
                    [
                        x
                        for x in g.columns
                        if x.startswith("viol_")
                        and x[5:]
                        in (
                            "no_way_out",
                            "closed_fob_used",
                            "reversed_while_occupied_as_seen",
                            "too_many_changes",
                            "paused_too_long",
                        )
                    ]
                ]
                .to_numpy()
                .sum()
            )
            soft = int(
                g[["viol_reversed_while_occupied_in_truth", "viol_sent_to_crowded_fob_in_truth"]]
                .to_numpy()
                .sum()
            )
            S.setdefault("stress", {}).setdefault(c, {})[p] = {k: round(x, 3) for k, x in v.items()} | dict(
                hard=hard, truth=soft
            )
            rows.append(
                [
                    f"{c.replace('_', ' ')}, {NAMES[p].lower()}",
                    f"{v['passengers']:,.0f}",
                    f"{v['danger_person_min']:,.0f}",
                    f"{v['minutes_over_limit']:.0f}",
                    f"{v['exposed_share'] * 100:.0f}%",
                    f"{v['missed_trains']:,.0f}",
                    str(hard),
                    str(soft),
                ]
            )
    T += [
        "## Stress tests",
        "",
        "Averages over festival and closed-FOB evenings. *Rule broken* counts hard safety rules broken as the system saw things. *Misled* counts orders that were safe by the estimate but not in truth.",
        "",
    ]
    T += md(
        [
            "Condition and policy",
            "Passengers",
            "Person-min above limit",
            "Minutes above limit",
            "Exposed",
            "Missed trains",
            "Rule broken",
            "Misled",
        ],
        rows,
    )
    fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.7))
    dem = [c for c in con if c.startswith("demand_")]
    cam = ["demand_1.0"] + [c for c in con if c.startswith("cameras_lost")]
    for a, cs, xs, lab in (
        (ax[0], dem, [float(c.split("_")[1]) for c in dem], "Passengers, relative to a festival evening"),
        (ax[1], cam, [0] + [int(c.split("_")[-1]) for c in cam[1:]], "Cameras that never report (%)"),
    ):
        for p in pol:
            a.plot(
                xs,
                [S["stress"][c][p]["minutes_over_limit"] for c in cs],
                color=COLOUR[p],
                lw=2,
                ls="--" if p == "habit_search" else "-",
                marker="o",
                ms=7,
                mec="white",
                label=NAMES[p],
            )
        a.set_xlabel(lab)
        a.set_ylabel("Minutes with a zone above the limit")
        a.set_ylim(0)
    ax[0].legend(frameon=False, fontsize=8.5)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    heading(fig, "Where the system breaks", "Simulated. Means over festival and closed-FOB evenings.")
    save(fig, "stress")
    f = RES / "large.csv"
    if f.exists():
        g = pd.read_csv(f)
        S["large"] = {
            p: {
                k: round(float(x[k].mean()), 2)
                for k in ("danger_person_min", "people_exposed", "passengers", "decision_ms", "missed_trains")
            }
            for p, x in g.groupby("policy")
        }
        T += ["## Larger station (10 platforms, 53 zones)", ""] + md(
            [
                "Policy",
                "Passengers",
                "Person-min above limit",
                "People exposed",
                "Missed trains",
                "Decision (ms)",
            ],
            [
                [
                    NAMES[p],
                    f"{v['passengers']:,.0f}",
                    f"{v['danger_person_min']:,.0f}",
                    f"{v['people_exposed']:,.0f}",
                    f"{v['missed_trains']:,.0f}",
                    f"{v['decision_ms']:.1f}",
                ]
                for p, v in S["large"].items()
            ],
        )


def estimation(T: list[str], S: dict) -> None:
    f = RES / "estimation.csv"
    if not f.exists():
        return
    e = pd.read_csv(f)
    S["estimation"] = {}
    rows = []
    for k, g in e.groupby("members"):
        v = dict(
            raw=g.raw.mean(),
            est=g.est.mean(),
            raw_dense=g.raw_dense.sum() / g.dense_cells.sum(),
            est_dense=g.est_dense.sum() / g.dense_cells.sum(),
        )
        S["estimation"][int(k)] = {a: round(float(b), 4) for a, b in v.items()}
        rows.append(
            [
                f"{k} twin{'s' if k > 1 else ''}",
                f"{v['raw']:.4f}",
                f"{v['est']:.4f}",
                f"{v['raw_dense']:.3f}",
                f"{v['est_dense']:.3f}",
            ]
        )
    T += [
        "## Crowd estimation",
        "",
        "Mean absolute error in people/m². Camera errors follow those measured on real photos.",
        "",
    ] + md(["Estimator", "Raw camera", "Estimate", "Raw, dense zones", "Estimate, dense zones"], rows)


def forecasts(T: list[str], S: dict) -> None:
    f = ROOT / "results/forecast_comparison.json"
    if not f.exists():
        return
    r = json.loads(f.read_text())
    lab = dict(
        last_value="Last value",
        twin_rollout="Twin ensemble rollout",
        gradient_boosting_no_twin="Gradient boosting, no twin input",
        gradient_boosting_no_spread="Gradient boosting, no ensemble spread",
        gradient_boosting="Gradient boosting",
        gnn="Graph network",
    )
    S["forecast"] = {
        k: r[k]
        for k in (
            "mean_pinball",
            "selected",
            "lead_over_second",
            "test_runs",
            "train_runs",
            "unseen_conditions",
        )
    }
    T += [
        f"## Forecasts on {r['test_runs']} unseen evenings",
        "",
        "*Warned zones* are those whose upper value is at least 2 people/m²; the 80% band should hold 80% there too.",
        "",
    ]
    T += md(
        [
            "Model",
            "Horizon",
            "Pinball loss",
            "MAE",
            "MAE, dense",
            "Coverage",
            "Coverage, warned zones",
            "Danger caught by upper value",
            "Precision of upper value",
        ],
        [
            [
                lab[k],
                f"{h} min",
                f"{v['pinball']:.4f}",
                f"{v['mae']:.3f}",
                f"{v['mae_dense']:.2f}",
                *[
                    f"{v[c] * 100:.0f}%"
                    for c in ("coverage", "coverage_warned", "recall_upper", "precision_upper")
                ],
            ]
            for k, m in r["models"].items()
            for h, v in m.items()
        ],
    )
    u = r["unseen_conditions"]
    shifts = list(next(iter(u["behaviour"].values())))
    nm = dict(
        demand="30% more people",
        stair_cap="Stairs carry 25% less",
        react_scale="Fast reactions",
        comply="Almost nobody complies",
    )
    base = r["mean_pinball"]
    T += [
        "### Unseen conditions",
        "",
        "Pinball loss (coverage in warned zones). First column: ordinary unseen evenings.",
        "",
    ]
    T += md(
        ["Model", "New evenings", *[nm[s] for s in shifts]],
        [
            [
                lab[k],
                f"{base[k]:.4f}",
                *[f"{v[s]['pinball']:.4f} ({v[s]['coverage_warned'] * 100:.0f}%)" for s in shifts],
            ]
            for k, v in u["behaviour"].items()
        ],
    )
    T += md(
        [
            "Scenario left out of training",
            "Graph network without it",
            "Graph network with it",
            "Twin rollout",
        ],
        [
            [
                SCENARIO_LABELS[s],
                *[
                    f"{v[k]['pinball']:.4f} ({v[k]['coverage_warned'] * 100:.0f}%)"
                    for k in ("trained_without_it", "trained_with_it", "twin_rollout")
                ],
            ]
            for s, v in u["left_out_scenario"].items()
        ],
    )
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    xs = [5, 10, 15]
    for k, c, ls in (
        ("last_value", GREY, "-"),
        ("twin_rollout", ORANGE, "-"),
        ("gradient_boosting_no_twin", BLUE, "--"),
        ("gradient_boosting", BLUE, "-"),
        ("gnn", AQUA, "-"),
    ):
        ax[0].plot(
            xs,
            [r["models"][k][str(h)]["pinball"] for h in xs],
            ls,
            color=c,
            lw=2,
            marker="o",
            ms=7,
            mec="white",
            label=lab[k],
        )
    ax[0].set_xticks(xs)
    ax[0].set_ylim(0)
    ax[0].set_xlabel("Minutes ahead")
    ax[0].set_ylabel("Pinball loss (lower is better)")
    ax[0].legend(frameon=False, fontsize=8.5)
    cats = ["New evenings"] + [nm[s] for s in shifts]
    y = np.arange(len(cats))[::-1]
    for k, c, o in (("twin_rollout", ORANGE, 0.2), ("gradient_boosting", BLUE, 0), ("gnn", AQUA, -0.2)):
        ax[1].plot(
            [base[k]] + [u["behaviour"][k][s]["pinball"] for s in shifts],
            y + o,
            "o",
            color=c,
            ms=8,
            mec="white",
            label=lab[k],
        )
    ax[1].set_yticks(y, cats)
    ax[1].set_xlim(0)
    ax[1].set_xlabel("Pinball loss")
    ax[1].grid(axis="y", visible=False)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    heading(
        fig,
        "Forecast error, on familiar and unfamiliar evenings",
        f"Simulated. Left: {r['test_runs']} new evenings. Right: conditions the models never saw in training.",
    )
    save(fig, "forecast_models")


def validation(T: list[str], S: dict) -> None:
    f = ROOT / "data/real/pedestrian_speed_density.json"
    if f.exists():
        r = json.loads(f.read_text())
        one, two = r["one_way"], r["two_way"]
        err = [walk_speed(x["density"], *LEVEL, 0.05) - x["speed"] for x in one + two]
        S["real_level_speed"] = dict(
            bins=len(err),
            mean_abs_error=round(float(np.mean(np.abs(err))), 3),
            bias=round(float(np.mean(err)), 3),
        )
        fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.9))
        g = np.linspace(0.1, 5.3, 200)
        v = np.array([walk_speed(x, *LEVEL, 0.05) for x in g])
        for a, k in ((ax[0], lambda d, s: s), (ax[1], lambda d, s: d * s * 60)):
            for pts, c, name in (
                (one, ORANGE, "Real people, one-way corridor"),
                (two, MAGENTA, "Real people, two-way corridor"),
            ):
                a.plot(
                    [p["density"] for p in pts],
                    [k(p["density"], p["speed"]) for p in pts],
                    "o",
                    color=c,
                    ms=7,
                    mec="white",
                    label=name,
                )
                a.vlines(
                    [p["density"] for p in pts],
                    [k(p["density"], p["low"]) for p in pts],
                    [k(p["density"], p["high"]) for p in pts],
                    color=c,
                    lw=1,
                    alpha=0.6,
                )
            a.plot(g, k(g, v), color=BLUE, lw=2, label="Simulator")
            a.set_xlabel("People per m²")
            a.set_ylim(0)
        ax[0].set_ylabel("Walking speed (m/s)")
        ax[1].set_ylabel("People per metre of width per minute")
        ax[1].axhline(82, color=GREY, ls="--", lw=1)
        ax[1].text(5.2, 84, "Green Guide limit", ha="right", fontsize=8.5, color=MUTE)
        ax[0].legend(frameon=False, fontsize=8.5)
        fig.tight_layout(rect=(0, 0, 1, 0.92))
        heading(
            fig,
            "Simulator against real people",
            "Points: Jülich laboratory recordings, 14 runs. Bars: middle 80% of one-second samples.",
        )
        save(fig, "simulator_validation")
    f = ROOT / "results/micro_comparison.json"
    if f.exists():
        m = json.loads(f.read_text())
        old = ROOT / "results/history/v1_micro.json"
        S["micro"] = {k: m[k] for k in ("mean_abs_difference_percent", "correlation_across_cases")}
        T += ["## Fast simulator against individual people (JuPedSim)", ""] + md(
            [
                "Surge",
                "People",
                "Peak landing density: detailed",
                "fast",
                "Stair flow per m per min: detailed",
                "fast",
                "Time for 95% (s): detailed",
                "fast",
            ],
            [
                [
                    c["label"],
                    str(c["people"]),
                    *[
                        f"{c[w][k]:.{p}f}"
                        for k, p in (("peak_landing_density", 1), ("stair_flow_per_m_min", 0), ("t95_s", 0))
                        for w in ("detailed", "fast")
                    ],
                ]
                for c in m["cases"]
            ],
        )
        q = m["mean_abs_difference_percent"]
        T += [
            f"Mean absolute difference: peak density {q['peak_landing_density']}%, stair flow {q['stair_flow_per_m_min']}%, clearing time {q['t95_s']}%."
        ]
        if old.exists():
            o = json.loads(old.read_text())["mean_abs_difference_percent"]
            T += [
                f"Before the queue fix in version 2: {o['peak_landing_density']}%, {o['stair_flow_per_m_min']}% and {o['t95_s']}%."
            ]
        T += [""]


def build() -> None:
    T = [
        "# Results",
        "",
        "Everything here is simulated unless it says otherwise. Brackets are 95% bootstrap intervals.",
        "",
    ]
    S: dict = {}
    for part in (main_tables, sensitivity, stress, estimation, forecasts, validation):
        part(T, S)
    (RES / "tables.md").write_text("\n".join(T), encoding="utf-8")
    (RES / "summary.json").write_text(json.dumps(S, indent=1), encoding="utf-8")
    print("wrote", Path(RES) / "tables.md")


if __name__ == "__main__":
    build()
