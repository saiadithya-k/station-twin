<p align="center">
  <img src="docs/images/banner.svg" width="100%" alt="Station Twin. Act before a crowd becomes dangerous.">
</p>

<p align="center">
  <a href="https://github.com/saiadithya-k/station-twin/actions/workflows/ci.yml"><img src="https://github.com/saiadithya-k/station-twin/actions/workflows/ci.yml/badge.svg" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-4a80c4" alt="Python 3.10 or newer">
  <img src="https://img.shields.io/badge/data-simulated-ff6242" alt="Simulated data">
  <a href="LICENSE"><img src="https://img.shields.io/badge/licence-MIT-ffc864" alt="MIT licence"></a>
</p>

<h3 align="center">A digital twin of a busy Indian railway junction.<br>It sees a dangerous crowd coming up to 15 minutes early, and suggests what to do.</h3>

<p align="center">
  <a href="https://station-twin.vercel.app"><b>Open the live station</b></a> &nbsp;&nbsp; <a href="docs/media/demo.mp4"><b>Watch the 2-minute video</b></a> &nbsp;&nbsp; <a href="#run-it"><b>Run it</b></a> &nbsp;&nbsp; <a href="docs/report.md"><b>Read the report</b></a>
</p>

## Same evening, two endings

A train changes platform at the last moment. Every dot is one simulated passenger.

<p align="center">
  <img src="docs/images/before_after.gif" width="100%" alt="Replay of one simulated evening. With nobody acting, two staircases pass 6 people per square metre and 2,650 people are exposed to dangerous crowding. With the system's advice approved, 144 are.">
</p>

I picked this evening because the effect is easy to see. The average over 240 evenings is below.

> [!IMPORTANT]
> Everything here is simulated. This is a research prototype. It is not certified for safety, has never been used in a real station, and does not show that it would prevent a real accident.

## Does acting early help?

**Yes. Acting on the forecast cut dangerous crowding by 32%** compared with the same rule reacting at the danger limit (95% interval 25 to 39%).

<p align="center">
  <img src="docs/images/results.svg" width="100%" alt="Dangerous crowding in person-minutes: do nothing 1,716; react at the limit 1,489; forecast rule 1,010; reinforcement learning 674; one habit 673; habit plus reactive rule 496; search on three twins 397.">
</p>

**What surprised me**

- **A simple habit does most of the work.** Reinforcement learning only rediscovered it.
- **Forecasts do not help every method.** Added to that habit, the forecast rule did 36% worse than a reactive one.
- **My original idea did not clearly work.** Planning on three twins instead of one gave 4% (-12 to 18%), which could be luck.
- **My own simulator fooled me first.** Version 1 had two bugs that inflated crowding. I found them with stress tests and real data, withdrew the numbers and reran everything. [Read the story](docs/upgrades.md).

**Where it breaks**

- If only 10% of passengers follow coach-by-coach calls, every method loses most of its benefit.
- Beyond about 25% more people than a festival evening, nothing keeps the station below the limit.
- Search leads the best simple method by 20%, but that lead did not repeat clearly on 40 fresh evenings.

<details>
<summary><b>All planned comparisons, with intervals</b></summary>
<br>

![Planned comparisons](results/figures/planned_comparisons.png)

Every table: [results/tables.md](results/tables.md)

</details>

## How it works

<p align="center">
  <img src="docs/images/how_it_works.svg" width="100%" alt="A loop: cameras, three twins, forecast, decision, safety layer, operator, station, and back to the cameras.">
</p>

| Part | What the evidence says |
|---|---|
| [Crowd simulator](stationtwin/sim) | Within 0.044 m/s of 14 laboratory recordings of real walkers |
| [Cameras and twins](stationtwin/sensing) | Camera errors measured on 498 real photos. The twins cut them by 30% |
| [Forecasts](stationtwin/forecast) | A graph neural network and gradient boosting tie. Both beat the twins alone |
| [Decisions](stationtwin/decision) | 14 methods on the same evenings, with tuning, significance tests and correction |
| [Safety layer](stationtwin/safety) | No hard rule broken in 6,864 simulated evenings. 277 orders were unsafe in truth because the crowd estimate was wrong |
| [Explanations](stationtwin/explain) | No unsupported number in 210 situations. Not yet tested with a real language model |
| [Dashboard](stationtwin/dashboard) | Starts in 0.3 s, uses about 215 MB, no GPU |

## Run it

**In your browser:** [station-twin.vercel.app](https://station-twin.vercel.app). The first visit can take a few seconds to wake up.

**Windows:** download the project and double-click `start_dashboard.bat`.

**Any system** with Python 3.10 or newer:

```bash
git clone https://github.com/saiadithya-k/station-twin
cd station-twin
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -e .
python -m stationtwin.dashboard --open
```

Press **Watch the 90-second tour**, or press **Play** and run the station yourself.

<p align="center">
  <a href="https://station-twin.vercel.app"><img src="docs/images/dashboard.png" width="100%" alt="The dashboard: a 3D view of the station with crowded stairs in orange and a timeline below."></a>
</p>

<details>
<summary><b>Reproduce the experiments</b></summary>
<br>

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
| Redraw the pictures on this page | `python scripts/make_readme_art.py` |

</details>

<details>
<summary><b>Limitations</b></summary>
<br>

- **No real station data.** Layout, loads and most behaviour are assumed ([list](docs/assumptions.md)).
- **Twin and station share the same physics.** This favours every method that uses the twin.
- **Stairs may be too efficient.** They carry 51 people per metre and minute; field values reported for Indian stations are 21 to 38.
- **Bad evenings remain.** 45% of crowded evenings still had some dangerous crowding under the best policy, and the worst had 4,757 person-minutes above the limit.
- **Forecast ranges are too narrow in dense zones.** The 80% range held about 70% of the time there, and 6 of 10 alarms were false.
- **No expert or operator has reviewed it yet.** Do you work with stations or crowds? [These are my questions](docs/career/expert_feedback.md).

</details>

## Read more

[The project in simple words](docs/learn.md) &nbsp; [Technical report](docs/report.md) &nbsp; [What changed in version 2](docs/upgrades.md) &nbsp; [Related work](docs/review.md) &nbsp; [Hosting](docs/deploy.md) &nbsp; [Data and licences](docs/data_and_licences.md)

No faces, identities or tracks are used or stored. Code: [MIT](LICENSE).
