# Review of related work

A short review done on 31 December 2026: about ten searches plus the pages linked below. It is enough to position this project, not to prove that something is new.

## What already exists

| Work | What it does | Relation to this project |
|---|---|---|
| [Molyneaux and Bierlaire 2021 (EPFL)](https://transp-or.epfl.ch/documents/technicalReports/MolyBier21.pdf) | Compares a predictive with a reactive strategy for moving walkways in a station | Closest match to the main question. **Predictive against reactive pedestrian control is not a new idea.** |
| [Molyneaux, Scarinci and Bierlaire 2018](https://transp-or.epfl.ch/heart/2018/abstracts/5404.pdf) | Gating to control pedestrian flow, Lausanne station | Same kind of action as slowing entry here |
| [Hänseler and Hoogendoorn 2018 (TU Delft)](https://repository.tudelft.nl/file/File_7089acb6-a4ac-4662-9bb5-7ae56af0b89d) | Optimises gating and escalator direction on a macroscopic metro station model | Similar modelling level |
| [Subway station control paper, EPJ Web of Conferences 2025](https://doi.org/10.1051/epjconf/202533404001) | Deep spatio-temporal forecast inside model predictive control for subway stations | Same forecast-then-control structure |
| [Liu et al. 2023](https://arxiv.org/abs/2308.11849) | Deep RL reschedules trains to ease station overcrowding | RL for station crowding exists; it acts on trains rather than on passengers |
| [Ou et al. 2025](https://www.mdpi.com/2079-9292/14/12/2359) | Digital twin and deep learning for Sydney passenger flows | Forecasting without control actions |
| [IoT, AI and blockchain framework, simulation study](https://trid.trb.org/View/2762190) | Reports lower simulated crowding with proactive management | Similar claim, different method |
| [Strawn et al. 2023](https://ar5iv.labs.arxiv.org/html/2306.02551), [adaptive shielding 2025](https://arxiv.org/html/2506.11033v1) | Conformal prediction and shields around RL agents | Source of the shield-plus-uncertainty idea, there mostly for robots |

## Why the scenario matters

Official and police accounts of the crush at New Delhi station on 15 February 2025 differ. [The minister told Parliament](https://theprint.in/india/probe-found-person-with-big-headload-fell-on-others-led-to-stampede-at-new-delhi-station-govt/2710480) that the inquiry found a falling headload on the stairs of an FOB as the trigger; an [earlier police report](https://thefederal.com/category/states/north/delhi/rpf-report-on-delhi-station-stampede-172364) pointed to conflicting platform announcements. India's disaster authority lists last-minute platform changes as a trigger in general ([NDMA guide](https://sdma.goa.gov.in/sites/default/files/2022-05/managingcrowdsguide.pdf), section 2.2.4). This project does not model that event or claim it would have changed it.

## What this project adds

These are design choices we did not find **combined** in the review. They are not claims of a first.

1. **The forecast is the only thing that changes.** The reactive and proactive rules share one playbook, one safety layer and the same evenings, and each is tuned separately. A perfect-foresight version shows how much is left to gain.
2. **Counterfactual forecast targets.** Models learn what happens *if nothing more is done*, from copies of the simulated station, so they do not learn that alarms cure themselves.
3. **One shield for every decision maker.** Rules, search, RL and the human operator pass the same coded safety checks, and RL is masked by them during training.
4. **A twin that must earn its knowledge.** It sees only noisy camera counts and the operating plan, and the "real" station behaves differently from what it assumes.
5. **Explanations that can fail.** Each number and citation in an LLM text is checked against a fact sheet, or the text is discarded.
6. **Indian station operations.** Holding areas, waiting-listed passengers, FOB loops, coach-by-coach announcements and late platform changes.
