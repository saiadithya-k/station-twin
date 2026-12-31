# Station Twin

A digital twin of a busy, fictional Indian railway junction. It estimates crowding from noisy camera counts, forecasts it 5, 10 and 15 minutes ahead, and recommends actions that must pass a coded safety layer.

**Everything here is simulated.** It is a research prototype. It is not certified for safety, and nothing in it shows that it would prevent a real accident.

![Dashboard](docs/images/dashboard.png)

## The question and the answer

*How much does acting on a forecast reduce dangerous crowding, compared with reacting only after a density limit is crossed?*

On 180 unseen simulated evenings (30 in each of six crowded scenarios), measured in person-minutes above 4 people/m²:

| Comparison on the same evenings | Less dangerous crowding | 95% interval |
|---|---:|---:|
| Forecast rule against the same rule reacting at the limit | **32%** | 18 to 44% |
| Forecast rule against the same rule with an early, tuned trigger | 18% | -1 to 34% |
| Forecast rule, but acting only when the middle forecast reaches the limit | -2% | -19 to 13% |
| Simulation search against reacting at the limit | 49% | 32 to 63% |

So a forecast helped, but only when its trigger was tuned and its uncertainty was used. Part of the gain can be had without a forecast, by reacting earlier.

**Three findings I did not expect**

1. **A simple habit beat the clever policies.** Announcing platforms coach by coach all evening, one fixed action, left 43% [22, 62] less dangerous crowding than the forecast rule.
2. **The RL agent mostly rediscovered that habit.** It beat the reactive and forecast rules, but only matched the fixed habit (1% better, interval -0 to 3%). Without the fixed baseline, RL would have looked like the winner.
3. **The habit depends on people obeying it.** When 60% ignored the coach calls, simulation search had the lowest average crowding (1,924 person-minutes, against 3,040 for the habit and 3,033 for RL), though the intervals overlap.

![Main result](results/figures/main_result.png)

All tables with intervals: [results/tables.md](results/tables.md). Full write-up: [docs/report.md](docs/report.md).

## Run it

You need Python 3.10 or newer. No GPU.

**Windows:** double-click `start_dashboard.bat`.

**Any system:**

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m stationtwin.dashboard    # then open http://localhost:8000
```

Press **Start the platform change demo** and follow the three steps on screen. That evening was picked because the effect is easy to see; other evening numbers show weaker and sometimes worse results.

| To do this | Run |
|---|---|
| Run the tests | `pytest -q` |
| Recreate every table and chart from saved runs | `python -m stationtwin.experiments --figures` |
| Rerun all experiments from scratch (about 4 hours on 2 cores) | delete `results/*.csv` and `results/tuned.json`, then `python -m stationtwin.experiments` |
| Check the whole pipeline quickly | `python -m stationtwin.experiments --quick` |
| Remake the training data and retrain the forecasters (about 1 hour) | `python -m stationtwin.forecast.dataset`, then `python -m stationtwin.forecast.train` |
| Retrain the RL agent (about 50 minutes) | `python -m stationtwin.decision.rl --steps 500000` |
| Train a larger forecaster on an NVIDIA GPU (Windows) | double-click `scripts/train_gpu.bat` |
| Rerun the detailed FOB model | `pip install -e ".[micro]"`, then `python -m stationtwin.micro.fob` |
| Let a local LLM phrase explanations | start [Ollama](https://ollama.com), then set `OLLAMA_MODEL=llama3.2` before starting the dashboard |
| Use Docker | `docker build -t station-twin .`, then `docker run -p 8000:8000 station-twin` |

## How it works

```mermaid
flowchart LR
  subgraph Station["Simulated real station"]
    R[Crowd simulator] --> C[Noisy cameras]
  end
  C --> T[Digital twin<br>state estimate]
  P[Operating plan] --> T
  T --> F[Forecast 5, 10, 15 min<br>with uncertainty]
  T --> D
  F --> D[Policy: rules, search or RL]
  D --> S{Safety layer}
  S -->|allowed| H[Operator approves]
  S -->|blocked| L[No change, reason logged]
  H --> R
  D --> E[Explanation from<br>facts and cited documents]
  E --> V{Number and source check}
  V --> H
```

| Part | Where | Measured |
|---|---|---|
| Crowd simulator: 35 indoor and outdoor zones, individual passengers, density-dependent speed, queues | `stationtwin/sim` | Average speed error 0.04 to 0.11 m/s against published curves; a 4-hour evening in under 0.1 s |
| Safety layer: seven kinds of rule, applied to every policy and to the operator | `stationtwin/safety` | All 15 unsafe attempts in the tests are blocked |
| Twin and estimation | `stationtwin/sensing` | Error 17% lower than raw camera counts, 26% lower in dense zones |
| Forecasts: last value, twin rollout, gradient boosting, graph neural network | `stationtwin/forecast` | The graph network had the lowest error on 210 unseen runs |
| Decisions: two baselines, forecast rule, simulation search, MaskablePPO agent | `stationtwin/decision` | See above |
| Detailed FOB model in JuPedSim | `stationtwin/micro` | Same pattern in five surges; average gaps of 30% (peak density), 16% (flow) and 9% (clearing time) |
| Crowd counting on public photos | `stationtwin/vision` | DM-Count: average error 78.5 people on dense photos (mean 447 people), 15.5 on street photos (mean 120) |
| Explanations | `stationtwin/explain` | No unsupported number in 210 test situations |

## Limitations

- **No real station data.** The layout, passenger loads, reactions and compliance are assumed. [docs/assumptions.md](docs/assumptions.md) lists them.
- **Coach-by-coach announcements look better than they should.** By default everyone in the simulator obeys them.
- **The averages hide bad evenings.** The worst simulation-search evening had 27,411 person-minutes above the limit. A one-way loop could not be undone because the rule that forbids reversing occupied stairs kept it in place.
- **The fast simulator exaggerates large surges.** In the largest one it gave a peak of 5.3 people/m², against 4.4 in the detailed model.
- **Forecast bands are too narrow in dense zones.** The 80% band held 82% of values overall, but about 70% in zones at or above 2 people/m².
- **The forecast raises many alarms.** Its upper bound missed 9% of events, but 82% of its alarms were false.
- **No real LLM has been evaluated.** The explanation figures cover the template and the checker. The checker missed 4 of 47 altered numbers, because the altered value matched another true one.
- **Simulator and twin share the same physics.** Their parameters differ, but a real station would differ in ways neither contains.

## What is new here, and what is not

Comparing predictive with reactive pedestrian control is not new; see [docs/review.md](docs/review.md). What I did not find combined in a short review: one playbook where only the forecast changes, forecasts trained on "what if we do nothing" futures, one safety layer for rules, search, RL and people, and explanations that are discarded if a number cannot be traced.

No faces, identities or tracks are used or stored. Data and licences: [docs/data_and_licences.md](docs/data_and_licences.md). Code: MIT.
