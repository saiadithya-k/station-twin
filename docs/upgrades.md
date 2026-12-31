# What changed in version 2, and why

Each part is short enough to explain aloud. Numbers are simulated unless they say otherwise.

## 1. A bug that made crowds look worse
**What:** when a stair landing got very full, people crossed it at a crawl even if the stairs ahead were free. Sending in 5 people per second got only half as many through as 4 per second.
**Why it was wrong:** a queue moves up as fast as its front is served. Density slows people who walk freely, not people who wait their turn.
**Fix:** on landings, stairs and decks, a queue now moves at least as fast as the exit ahead lets people through.
**Proof:** in the largest surge the peak is now 4.5 people/m² against 4.4 in the detailed model; version 1 said 5.3.
**Lesson:** version 1's "one-way loop trap" and its best policy both came partly from this bug. Test the simulator before trusting a policy trained in it.

## 1b. A jam that never ended
**What:** one evening stayed gridlocked for over two hours. Two packed streams met on a stair and blocked each other.
**Why it was wrong:** in recordings of real people at the same density, opposing streams still moved about 38 people per metre and minute.
**Fix:** opposing people can trade places, and the weaker stream keeps part of the width.
**Lesson:** look at your worst run, not only at the average.

## 2. An information leak
**What:** in the long-delay scenario the twin knew the full delay from the first minute.
**Fix:** delays now reach the twin in steps, as reports would. A test checks that the page never shows a delay early.

## 3. Real data where the licence allows
- **Walking speed:** 14 recordings of real people in corridors (Forschungszentrum Jülich, shipped with PedPy). The simulator's curve is compared with them.
- **Two-way flow:** the same recordings support the assumed 15% loss when two streams meet.
- **Camera error:** a real counting model was run on 498 public photos. Its errors, including its habit of undercounting, now drive the simulated cameras.

## 4. Fair baselines
Every rule-based family got the same 16 tuning attempts on the same 48 evenings; search got 4 because it is slower. A published method, feedback gating, was added. So was the strongest simple idea: a good habit plus a tuned reactive rule.

## 5. The original contribution: planning on twins that disagree
**Question:** what stops simulation search from doing better?
**Experiment:** I gave the search perfect knowledge of one thing at a time. Knowing exactly how passengers behave barely helped. Knowing the exact state of the crowd helped a lot.
**Idea:** one twin is always wrong somewhere. So run three, each with different passengers and habits, correct all of them with the same cameras, and try every action on all three.
**Result:** it did not clearly work. The state estimate improved by 10%, but dangerous crowding fell only 4% (-12 to 18%), which could be luck. A promising pilot is not a result.
**What was dropped:** five twins and a "plan for the worst twin" rule gave no measured gain. Learning each camera's lasting error gave none either.

## 6. Harder tests for the forecaster
New random evenings are easy: they look like the training data. Version 2 also tests changed behaviour, and leaves a whole scenario out of training.

## 7. An independent safety audit
The shield decides with estimates. A separate monitor compares every order with the *true* crowd, and counts broken rules and orders that were only wrong because the cameras were.

## 8. Statistics
The comparisons were fixed in code before the final run. Each uses the same evenings for both policies, a sign-flip test, and Holm's correction, because many tests give many chances to be lucky.

## 9. Production
The dashboard no longer needs PyTorch: the network was rewritten in NumPy and gives the same output. Visitors have separate sessions. Model files carry hashes, and the server refuses a file that does not match.

## Before and after

| | Version 1 | Version 2 |
|---|---|---|
| Large surge, peak density (detailed model: 4.4) | 5.3 | 4.5 |
| Longest jam | over 2 hours | clears; tested |
| Error of the crowd estimate against raw cameras | 17% lower | 30% lower |
| Forecaster tested on scenario types left out of training | no | yes, three |
| Policies compared; evenings per scenario | 14; 30 | 14; 40 |
| Published baseline, equal tuning | no | yes |
| Significance tests with correction | no | yes |
| Independent safety audit | no | 6,864 evenings, no hard rule broken |
| Server memory | about 790 MB | about 215 MB |

Version 1 and version 2 crowding numbers cannot be compared directly, because the simulator itself changed.
