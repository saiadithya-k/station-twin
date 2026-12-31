# Assumptions

Density limits and their status (cited or assumed) are in `configs/limits.yaml`. Everything below is **assumed** unless it names a source.

| Topic | Assumption |
|---|---|
| Station | Fictional junction. Six platform faces on four platform areas, two 6 m wide FOBs (6 m is one of two standard widths announced by Indian Railways, PIB 2115507), 4.5 m concourse stairs, 3 m platform stairs. |
| Zones | Crowding is uniform inside a zone. Landings (40 m²) are separate zones because that is where queues form. |
| Walking | Weidmann (1993) curves: level 1.34 m/s, stairs up 0.61 m/s, stairs down 0.694 m/s, jam at 5.4 people/m². |
| Packed crowds | A waiting queue moves as fast as its front is served. Shuffling speed 0.05 m/s. Nobody enters a zone above 6.5/m². |
| Two-way stairs | Balanced two-way flow costs 15% of capacity (real corridors: about 9 to 21%, `data/real`). In a jam, opposing streams trade places and the weaker one keeps up to 35% of the width. Staff reduce the loss by 60% and add 5% capacity. |
| Passengers | 10% come late, 15% walk slowly, group sizes 1 to 5, 8% use the rear entrance, 70% follow a reroute request. |
| Trains | Times follow a public timetable (datameet, CC0). Loads, specials, delays and platform changes are invented. |
| Reaction to announcements | 20 s plus an exponential delay averaging 45 s. Coach-by-coach announcements spread it over 6 more minutes. |
| Coach-by-coach calls | 60% obey on average, 30 to 90% in the "real" station. The twin assumes 60%. |
| Requests to operations | A 5 minute train hold is accepted 60% of the time, keeping a platform 40%. The search assumes 50% for both. |
| Cameras | **Measured, not assumed:** size and bias of the error come from a real counting model on 498 public photos. Assumed: 70% of the error variance lasts all evening, 20 s delay, short outages. Faulty scenario: 35% of cameras die, freeze, read half or read 60% high. |
| What the control room knows | Timetable, bookings, platform changes 4 to 8 minutes before the public hears, and delays only as they are reported, in steps. |
| Twin mismatch | The "real" station differs at random in walking speed (±8%), compliance (±20 points), reaction time (±30%), stair capacity (±8%), number of passengers (±12%) and obedience to coach calls. The twins never see the true values. |
| Harm score | Person-minutes above 4/m² (weight 1), above 3/m² (0.25), missed trains (3), waiting minutes (0.05), each action (5). |

Which of these change the conclusion is tested in the sensitivity table of `results/tables.md`.
