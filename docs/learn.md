# The project in simple words

Read this once from top to bottom, then open the file named at the end of each part.

## The question
When a station gets dangerously crowded, staff usually act once it *is* crowded. Does acting on a forecast help, and how much? Everything here exists to answer that fairly.

## 1. The station is a map of boxes
Each platform half, stair, bridge deck and landing is a box with an area and a walking distance. Doors between boxes have a width. Landings are separate small boxes because crushes start at the foot and top of stairs, not in the middle of a large platform. (`configs/station.yaml`, `sim/station.py`)

## 2. The simulator moves people between boxes
Every passenger is one row in a table: which box, how far to walk, which train, how fast, when they react. Nobody has an exact position inside a box.
- More people per square metre means slower walking. The curve comes from published measurements.
- A door lets through only so many people per second, so a queue forms behind it.
- Because each person is one row, we can prove that nobody vanishes: inside + boarded + left = everyone who came.

This style is called *mesoscopic*: more detailed than water in pipes, much cheaper than tracking footsteps. (`sim/core.py`)

## 3. The twin is a second simulation that follows the first
The "real" station here is itself simulated. The twin runs the same rules but with different passengers and slightly wrong assumptions about behaviour. Once a minute it receives noisy camera counts and moves its own passengers so that its boxes match. This is a Kalman filter idea: trust the camera more when the twin is unsure, trust the twin more when the camera is noisy or silent. (`sensing/twin.py`)

## 4. The forecast
Three questions per box: what is the highest density in the next 0 to 5, 5 to 10 and 10 to 15 minutes, *if we change nothing*?
- **Last value:** assume nothing changes.
- **Twin rollout:** copy the twin and let it run 15 minutes.
- **Gradient boosting:** many small decision trees, each fixing the errors of the ones before.
- **Graph neural network:** each box is a node that exchanges messages with its neighbours, so a crowd on the concourse warns the stairs. It starts from the twin's rollout and learns the correction.

*If we change nothing* matters. If we trained on evenings where staff had acted, the model would learn that crowding tends to solve itself. (`forecast/dataset.py`)

**Uncertainty:** each model gives a low, middle and high value. Conformal calibration then widens or narrows the band using runs the model never saw, until about 80 of 100 true values fall inside.

## 5. The safety layer has the last word
Every action, from any policy or from the human, passes the same checks: does everyone still have a way out, is the place we send people to already crowded, have the stairs cleared before we reverse them, are we changing things too often, can we see well enough? If a check fails, nothing happens and the reason is logged. (`safety/shield.py`)

## 6. Four kinds of decision maker
- **Reactive rule:** when a box passes a level, work down a fixed list of actions.
- **Forecast rule:** *the same list*, triggered by the forecast.
- **Simulation search:** try each allowed action on copies of the twin, keep the best.
- **RL agent:** a small neural network that learned from thousands of simulated evenings which action lowers the harm score.

## 7. The experiment
Same evenings for every policy, seeds never used in training or tuning, at least 30 per scenario. We compare *pairs* (same evening, two policies), which removes the luck of the evening. The confidence interval says how far the average could move with other evenings.

An ablation removes one part at a time. If removing it changes nothing, it was not helping.

## 8. Checking the simulator
The fast simulator is compared with published walking speeds and with a detailed model in which every person has a position and a body (JuPedSim). If both show the same pattern, the shortcut is acceptable, and the measured gap tells you how far to trust it.

## 9. Explanations
The recommendation is fixed first. Then text is written from a fact sheet. A checker reads every number, source and action name in the text and throws the text away if one is unsupported. So even if a language model invents something, the operator does not see it, except when a wrong number happens to equal another true one on the sheet.

## What came out
The forecast helped the rule (32% less dangerous crowding than reacting at the limit). A fixed habit, announcing platforms coach by coach, did better. The RL agent learned that same habit. Simulation search had the lowest average when people ignored announcements, but had some very bad evenings. Details: `docs/report.md`.

## Words to know
| Word | Meaning |
|---|---|
| Digital twin | A model kept in step with a real system by its data |
| Fundamental diagram | The curve linking crowd density, speed and flow |
| Person-minutes above the limit | People in a too-crowded box, times the minutes they are there |
| Pinball loss | Error score for a forecast that gives a range rather than one number |
| Coverage | Share of true values that fall inside the forecast band |
| Shield | Code that blocks unsafe actions whatever the policy wants |
| Ablation | Removing one part to see what it was worth |
| Seed | Number that fixes all randomness, so a run can be repeated |
