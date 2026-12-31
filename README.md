# Station Twin

[![checks](https://github.com/saiadithya-k/station-twin/actions/workflows/ci.yml/badge.svg)](https://github.com/saiadithya-k/station-twin/actions/workflows/ci.yml)

**Can a station act before a crowd becomes dangerous?** A digital twin of a busy, fictional Indian railway junction that estimates crowding from noisy cameras, forecasts it 5 to 15 minutes ahead, and recommends actions that must pass a coded safety layer.

**In simulation, acting on the forecast cut dangerous crowding by 32%** compared with the same rule reacting at the limit (95% interval 25 to 39%, 240 unseen evenings).

![Dashboard](docs/images/dashboard.png)

> Everything here is simulated. This is a research prototype. It is not certified for safety, has never been used in a real station, and nothing in it shows that it would prevent a real accident.

## Results

Dangerous crowding is counted in person-minutes above 4 people/m². Average over 240 crowded evenings: 40 in each of six scenarios.

| Policy | Dangerous crowding | Less than no action | Missed trains |
|---|---:|---:|---:|
| No action | 1,716 | | 73 |
| Published gating method, tuned | 1,620 | 6% | 76 |
| React at the density limit (also the best tuned trigger) | 1,489 | 13% | 72 |
| Same rule, acting on the forecast | 1,010 | 41% | 70 |
| Reinforcement learning (PPO) | 674 | 61% | 68 |
| One habit: announce platforms coach by coach | 673 | 61% | 68 |
| Habit + reactive rule, the best simple method | 496 | 71% | 67 |
| **Simulation search on three twins** | **398** | **77%** | **50** |

![Planned comparisons](results/figures/planned_comparisons.png)

**What I learned**

1. **Forecasts help some controllers, not all.** They helped the plain rule (32%) and the search (36%). Added to the habit, the forecast rule did 36% *worse* than a reactive one.
2. **A simple habit does most of the work.** RL only rediscovered it. Without that baseline, RL would have looked like the winner.
3. **My original idea did not clearly work.** Planning on three disagreeing twins instead of one gave 4% (-12 to 18%), which could be luck. The state estimate improved by 10%, the decisions did not measurably.
4. **My own simulator fooled me first.** Version 1 had two bugs that inflated crowding. I found them by stress-testing and comparing with real data, withdrew the old numbers, and reran everything ([story](docs/upgrades.md)).

**Where it breaks**

- **If passengers ignore coach calls** (10% obey), every policy loses most of its benefit, and the forecast rule is no better than reacting.
- **Beyond about 25% more people than a festival evening**, no policy keeps the station below the limit.
- **Search's 20% lead over the best simple method is not robust.** It did not repeat clearly on 40 fresh evenings.

## Run it

You need Python 3.10 or newer. No GPU.

**Windows:** double-click `start_dashboard.bat`. **Any system:**

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e .
python -m stationtwin.dashboard    # then open the address it prints
```

Press **Watch the 90-second tour**. It uses an evening picked because the effect is easy to see, and says so.

## How it works

```mermaid
flowchart LR
  subgraph Station["Simulated real station"]
    R[Crowd simulator] --> C[Cameras with errors<br>measured on real photos]
  end
  C --> T[Three digital twins<br>corrected every minute]
  P[Operating plan] --> T
  T --> F[Forecast 5, 10, 15 min<br>with a range]
  T --> D
  F --> D[Policy: rules, search or RL]
  D --> S{Safety layer}
  S -->|allowed| H[Operator approves]
  S -->|blocked| L[No change, reason logged]
  H --> R
  M[Independent safety monitor] -.audits.-> R
  D --> E[Explanation with<br>checked numbers and sources]
  E --> H
```

| Part | Code | Evidence |
|---|---|---|
| Crowd simulator | `stationtwin/sim` | Within 0.044 m/s of 14 lab recordings; largest surge peaks at 4.5 people/m² against 4.4 in a detailed model |
| Cameras and twins | `stationtwin/sensing` | Error 30% below raw counts |
| Forecasts | `stationtwin/forecast` | Graph network and gradient boosting tie; both beat the twins' own rollout |
| Safety layer and monitor | `stationtwin/safety` | No hard rule broken in 6,864 simulated evenings; 277 orders were unsafe in truth because the estimate was wrong |
| Decisions | `stationtwin/decision` | Table above |
| Detailed bridge model (JuPedSim) | `stationtwin/micro` | Same pattern in five surges |
| Crowd counting on real photos | `stationtwin/vision` | Average error 72 people on dense photos (mean 433), 16 on street photos (mean 124) |
| Explanations | `stationtwin/explain` | No unsupported number in 210 situations; checker missed 4 of 47 altered numbers. No real LLM tested |
| Dashboard and API | `stationtwin/dashboard` | Starts in 0.3 s, uses about 215 MB, median step 20 ms, worst 311 ms |

## Reproduce it

| To do this | Run |
|---|---|
| Install everything for research | `pip install -e ".[dev,experiments,micro]"` |
| Run the tests | `pytest -q` |
| Rebuild every table and chart from the saved runs | `python -m stationtwin.experiments --figures` |
| Check the whole pipeline (about 20 minutes) | `python -m stationtwin.experiments --quick` |
| Rerun all experiments (about 7 hours on 2 cores) | delete `results/*.csv` and `results/tuned.json`, then `python -m stationtwin.experiments` |
| Remake data and retrain forecasters | `python -m stationtwin.forecast.dataset --train 420 --calib 84 --test 140 --shift 56`, then `python -m stationtwin.forecast.train --epochs 14` |
| Retrain the RL agent | `python -m stationtwin.decision.rl --steps 300000` |
| Train a larger forecaster on an NVIDIA GPU (Windows, not yet tested) | `scripts/train_gpu.bat` |

## Limitations

- **No real station data.** Layout, loads and most behaviour are assumed ([list](docs/assumptions.md)).
- **Twin and station share the same physics.** This favours every method that uses the twin.
- **Stairs may be too efficient.** They carry 51 people per metre and minute; field values reported for Indian stations are 21 to 38.
- **Bad evenings remain.** 45% of crowded evenings still had some dangerous crowding under the best policy, and the worst had 4,757 person-minutes above the limit.
- **Forecast ranges are too narrow in dense zones.** The 80% range held about 70% of the time there, and 6 of 10 alarms were false.
- **No expert or operator has reviewed it yet.** The questions I want to ask are in [expert_feedback.md](docs/career/expert_feedback.md).

## Read more

[Technical report](docs/report.md) · [All result tables](results/tables.md) · [The project in simple words](docs/learn.md) · [What changed in version 2](docs/upgrades.md) · [Related work](docs/review.md) · [Hosting](docs/deploy.md)

No faces, identities or tracks are used or stored. Data and licences: [docs/data_and_licences.md](docs/data_and_licences.md). Code: MIT.
