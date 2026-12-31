# Review of related work

A short review done on 31 December 2026: about ten searches plus the pages linked below. It is enough to position this project, not to prove that something is new.

## What already exists

| Work | What it does | Relation to this project |
|---|---|---|
| [Molyneaux and Bierlaire 2021 (EPFL)](https://transp-or.epfl.ch/documents/technicalReports/MolyBier21.pdf) | Compares a predictive with a reactive strategy for moving walkways in a station | Closest match to the main question. **Predictive against reactive pedestrian control is not a new idea.** |
| [Molyneaux, Scarinci and Bierlaire 2018](https://transp-or.epfl.ch/heart/2018/abstracts/5404.pdf) | Gating to control pedestrian flow, Lausanne station | Same kind of action as slowing entry here |
| [Hänseler and Hoogendoorn 2018 (TU Delft)](https://repository.tudelft.nl/file/File_7089acb6-a4ac-4662-9bb5-7ae56af0b89d) | Optimises gating and escalator direction on a macroscopic metro station model | Similar modelling level |
| [Subway station control paper, EPJ Web of Conferences 2025](https://doi.org/10.1051/epjconf/202533404001) | Deep spatio-temporal forecast inside model predictive control for subway stations | Same forecast-then-control structure |
| [Rosa et al. 2026](https://arxiv.org/abs/2605.29968) | Tracks crowd density and a hidden panic factor with an ensemble Kalman filter, using data from a different simulator | Ensembles for *estimating* crowds exist. No control actions are chosen there |
| [Liu et al. 2023](https://arxiv.org/abs/2308.11849) | Deep RL reschedules trains to ease station overcrowding | RL for station crowding exists; it acts on trains rather than on passengers |
| [Ou et al. 2025](https://www.mdpi.com/2079-9292/14/12/2359) | Digital twin and deep learning for Sydney passenger flows | Forecasting without control actions |
| [IoT, AI and blockchain framework, simulation study](https://trid.trb.org/View/2762190) | Reports lower simulated crowding with proactive management | Similar claim, different method |
| [Strawn et al. 2023](https://ar5iv.labs.arxiv.org/html/2306.02551), [adaptive shielding 2025](https://arxiv.org/html/2506.11033v1) | Conformal prediction and shields around RL agents | Source of the shield-plus-uncertainty idea, there mostly for robots |

## Why the scenario matters

Official and police accounts of the crush at New Delhi station on 15 February 2025 differ. [The minister told Parliament](https://theprint.in/india/probe-found-person-with-big-headload-fell-on-others-led-to-stampede-at-new-delhi-station-govt/2710480) that the inquiry found a falling headload on the stairs of an FOB as the trigger; an [earlier police report](https://thefederal.com/category/states/north/delhi/rpf-report-on-delhi-station-stampede-172364) pointed to conflicting platform announcements. India's disaster authority lists last-minute platform changes as a trigger in general ([NDMA guide](https://sdma.goa.gov.in/sites/default/files/2022-05/managingcrowdsguide.pdf), section 2.2.4). This project does not model that event or claim it would have changed it.

## Choosing one original contribution (version 2)

Three ideas were proposed. The choice was made by measuring, on 72 tuning evenings, how much each could gain at best.

| Idea | Best case measured | Decision |
|---|---|---|
| **A. Recoverability check:** before a hard-to-undo action, simulate whether it can still be undone | The trap it addressed was mostly caused by a simulator bug | Dropped after the bug was fixed |
| **B. Learn passenger compliance online** | Perfect knowledge of behaviour only moved dangerous crowding from 419 to 373 person-minutes | Dropped: too little to gain |
| **C. Plan on several twins that disagree** | Perfect knowledge of the crowd's state moved it from 419 to 115 | Built and tested |

These pilot numbers come from tuning evenings and from the simulator before its second correction. The final test is in `results/tables.md`, and [report.md](report.md) says what it showed.

## What this project adds

I did not find these **combined** in the review. They are not claims of a first.

1. **Deciding on an ensemble of twins**, where ensembles were found for estimating crowds only.
2. **A fair comparison.** Reacting, forecasting, gating, search and learning share one action list, one safety layer, one set of tuning evenings and one set of test evenings.
3. **Forecast targets that assume no further action**, so models do not learn that alarms cure themselves.
4. **One safety layer for every decision maker**, the human included, checked by a separate monitor that sees the true crowd.
5. **Explanations that can fail.** Each number and citation is checked against a fact sheet, or the text is discarded.
