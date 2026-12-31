# Planning on twins that disagree: forecast-based crowd control in a simulated railway junction

*Technical report, version 2. All stations, passengers and outcomes are simulated. Two inputs come from real people: walking speeds and camera counting errors.*

## Abstract

Crowding on station stairs can turn dangerous within minutes, and staff usually act once it has. I built a simulated Indian railway junction with a digital twin that is corrected by noisy camera counts, forecasts crowding up to 15 minutes ahead, and recommends actions that must pass a coded safety layer. Fourteen policies were compared on 240 unseen crowded evenings. Acting on a forecast cut dangerous crowding by 32% (95% interval 25 to 39%) compared with the same rule reacting at the density limit. A simple habit, announcing platforms coach by coach, combined with a reactive rule did better than either rule alone; a reinforcement learning agent only matched the habit. Simulation search had the lowest crowding, 20% below the best simple method (8 to 30%), though this lead did not clearly repeat on fresh evenings. The proposed contribution, planning on three twins that disagree, improved the state estimate by 10% but not the decisions (4%, -12 to 18%). All methods lose most of their benefit if passengers ignore coach calls, and none keeps the station safe beyond about 25% extra festival demand. All outcomes are simulated.

## 1. Introduction

Crowding at the foot of overbridge stairs is a known hazard at large Indian stations, and India's disaster authority names last-minute platform changes among the triggers of crowd incidents [1]. Staff usually act once an area is already crowded. This report asks:

> How much does acting on a forecast reduce dangerous crowding, compared with reacting only after a density limit is crossed?

Predictive pedestrian control has been studied before [2, 3, 4], so the question itself is not new. The contributions are:

1. a comparison in which reacting, forecasting, search and learning share one action list, one safety layer, one tuning budget and the same evenings;
2. **planning on a small ensemble of digital twins that disagree with each other**, motivated by a measurement of what limits planning on one twin;
3. an audit of the simulator that found two errors large enough to change the conclusions of version 1, with tests that keep them out.

## 2. Related work

Molyneaux, Scarinci and Bierlaire control inflow to a station area with feedback gates [2]; the law is reproduced here as a baseline. Molyneaux and Bierlaire compare predictive with reactive control of moving walkways [3]. Hänseler and Hoogendoorn optimise gating in a macroscopic metro station model [4]. A 2025 study puts a spatio-temporal forecast inside model predictive control for subway stations [5]. Joint estimation of crowd state and behaviour with ensembles has been shown for a kinetic model [6]. Shields that keep learned policies safe are an active field [7, 8]. In a short review (`docs/review.md`) I did not find ensemble twins used to *choose* crowd-control actions in a station, but the review was not exhaustive and I do not claim to be first.

## 3. Station and simulator

The station is fictional: six platform faces, two foot overbridges (FOBs), stairs, two entrances, a concourse and a holding area, split into 35 zones. Train times follow the evening pattern of a public timetable [9]; loads and events are invented. Each passenger is one record with a zone, a remaining distance, a train and a personal pace. Walking speed falls with density along Weidmann's curves [10]. Portals pass people at a rate set by width, two-way flow and crowding ahead.

Seven scenarios are used: a normal evening, a festival rush, a late platform change, two crowded trains together, a long delay, one FOB closed, and faulty cameras. Behaviour in the "real" station differs at random from what the twins assume, in walking speed, compliance, reaction time, stair capacity, turnout and obedience to coach-by-coach calls (30 to 90%).

### 3.1 Two errors found in version 1

**Choked landings.** People on a full landing walked at the crawling speed of a dense crowd even when the stairs ahead were free, so more inflow gave less outflow. A queue advances as fast as its front is served, and the model now follows that.

**Permanent gridlock.** Two packed streams meeting on a stair blocked each other, once for over two hours. In recordings of real two-way corridors at 4.0 to 4.6 people/m², streams still moved about 38 people per metre and minute. Opposing streams now trade places, and the weaker one keeps up to 35% of the width.

Version 1's headline results were produced with both errors and are withdrawn.

### 3.2 Validation

| Check | Result |
|---|---|
| Walking speed against 14 laboratory recordings (level corridor) | Mean error 0.044 m/s |
| Speed that emerges on stairs in full runs, against published curves | Mean error 0.017 m/s up, 0.069 m/s down |
| Speed that emerges on bridge decks | Mean error 0.107 m/s |
| Cost of two-way flow | Assumed 15%; recordings about 9 to 21% |
| Largest surge against a detailed model (JuPedSim) | Peak density 4.5 against 4.4 people/m² (version 1: 5.3) |
| Five surges against the detailed model | Mean gap 25% in peak density, 13% in flow, 6% in clearing time (version 1: 30, 16 and 9%) |
| Packed two-way stairs | 15 people per metre and minute at 6.6/m²; real level corridors 38 at 4.0 to 4.6/m² |

## 4. Seeing and forecasting

**Cameras.** A pretrained counter, DM-Count [11], was run on 498 public photos [12]. The spread of its error grows from 9% for small groups to 21% for large ones, and it undercounts by 4 to 8%. Simulated cameras draw their errors from this, with most of each camera's error lasting all evening. Counts arrive 20 seconds late and sometimes not at all.

**Twins.** A twin is a second simulation with its own passengers and nominal or perturbed behaviour. Every minute a Kalman-type update corrects its zone counts with the cameras, and virtual passengers are moved to match. The ensemble holds three twins; their mean is the state estimate.

**Forecast.** The target is the highest density per zone in the next 0 to 5, 5 to 10 and 10 to 15 minutes *if the controls stay as they are*, obtained by copying the simulated station. Inputs are recent estimates, controls, the operating plan and the ensemble's own rollouts with their spread. Quantiles (10, 50 and 90%) are calibrated with conformal prediction [13], separately by how high the forecast is.

## 5. Decisions

**Actions.** Slow, pause or open entry; hold early passengers outside; direct people to an FOB; run the FOBs as a one-way loop; announce platforms coach by coach; send staff; ask operations to hold a train or keep a platform.

**Safety layer.** Every action, including the operator's, must leave every zone a way out, never send people to a zone at or forecast near its limit, never reverse occupied stairs, keep an uncrowded route from each platform, respect limits on how often controls change, and stay gentle when sensors or forecasts are unreliable. A separate monitor audits every order against the true crowd.

**Policies.**

| Policy | Idea |
|---|---|
| Reactive | Works down a fixed list of actions when a zone passes a trigger |
| Forecast rule | The same list, triggered by the upper forecast for the next 5 minutes |
| Feedback gating | Published inflow control law [2], rounded to the three entry levels allowed here |
| Habit | Announces platforms coach by coach all evening; also combined with the two rules |
| RL | MaskablePPO agent; the safety layer masks its actions during training too |
| Search | Tries each allowed action 15 minutes ahead and keeps the one with the lowest harm score |
| Search on the ensemble | The same, averaged over three twins that differ in passengers and behaviour |

**Harm score.** Person-minutes above 4 people/m² (weight 1) and above 3 (0.25), missed trains (3), waiting minutes (0.05) and each action (5). The weights are assumed.

### 5.1 Why an ensemble

Before choosing a contribution I measured what limits search on one twin, on 72 tuning evenings, by giving it perfect knowledge of one thing at a time. Exact knowledge of passenger *behaviour* changed dangerous crowding little (419 to 373 person-minutes). Exact knowledge of the crowd's *state* changed it a lot (to 115). So the problem is seeing, not psychology. A single corrected twin is still wrong in ways it cannot show; several twins with different passengers make that error visible, and an action must work on all of them.

In the same pilot three twins gave 245, five gave 282, and planning for the worst twin gave 267, so three twins and the plain average were kept. This pilot used the simulator before its second correction; the final test below does not.

Two other ideas were rejected. A recoverability test for hard-to-undo actions lost its purpose once the simulator was fixed, because the trap it addressed was mostly an artefact. Learning compliance online was dropped because perfect knowledge of it barely helped.

## 6. Experimental design

- **Tuning.** Reactive, forecast and gating rules each get 16 settings on the same 48 evenings; search gets 4, because each run is slower.
- **Evaluation.** 40 unseen evenings per scenario, the same for every policy. The planned comparisons use the six crowded scenarios.
- **Primary measure.** Person-minutes in zones above 4 people/m², the level at which guidance sees significant risk [14].
- **Statistics.** Thirteen comparisons were fixed in code before the final run. Each uses paired evenings, a sign-flip permutation test and Holm's correction, with bootstrap intervals for the size of the effect.
- **Separation.** Forecast training, calibration, testing, tuning, RL training and evaluation use different evenings.
- **Beyond new evenings.** Policies also face wrong assumptions and stress. The forecaster faces changed behaviour and whole scenarios left out of training.

## 7. Results

Reductions are in person-minutes above 4 people/m², paired over 240 evenings (40 in each of the six crowded scenarios; on normal evenings nearly every policy scored zero). Brackets are 95% intervals; p is corrected for all 13 planned comparisons. Full tables: `results/tables.md`.

### 7.1 Average outcome

| Policy | Person-minutes above limit | People exposed | Missed trains | Actions |
|---|---:|---:|---:|---:|
| No action | 1,716 | 1,583 | 73 | 0.0 |
| Feedback gating (published law), tuned | 1,620 | 1,518 | 76 | 6.1 |
| Reactive rule, tuned | 1,489 | 1,500 | 72 | 6.7 |
| Forecast rule, tuned | 1,010 | 878 | 70 | 10.0 |
| RL agent | 674 | 421 | 68 | 2.0 |
| Habit | 673 | 421 | 68 | 1.0 |
| Habit + forecast rule | 673 | 424 | 68 | 3.6 |
| Search, forecast removed | 626 | 598 | 54 | 8.3 |
| Habit + reactive rule (best simple method) | 496 | 374 | 67 | 2.8 |
| Habit + ensemble search | 448 | 360 | 49 | 11.1 |
| Search on one twin | 416 | 366 | 52 | 12.1 |
| **Search on the ensemble** | **397** | **354** | **50** | 11.0 |
| Search with perfect knowledge (not possible in practice) | 294 | 259 | 44 | 7.5 |

![Planned comparisons](../results/figures/planned_comparisons.png)

### 7.2 Does the forecast help?

**It depends on what uses it.**

- Used by the plain rule, yes: 32% less dangerous crowding than reacting [25, 39], p = 0.001. Tuning chose the 4/m² limit itself as the best reactive trigger, so "tuned" and "at the limit" are the same policy, and two of the 13 planned comparisons are one result.
- Used inside search, yes: search that looks ahead had 36% less than search judging only by the present [26, 47], p = 0.001.
- **Used on top of the habit, no:** it was 36% *worse* than reacting on top of the habit (interval 19 to 58% worse), p = 0.001, and no better than the habit alone. Tuning had chosen the highest trigger on offer (6/m²), which suggests that acting on this forecast after the habit did more harm than good. A forecast does not improve every controller.

### 7.3 Does the more complex policy pay?

Ensemble search beat the best simple method by 20% [8, 30], p = 0.005, and cut missed trains from 67 to 50 per evening. It needs about four times as many actions. The simple method, one announcement habit plus one threshold, already removed 71% of the dangerous crowding.

**This lead is not robust.** On 40 fresh evenings used for the sensitivity test, search was 10% worse than the simple method, with an interval too wide to decide (95% worse to 32% better), and it had no significant lead in any changed condition. I would not call the more complex policy a clear winner.

### 7.4 Does the original contribution work?

**Not demonstrably.** Planning on three twins gave 4% less dangerous crowding than planning on one, with an interval from 12% worse to 18% better (p = 1.0). The pilot had suggested about 40%. A likely reason, which I have not isolated, is the simulator: the pilot ran before its second correction, when hidden gridlock could turn a small state error into an evening-long jam. The estimate itself did improve; see 7.6.

What survives is the diagnosis: perfect knowledge of the crowd's state still leads by 26% (294 against 397), so seeing better remains the most valuable direction.

### 7.5 Reinforcement learning

The agent matched the fixed habit almost exactly (0% difference, [-0.4, 0.2]), as in version 1. It found the habit, and little else. Compared only with the reactive rule it would have looked like a 55% success, which is why the habit is in the table.

### 7.6 Forecast accuracy

The ensemble's estimate had 30% less error than raw camera counts and 10% less than a single twin (0.031, 0.035 and 0.044 people/m²; in dense zones 0.60, 0.66 and 0.76).

| Model, 10 minutes ahead, 140 unseen runs | Pinball loss | Error in dense zones | Danger caught by upper value | Alarms that were right |
|---|---:|---:|---:|---:|
| Last value | 0.069 | 2.79 | 9% | 23% |
| Gradient boosting without the twins | 0.034 | 2.35 | 45% | 27% |
| Twins' own rollout | 0.022 | 0.89 | 76% | 48% |
| Gradient boosting with the twins | 0.020 | 1.00 | 77% | 48% |
| Graph neural network with the twins | 0.020 | 0.74 | 82% | 40% |

The twin does most of the work; learning adds a little. The network and gradient boosting tie on pinball loss. The network was selected by a rule fixed beforehand, lower error in dense zones. Its 80% range held for 81% of values overall but only about 70% in dense zones, and 6 of 10 alarms were false.

**Unseen scenario types.** With a scenario left out of training, the network's loss rose by 2% (long delay), 3% (platform change) and 21% (one FOB closed). In the last case the twins' own rollout was better (0.0149 against 0.0168).

### 7.7 Which assumptions change the conclusion

40 fresh evenings per condition, nothing retrained. No action = 100.

| Policy | As assumed | 10% obey coach calls | All obey | 20% follow directions | Stairs carry 25% less | 20% more people | Double camera error |
|---|---:|---:|---:|---:|---:|---:|---:|
| Reactive | 81 | 83 | 79 | 90 | 76 | 73 | 87 |
| Forecast rule | 37 | 84 | 27 | 34 | 36 | 49 | 41 |
| Habit | 22 | 85 | 8 | 22 | 21 | 88 | 22 |
| Habit + reactive | 16 | 73 | 6 | 20 | 15 | 38 | 16 |
| Ensemble search | 18 | 66 | 5 | 18 | 18 | 32 | 22 |
| Habit + ensemble search | 13 | 69 | 4 | 14 | 15 | 27 | 17 |

- **Obedience to coach calls matters most.** If only 10% obey, every policy loses most of its effect, and the forecast rule is no better than reacting. This includes the headline result.
- **Demand matters next.** With 20% more people the habit alone fails (88), as does the RL agent that copies it. Methods that add active control still help.
- **Stair capacity, direction-following and camera error** change the size of the effect, not the ranking of the main groups.

### 7.8 Stress and safety

**Break point.** On the hardest two scenarios the best methods kept time above the limit to 1 or 2 minutes per evening. At 25% more passengers it was 11 to 13 minutes, and at double demand 74 to 82 minutes, with more than a third of passengers exposed. The system fails gradually and never becomes worse than no action, but beyond about 25% extra demand it cannot keep the station below the limit. That needs fewer people or more stairs.

**Missing cameras.** Losing 90% of cameras barely changed the result. This is a warning as much as a strength: the twin knows the timetable and shares its physics with the simulated station, so it can guess well without looking. A real station would not be that kind.

**Everything at once.** With 25% more people, faulty cameras, low obedience and weaker stairs, the best methods removed only about 12% of dangerous crowding.

**Larger station.** On a layout with 10 platforms and 53 zones, tuned on nothing new, one decision took about 90 ms. The layout was rarely crowded, so it tests scaling, not benefit.

**Safety rules.** In 6,864 simulated evenings with about 43,000 actions, the independent monitor found no hard rule broken, as the system saw the station. In 277 cases an order was safe by the estimate but not in truth, because the estimate was wrong. No shield can remove that; only better sensing can.

## 8. Limitations

1. **No real station data.** Layout, loads and reactions are assumed. The two real inputs come from laboratory volunteers and street photos.
2. **Twin and station share the same physics.** Their parameters differ, but a real station would differ in ways neither contains. This favours every method that uses the twin.
3. **Stairs are the weakest part of the simulator.** Its stairs carry up to 51 people per metre and minute. That is below the UK Green Guide limit (66) but above field values reported for Indian station stairs (21 to 38). I found no usable raw recordings. The test with 25% weaker stairs covers the upper end of that range only.
4. **The main results rest on an assumption about people:** that 30 to 90% follow coach calls. At 10% most of the benefit is gone.
5. **Bad evenings remain.** Dangerous crowding still appeared on 45% of evenings under ensemble search. The worst evening under ensemble search still had 4,757 person-minutes above the limit.
6. **The simulator was corrected after version 1**, and the planned comparison "habit + search" was added after tuning, before the final run.
7. **Not tested with users.** No operator or expert has used or reviewed it.

## 9. Conclusion

In this simulated junction, acting on a forecast cut dangerous crowding by 32% compared with the same rule reacting at the limit, and by 36% inside search. A simple habit with a reactive rule achieved more than either rule alone. Search with a forecast was better still, by 20%, but that lead did not hold up clearly on fresh evenings. All of it depends on passengers following coach-by-coach calls. Planning on an ensemble of twins, the idea I expected most from, was not clearly better than one twin. None of this shows that the system would prevent an accident in a real station.

## Reproducing

`python -m stationtwin.experiments --figures` rebuilds every table and chart from the saved runs. Deleting `results/*.csv` and `results/tuned.json` first and running `python -m stationtwin.experiments` repeats everything.

## References

1. National Disaster Management Authority (India), [Managing Crowd at Events and Venues of Mass Gathering](https://sdma.goa.gov.in/sites/default/files/2022-05/managingcrowdsguide.pdf), section 2.2.4.
2. Molyneaux, Scarinci, Bierlaire (2018), hEART symposium, [abstract on controlling pedestrian flows](https://transp-or.epfl.ch/heart/2018/abstracts/5404.pdf).
3. Molyneaux, Bierlaire (2021), [EPFL technical report on moving walkways](https://transp-or.epfl.ch/documents/technicalReports/MolyBier21.pdf).
4. Hänseler, Hoogendoorn (2018), [TU Delft repository](https://repository.tudelft.nl/file/File_7089acb6-a4ac-4662-9bb5-7ae56af0b89d).
5. EPJ Web of Conferences (2025), [subway station control with a deep forecast](https://doi.org/10.1051/epjconf/202533404001).
6. Rosa, Pulido, Billoni, Guerrieri, Agnelli (2026), [Data-Driven Crowd Dynamics using Kinetic Theory and Ensemble-based Data Assimilation](https://arxiv.org/abs/2605.29968).
7. Strawn et al. (2023), [conformal prediction and shielding](https://arxiv.org/abs/2306.02551).
8. [Adaptive shielding](https://arxiv.org/abs/2506.11033) (2025).
9. [datameet/railways](https://github.com/datameet/railways), CC0 timetable.
10. Weidmann (1993), Transporttechnik der Fussgänger, ETH Zürich. Values as given in [arXiv 2601.02526](https://arxiv.org/abs/2601.02526).
11. [DM-Count](https://github.com/cvlab-stonybrook/DM-Count) (2020).
12. Zhang et al. (2016), [ShanghaiTech crowd dataset](https://github.com/desenzhou/ShanghaiTechDataset).
13. Romano, Patterson, Candès (2019), Conformalized Quantile Regression, NeurIPS.
14. G. K. Still, [gkstill.com](https://www.gkstill.com): significant risk above 4 people/m².
