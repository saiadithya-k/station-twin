"""Turns saved results into tables (results/tables.md, results/summary.json) and charts (results/figures)."""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from .config import ROOT
from .sim.demand import SCENARIOS, SCENARIO_LABELS

RES = ROOT / "results"
INK, MUTE, GRID = "#191919", "#666666", "#e7e7e7"
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
NAMES = dict(no_action="No action", reactive_limit="Reactive, at the limit (4/m²)", reactive_tuned="Reactive, tuned early trigger",
             forecast_at_limit="Forecast, at the limit (4/m² within 10 min)", forecast_rule="Forecast, tuned trigger", forecast_rule_no_uncertainty="Forecast, tuned, uncertainty removed",
             oracle_rule="Same rule, perfect foresight", always_stagger="Fixed: always announce coach by coach", stagger_reactive="Fixed measure + reactive, tuned", stagger_forecast="Fixed measure + forecast, tuned", rl="RL agent", rl_no_forecast="RL agent, forecast removed", search="Simulation search",
             search_no_uncertainty="Simulation search, uncertainty removed")
METRICS = dict(peak_density="Highest density (people/m²)", minutes_over_limit="Minutes above the limit", danger_person_min="Person-minutes above the limit",
               people_exposed="People exposed", wait_min="Waiting per passenger (min)", missed_trains="Missed trains", actions="Actions taken", decision_ms="Decision time (ms)")
RUSH = [s for s in SCENARIOS if s != "normal"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": MUTE, "xtick.color": MUTE, "ytick.color": INK, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": .7, "axes.axisbelow": True, "savefig.dpi": 160, "savefig.bbox": "tight"})


def ci(x, n=4000, seed=0):
    x = np.asarray(x, float); r = np.random.default_rng(seed); b = x[r.integers(0, len(x), (n, len(x)))].mean(1); return x.mean(), *np.quantile(b, [.025, .975])


def reduction(d, a, b, col, scen=None, seed=0):
    """How much lower `a` is than `b`, as a share of b, on the same evenings. Runs are resampled in pairs, within scenario."""
    d = d[d.scenario.isin(scen)] if scen is not None else d
    A = d[d.policy == a].set_index(["scenario", "seed", "behaviour"])[col]; B = d[d.policy == b].set_index(["scenario", "seed", "behaviour"])[col]
    j = pd.concat([A, B], axis=1, keys=["a", "b"]).dropna(); r = np.random.default_rng(seed); g = [x.values for _, x in j.groupby(level=0)]; bs = []
    for _ in range(4000):
        s = [x[r.integers(0, len(x), len(x))] for x in g]; m = np.mean([x.mean(0) for x in s], 0); bs.append(1 - m[0] / max(m[1], 1e-9))
    m = np.mean([x.mean(0) for x in g], 0); return dict(reduction=float(1 - m[0] / max(m[1], 1e-9)), low=float(np.quantile(bs, .025)), high=float(np.quantile(bs, .975)), runs=len(j))


def dots(ax, rows, colours, xlabel):
    y = np.arange(len(rows))[::-1]
    for yi, (lab, m, lo, hi), c in zip(y, rows, colours):
        ax.plot([lo, hi], [yi, yi], color=c, lw=2, solid_capstyle="round"); ax.plot(m, yi, "o", color=c, ms=8, mec="white", mew=1.5)
    ax.set_yticks(y, [r[0] for r in rows]); ax.set_xlabel(xlabel); ax.grid(axis="y", visible=False); ax.set_ylim(-.6, len(rows) - .4); ax.set_xlim(left=0)


def colour(p):
    return {"no_action": "#8a8a8a", "reactive_limit": ORANGE, "reactive_tuned": ORANGE, "oracle_rule": "#8a8a8a", "always_stagger": YELLOW, "stagger_reactive": YELLOW, "stagger_forecast": YELLOW, "rl": MAGENTA, "rl_no_forecast": MAGENTA,
            "search": AQUA, "search_no_uncertainty": AQUA}.get(p, BLUE)


def title(fig, t, sub="Simulated data. Dots are means, lines are 95% confidence intervals."):
    fig.suptitle(t, x=.01, ha="left", fontsize=12.5, fontweight="bold", y=1.0); fig.text(.01, .955 if fig.get_figheight() > 4 else .93, sub, fontsize=9, color=MUTE, va="top")


def fmt(k, v):
    return f"{v:.2f}" if k in ("peak_density", "wait_min") else f"{v:,.1f}" if k in ("minutes_over_limit", "decision_ms", "actions") else f"{v:,.0f}"


def build():
    F = RES / "figures"; F.mkdir(exist_ok=True, parents=True); T = ["# Results", "", "All values are simulated. Brackets are 95% bootstrap confidence intervals.", ""]; S = {}
    d = pd.read_csv(RES / "main.csv"); pol = [p for p in NAMES if p in set(d.policy)]; n = int(d.groupby(["policy", "scenario"]).size().min()); S["runs_per_scenario"] = n
    # tables per scenario
    for sc in SCENARIOS + ("rush",):
        x = d[d.scenario.isin(RUSH)] if sc == "rush" else d[d.scenario == sc]
        T += [f"## {'All six crowded scenarios together' if sc == 'rush' else SCENARIO_LABELS[sc]} ({n} unseen runs{' each' if sc == 'rush' else ''})", "",
              "| Policy | " + " | ".join(METRICS.values()) + " |", "|---|" + "---:|" * len(METRICS)]
        for p in pol:
            g = x[x.policy == p]; row = []
            for k in METRICS:
                m, lo, hi = ci(g[k]); row.append(fmt(k, m) if k in ("decision_ms", "actions") else f"{fmt(k, m)} [{fmt(k, lo)}, {fmt(k, hi)}]")
                S.setdefault("means", {}).setdefault(sc, {}).setdefault(p, {})[k] = round(float(m), 3)
            T.append(f"| {NAMES[p]} | " + " | ".join(row) + " |")
        T.append("")
    # head-to-head reductions
    pairs = [("forecast_rule", "reactive_limit"), ("forecast_rule", "reactive_tuned"), ("forecast_at_limit", "reactive_limit"), ("forecast_rule", "forecast_rule_no_uncertainty"), ("oracle_rule", "reactive_limit"),
             ("reactive_limit", "no_action"), ("reactive_tuned", "reactive_limit"), ("forecast_rule", "no_action"), ("search", "reactive_limit"), ("search", "reactive_tuned"), ("search", "forecast_rule"), ("search", "search_no_uncertainty"),
             ("always_stagger", "forecast_rule"), ("stagger_forecast", "stagger_reactive"), ("stagger_forecast", "always_stagger"), ("rl", "always_stagger"), ("search", "always_stagger"), ("search", "rl"), ("rl", "reactive_limit"), ("rl", "reactive_tuned"), ("rl", "rl_no_forecast"), ("rl", "forecast_rule"), ("search", "no_action"), ("rl", "no_action")]
    S["reductions"] = {f"{a} vs {b}": {k: {q: round(v, 4) for q, v in reduction(d, a, b, k, RUSH).items()} for k in ("danger_person_min", "people_exposed", "minutes_over_limit", "objective")} for a, b in pairs if {a, b} <= set(pol)}
    T += ["## Paired comparisons over the six crowded scenarios", "", "How much lower the first policy is than the second on the same evenings. Negative means worse.", "",
          "| Comparison | Person-minutes above limit | People exposed | Minutes above limit |", "|---|---:|---:|---:|"]
    pc = lambda r: f"{r['reduction'] * 100:.0f}% [{r['low'] * 100:.0f}, {r['high'] * 100:.0f}]"
    for a, b in pairs:
        k = f"{a} vs {b}"
        if k in S["reductions"]:
            r = S["reductions"][k]; T.append(f"| {NAMES[a]} vs {NAMES[b].lower()} | {pc(r['danger_person_min'])} | {pc(r['people_exposed'])} | {pc(r['minutes_over_limit'])} |")
    T.append("")
    # figure: main result per scenario
    show = [p for p in ("no_action", "reactive_limit", "reactive_tuned", "forecast_at_limit", "forecast_rule", "always_stagger", "rl", "search", "oracle_rule") if p in pol]
    fig, ax = plt.subplots(2, 3, figsize=(12.5, 7), sharey=True)
    for a, sc in zip(ax.ravel(), RUSH):
        dots(a, [(NAMES[p], *ci(d[(d.policy == p) & (d.scenario == sc)].danger_person_min)) for p in show], [colour(p) for p in show], "Person-minutes above 4 people/m²"); a.set_title(SCENARIO_LABELS[sc], loc="left", fontsize=10.5)
    fig.tight_layout(rect=(0, 0, 1, .92)); title(fig, "Dangerous crowding by policy and scenario", f"Simulated data, {n} unseen evenings per scenario. Dots are means, lines are 95% confidence intervals."); fig.savefig(F / "main_result.png"); plt.close(fig)
    # figure: what each part adds
    comp = [c for c in (("forecast_rule", "reactive_tuned", "Rule: add the forecast"), ("forecast_rule", "forecast_rule_no_uncertainty", "Rule: add uncertainty"), ("rl", "rl_no_forecast", "RL: add the forecast"),
                        ("search", "search_no_uncertainty", "Search: add uncertainty"), ("rl", "forecast_rule", "RL instead of the forecast rule"), ("search", "forecast_rule", "Search instead of the forecast rule"), ("search", "rl", "Search instead of RL"), ("rl", "always_stagger", "RL instead of the fixed measure"), ("search", "always_stagger", "Search instead of the fixed measure"), ("stagger_forecast", "stagger_reactive", "Forecast, on top of the fixed measure")) if {c[0], c[1]} <= set(pol)]
    fig, a = plt.subplots(figsize=(8.5, 4.8)); y = np.arange(len(comp))[::-1]; S["ablation"] = {}
    for yi, (p, q, lab) in zip(y, comp):
        r = reduction(d, p, q, "danger_person_min", RUSH); S["ablation"][lab] = {k: round(v, 4) for k, v in r.items()}
        a.plot([r["low"] * 100, r["high"] * 100], [yi, yi], color=colour(p), lw=2); a.plot(r["reduction"] * 100, yi, "o", color=colour(p), ms=8, mec="white", mew=1.5)
    a.axvline(0, color="#8a8a8a", lw=1); a.set_yticks(y, [c[2] for c in comp]); a.grid(axis="y", visible=False); a.set_xlabel("Fewer person-minutes above the limit (%). Left of zero means worse.")
    fig.tight_layout(rect=(0, 0, 1, .9)); title(fig, "What each part adds, six crowded scenarios together"); fig.savefig(F / "ablation.png"); plt.close(fig)
    # figure: value of the forecast at every trigger level
    if (RES / "tuning.csv").exists():
        t = pd.read_csv(RES / "tuning.csv"); fig, a = plt.subplots(figsize=(7.5, 4)); S["trigger_sweep"] = {}
        for key, lab, c, ls in (("tune_r_{}", "Reacts to the present", ORANGE, "-"), ("tune_f_{}_5", "5 min forecast", "#84b9f3", "-"), ("tune_f_{}_10", "10 min forecast", BLUE, "-"), ("tune_f_{}_15", "15 min forecast", "#0f4a96", "-"), ("tune_o_{}_15", "Perfect 15 min foresight", "#8a8a8a", "--")):
            xs = [x for x in (1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0) if key.format(x) in set(t.policy)]; ys = [t[t.policy == key.format(x)].danger_person_min.mean() for x in xs]
            S["trigger_sweep"][lab] = dict(zip(map(str, xs), [round(float(v), 1) for v in ys])); a.plot(xs, ys, ls, color=c, lw=2, marker="o", ms=6, mec="white", label=lab)
        a.set_ylim(0); a.set_xlabel("Density that triggers action (people/m²)"); a.set_ylabel("Person-minutes above 4 people/m²"); a.legend(frameon=False, fontsize=9)
        fig.tight_layout(rect=(0, 0, 1, .9)); title(fig, "The same rule, triggered by the present or by a forecast", "Simulated tuning evenings, not the evaluation runs. Means over six crowded scenarios."); fig.savefig(F / "forecast_value.png"); plt.close(fig)
    # estimation
    if (RES / "estimation.csv").exists():
        e = pd.read_csv(RES / "estimation.csv"); T += ["## Crowd estimation (step 6)", "", "Mean absolute error in people/m². Dense = zones truly at or above 2/m².", "", "| Scenario | Raw camera count | Twin estimate | Raw, dense zones | Twin estimate, dense zones |", "|---|---:|---:|---:|---:|"]; S["estimation"] = {}
        for sc in SCENARIOS:
            g = e[e.scenario == sc]; m = g[["raw", "est", "raw_dense", "est_dense"]].mean(); T.append(f"| {SCENARIO_LABELS[sc]} | {m.raw:.3f} | {m.est:.3f} | {m.raw_dense:.2f} | {m.est_dense:.2f} |")
        i = reduction(pd.concat([e.assign(policy="est", behaviour="n", v=e.est), e.assign(policy="raw", behaviour="n", v=e.raw)]), "est", "raw", "v"); S["estimation"] = {k: round(float(v), 4) for k, v in i.items()}
        q = e.dropna(); i = reduction(pd.concat([q.assign(policy="est", behaviour="n", v=q.est_dense), q.assign(policy="raw", behaviour="n", v=q.raw_dense)]), "est", "raw", "v"); S["estimation_dense"] = {k: round(float(v), 4) for k, v in i.items()}
        T += ["", f"Overall error reduction {S['estimation']['reduction'] * 100:.0f}% [{S['estimation']['low'] * 100:.0f}, {S['estimation']['high'] * 100:.0f}]; in dense zones {S['estimation_dense']['reduction'] * 100:.0f}% [{S['estimation_dense']['low'] * 100:.0f}, {S['estimation_dense']['high'] * 100:.0f}].", ""]
    # forecasts
    fj = ROOT / "results/forecast_comparison.json"; lab = dict(last_value="Last value", twin_rollout="Twin rollout (physics only)", gradient_boosting_no_twin="Gradient boosting, no twin input", gradient_boosting="Gradient boosting", gnn="Spatio-temporal GNN")
    if fj.exists():
        f = json.loads(fj.read_text()); S["forecast"] = {k: f[k] for k in ("mean_pinball", "selected", "lead_over_second", "test_runs", "train_runs")}
        T += [f"## Forecasts on {f['test_runs']} unseen runs (step 7)", "", "Target: highest density in the five minutes ending at the horizon, if controls stay as they are.", "",
              "| Model | Horizon | Pinball loss | MAE | MAE, dense zones | 80% band coverage | Coverage, dense zones | Danger caught by upper bound | Precision of upper bound |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for k, v in f["models"].items():
            for h, r in v.items():
                T.append(f"| {lab[k]} | {h} min | {r['pinball']:.4f} | {r['mae']:.3f} | {r['mae_dense']:.2f} | {r['coverage'] * 100:.0f}% | {r['coverage_dense'] * 100:.0f}% | {r['recall_upper'] * 100:.0f}% | {r['precision_upper'] * 100:.0f}% |")
        T.append(""); fig, a = plt.subplots(figsize=(7.5, 3.8)); xs = [5, 10, 15]
        for k, c, ls in (("last_value", "#8a8a8a", "-"), ("twin_rollout", ORANGE, "-"), ("gradient_boosting_no_twin", BLUE, "--"), ("gradient_boosting", BLUE, "-"), ("gnn", AQUA, "-")):
            a.plot(xs, [f["models"][k][str(h)]["pinball"] for h in xs], ls, color=c, lw=2, marker="o", ms=7, mec="white", label=lab[k])
        a.set_xticks(xs); a.set_ylim(0); a.set_xlabel("Minutes ahead"); a.set_ylabel("Pinball loss (lower is better)"); a.legend(frameon=False, fontsize=9)
        fig.tight_layout(rect=(0, 0, 1, .9)); title(fig, "Forecast error on unseen evenings", f"Simulated data, {f['test_runs']} test runs."); fig.savefig(F / "forecast_models.png"); plt.close(fig)
    # alarms
    if (RES / "alarms.csv").exists():
        a = pd.read_csv(RES / "alarms.csv"); g = a.groupby("alarm")[["events", "missed", "lead_sum", "lead_n", "alarms", "false_alarms"]].sum(); S["alarms"] = {}
        nm = {"reactive:4.0": "Current estimate at 4/m²", "reactive:3.0": "Current estimate at 3/m²", "reactive:2.0": "Current estimate at 2/m²", "last_value:upper": "Last value, upper bound", "twin_rollout:upper": "Twin rollout, upper bound", "gradient_boosting:upper": "Gradient boosting, upper bound",
              "gradient_boosting:median": "Gradient boosting, median", "gnn:upper": "GNN, upper bound", "gnn:median": "GNN, median"}
        T += ["## Warning time and alarms", "", "Measured on evenings where nobody acts, so that a prevented crush is not counted as a false alarm. An event is a zone reaching 4/m² after 10 quiet minutes.", "",
              "| Alarm | Events | Missed or no warning | Mean warning time (min) | Alarms | False alarms |", "|---|---:|---:|---:|---:|---:|"]
        for k in nm:
            if k in g.index:
                r = g.loc[k]; v = dict(events=int(r.events), missed=float(r.missed / r.events), lead=float(r.lead_sum / max(r.lead_n, 1)), alarms=int(r.alarms), false=float(r.false_alarms / max(r.alarms, 1))); S["alarms"][k] = {q: round(w, 3) for q, w in v.items()}
                T.append(f"| {nm[k]} | {v['events']} | {v['missed'] * 100:.0f}% | {v['lead']:.1f} | {v['alarms']} | {v['false'] * 100:.0f}% |")
        T.append("")
    # behaviour shift
    if (RES / "shift.csv").exists():
        s = pd.read_csv(RES / "shift.csv"); bl = dict(low_compliance="Only 30% follow directions", narrow_stairs="Stairs carry 25% fewer people", more_people="25% more passengers", fast_reaction="People react much faster", ignore_calls="60% ignore coach-by-coach calls"); S["shift"] = {}
        T += ["## Changed passenger behaviour", "", "Person-minutes above the limit when the station behaves differently from what every model was trained on.", "", "| Policy | " + " | ".join(bl.values()) + " |", "|---|" + "---:|" * len(bl)]; P = [p for p in NAMES if p in set(s.policy)]
        for p in P:
            r = [ci(s[(s.policy == p) & (s.behaviour == b)].danger_person_min) for b in bl]; S["shift"][p] = {b: round(x[0], 1) for b, x in zip(bl, r)}; T.append(f"| {NAMES[p]} | " + " | ".join(f"{m:,.0f} [{lo:,.0f}, {hi:,.0f}]" for m, lo, hi in r) + " |")
        T.append(""); fig, ax = plt.subplots(1, 5, figsize=(16, 3.6), sharey=True)
        for a, b in zip(ax, bl):
            dots(a, [(NAMES[p], *ci(s[(s.policy == p) & (s.behaviour == b)].danger_person_min)) for p in P], [colour(p) for p in P], "Person-minutes above the limit"); a.set_title(bl[b], loc="left", fontsize=10)
        fig.tight_layout(rect=(0, 0, 1, .88)); title(fig, "When passengers do not behave as assumed"); fig.savefig(F / "behaviour_shift.png"); plt.close(fig)
    # simulator validation and micro model
    v = ROOT / "results/simulator_validation.json"
    if v.exists():
        v = json.loads(v.read_text()); fig, ax = plt.subplots(1, 2, figsize=(10, 3.8)); L = v["level_speed_vs_lab"]; x = [r["density"] for r in L]
        ax[0].fill_between(x, [r["lab_low"] for r in L], [r["lab_high"] for r in L], color="#c2c2c2", alpha=.6, lw=0, label="Laboratory data, Seyfried et al. 2005"); ax[0].plot(x, [r["simulated"] for r in L], color=BLUE, lw=2, label="Simulator"); ax[0].set_title("Level ground", loc="left", fontsize=10.5)
        for k, c, l in (("emergent_stairs_up", BLUE, "Stairs up"), ("emergent_stairs_down", ORANGE, "Stairs down")):
            r = sorted(v[k], key=lambda z: z["density"]); ax[1].plot([z["density"] for z in r], [z["published"] for z in r], color=c, lw=1.5, ls="--"); ax[1].plot([z["density"] for z in r], [z["speed"] for z in r], "o", color=c, ms=6, mec="white", label=l + ", simulated runs")
        ax[1].plot([], [], color=MUTE, ls="--", lw=1.5, label="Weidmann 1993"); ax[1].set_title("Stairs, controlled one-way runs", loc="left", fontsize=10.5)
        for a in ax:
            a.set_ylim(0); a.set_xlabel("People per m²"); a.set_ylabel("Walking speed (m/s)"); a.legend(frameon=False, fontsize=8.5)
        fig.tight_layout(rect=(0, 0, 1, .9)); title(fig, "Simulated walking speed against published measurements", "Level ground is compared with an independent experiment; stairs test the implementation of the curve."); fig.savefig(F / "simulator_validation.png"); plt.close(fig)
    m = ROOT / "results/micro_comparison.json"
    if m.exists():
        m = json.loads(m.read_text()); T += ["## Fast simulator against individual people (JuPedSim, step 10)", "", "| Surge | People | Peak landing density, detailed | fast | Stair flow per m per min, detailed | fast | Time for 95% to cross (s), detailed | fast |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
        for c in m["cases"]:
            a, b = c["detailed"], c["fast"]; T.append(f"| {c['label']} | {c['people']} | {a['peak_landing_density']} | {b['peak_landing_density']} | {a['stair_flow_per_m_min']} | {b['stair_flow_per_m_min']} | {a['t95_s']:.0f} | {b['t95_s']:.0f} |")
        q = m["mean_abs_difference_percent"]; T += ["", f"Mean absolute difference: peak density {q['peak_landing_density']}%, stair flow {q['stair_flow_per_m_min']}%, clearing time {q['t95_s']}%.", ""]
    (RES / "tables.md").write_text("\n".join(T)); (RES / "summary.json").write_text(json.dumps(S, indent=1)); print("wrote", RES / "tables.md", "and", len(list(F.glob("*.png"))), "charts")


if __name__ == "__main__":
    build()
