# Technical report

*All results come from simulation. Brackets are 95% bootstrap confidence intervals over paired evenings.*

## Summary

On 180 unseen simulated evenings, a rule triggered by a forecast left 32% [18, 44] fewer person-minutes above 4 people/m² than the same rule reacting at that limit. Against a reactive rule with an early, tuned trigger the gain was 18% [-1, 34], which does not exclude zero, although 30% [20, 39] fewer people were exposed. A single fixed measure, announcing platforms coach by coach, did better than both, and the RL agent learned essentially that measure. When most passengers ignored those announcements, simulation search had the lowest average.

## 1. Question and design

The question is how much acting on a forecast reduces dangerous crowding compared with reacting after a limit is crossed. A fair answer needs three things.

- **One change at a time.** Reactive and forecast rules share the same list of actions, safety layer and evenings. Only the signal differs.
- **Separate tuning.** Each rule gets its own best trigger, chosen on 48 other evenings. Comparing a tuned forecast with an untuned reactive rule would flatter the forecast.
- **Strong simple baselines.** These include no action, the 4/m² limit, an early trigger, and one fixed preventive measure. The last was added after inspecting what the RL agent did, before the final comparison was read as a success for RL.

The primary measure is person-minutes above 4 people/m². Guidance treats density above about 4/m² as significantly riskier (`configs/limits.yaml`).

## 2. Station and simulator

The station has six platforms, two foot overbridges, stairs, two entrances, a concourse and a holding area, split into 35 zones. Train times follow the evening pattern of a public timetable. Loads, delays and events are invented.

Each passenger is one record with a zone, a remaining walking distance, a train and a personal pace. Speed falls with density (Weidmann 1993). Portals pass people at a rate set by width, two-way flow and crowding ahead. Every passenger ends as boarded, left the station, missed the train, found no space, or still inside. Tests check this every minute under random controls in all seven scenarios.

**Validation.** Level speeds lie within or close to the band from an independent laboratory experiment (mean error 0.04 m/s against the band's midpoint). In controlled one-way runs, stairs up, stairs down and decks came within 0.04, 0.06 and 0.11 m/s of the curves the model is built on; that checks the implementation, not the curves. Stair capacity reached 40 people per metre per minute. The Green Guide allows up to 66, and a field study of Indian station stairs reported roughly 21 to 38. A 4-hour evening takes about 0.09 s.

![Validation](../results/figures/simulator_validation.png)

**Against individual people.** The same surge was run in JuPedSim, where every person has a position. Both models rank the five surges the same way on peak density, and staggering lowers the peak in both. Mean gaps were 30% for peak landing density, 16% for stair flow and 9% for clearing time. In the largest surge the fast model gave 5.3 people/m² and 32 people per metre per minute, against 4.4 and 52 in detail. It therefore exaggerates severe crowding, which may inflate the benefit of any policy that avoids large surges.

## 3. Seeing: cameras and twin

Simulated cameras are noisy, 20 seconds late, sometimes silent, and undercount dense crowds. The twin runs its own passengers with nominal behaviour, corrects its zone counts with a Kalman-type update, and moves virtual passengers to match. It never reads the true state. Its error was 17% [15, 18] lower than the raw counts, and 26% [21, 31] lower in zones at or above 2/m².

## 4. Forecasting

The target is the highest density in each five-minute window if the controls stay as they are, computed by copying the simulated station and rolling it forward. Splits are by whole evening: 630 for training, 105 for calibration, 210 for testing. Bands are calibrated with conformal prediction, separately by predicted density.

| Model | Mean pinball loss |
|---|---:|
| Last value | 0.0608 |
| Gradient boosting without the twin's rollout | 0.0312 |
| Twin rollout alone | 0.0282 |
| Gradient boosting | 0.0226 |
| Spatio-temporal graph network | **0.0210** |

The graph network led gradient boosting by 0.0015 [0.0013, 0.0018]. The physics rollout alone beat a learned model without it, so most of the skill comes from combining the two. Overall coverage of the 80% band was 81 to 82%, but in truly dense zones (2/m² or more) it was only 69 to 70%, so the bands are too narrow where it matters most.

As an alarm, the network's upper bound missed 9% of events and gave 13.8 minutes of warning on average (capped at 16), but 82% of its alarms were false. The middle forecast missed 27%, with 55% false alarms. Alarms were measured on evenings without intervention, so prevented events are not counted as false.

## 5. Safety layer

Every action from every source passes the same checks: a way out for every zone, no sending people to a zone at or forecast near its limit, no reversal of occupied stairs, an uncrowded route from each platform, limits on how often controls change, and gentle actions only when sensors or forecasts are unreliable. Entry cannot stay paused for more than 10 minutes. All 15 unsafe attempts in the tests are blocked, and random actions passed through the layer broke no rule.

One tuning lesson: the first uncertainty threshold (1.5 people/m²) blocked rerouting in most crowded minutes, exactly when it was needed. It was raised to 4.0 on tuning evenings.

## 6. Results

Averages over the six crowded scenarios, 30 unseen evenings each:

| Policy | Person-min above limit | People exposed | Minutes above limit | Missed trains | Actions |
|---|---:|---:|---:|---:|---:|
| No action | 5,524 | 1,661 | 20.6 | 135 | 0 |
| Reactive at the limit | 3,424 | 1,293 | 12.1 | 81 | 10.3 |
| Reactive, tuned early trigger | 2,838 | 992 | 10.2 | 80 | 20.3 |
| Forecast, tuned trigger | 2,337 | 692 | 8.1 | 75 | 13.8 |
| Simulation search | 1,742 | 467 | 5.8 | 92 | 11.0 |
| Fixed coach-by-coach announcements | 1,322 | 282 | 4.2 | 76 | 1.0 |
| RL agent | 1,310 | 279 | 4.1 | 67 | 6.3 |

![Main result](../results/figures/main_result.png)

**The forecast helps the rule, with conditions.** The tuned rule acts when the *upper* bound for the next five minutes reaches 5.5/m². Acting when the *middle* forecast reaches 4/m² within ten minutes gave no gain (-2% [-19, 13]). Longer horizons made the rule act more often and did worse in tuning. Replacing the upper bound by the middle forecast, with its own tuned trigger, left 44% more person-minutes above the limit.

**Perfect foresight did not rescue the rule.** With a perfect forecast the rule improved on the limit rule by 26% [9, 42], no better than with the real forecast. The fixed order of actions, not forecast quality, is the bottleneck.

**RL matched one fixed habit.** The agent switches on coach-by-coach announcements within the first minutes and then mostly asks for short train holds. Its lead over the fixed measure was 1% [-0, 3]. The trained agent used the forecast to some benefit (26% [8, 45] against an agent without it).

**Search is strong on average and has bad tails.** It beat the limit rule by 49% [32, 63], but trailed the fixed measure by 32% [-7, 94] in person-minutes. Averaging over three possible behaviours, meant to handle uncertainty, added nothing measurable (0% [-33, 27]).

![Ablation](../results/figures/ablation.png)

**Changed behaviour.** On 50 further evenings per case, search had the lowest average in all five cases. When 60% ignored coach calls, the fixed measure rose to 3,040 person-minutes and search to 1,924. The intervals of search, the fixed measure and the RL agent overlap in every case, so this is an indication, not proof.

![Changed behaviour](../results/figures/behaviour_shift.png)

**A typical failure.** In the worst search evening (27,411 person-minutes) a one-way loop was started as the concourse stairs filled. Ending it requires the stairs to clear, and they did not clear for an hour. A safety rule that is right in itself removed the only way back. Such actions need a much stricter test before they start.

## 7. Vision and explanations

A pretrained counter (DM-Count, trained on UCF-QNRF) was tested on 200 public photos from ShanghaiTech. Mean absolute error was 78.5 people in dense scenes (mean 447 people, 15% relative error) and 15.5 in street scenes (mean 120, 10%), where it undercounted by 11%. The photos do not show railways.

Explanations are written after the action is fixed. A checker compares every number, source and action name with a fact sheet and the cited passages. No unsupported content appeared in 210 situations. Of 210 deliberately corrupted texts it caught 206; the four misses were altered numbers that equalled another true value. No real LLM was available for this evaluation.

## 8. Limitations

- Nothing is calibrated on a real station, and the twin shares the simulator's physics.
- The harm score, compliance and acceptance rates are assumed. Coach-by-coach announcements cost almost nothing in the score, which favours them.
- Festival and faulty-sensor scenarios use the same underlying evenings, so the six scenarios are not fully independent and pooled intervals are somewhat too narrow.
- Triggers were chosen on 48 evenings per setting, and the tuning curves are noisy. A different tuning set could pick a different trigger.
- Crowd pressure, falls and panic are not modelled. Density is only a proxy for danger.
- Faulty cameras that read consistently half or 60% high are not detected.
- Decision times exclude the forecast. Search took 67 ms per decision on average, up to about 0.4 s in the slowest 5% of its worst evening.

## 9. What I would do next

1. Make the shield treat hard-to-reverse actions as commitments, with a stress test before approval.
2. Give announcements a realistic cost and obedience, then retrain the RL agent under that uncertainty.
3. Replace the fixed action order in the forecast rule, since better forecasts alone will not improve it.
4. Calibrate stairs and landings on field data from an Indian station.
