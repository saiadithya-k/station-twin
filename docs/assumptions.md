# Assumptions

Density limits and their status (cited or assumed) are in `configs/limits.yaml`. Everything below is **assumed** unless it names a source.

| Topic | Assumption |
|---|---|
| Station | Fictional junction. Six platform faces on four platform areas, two 6 m wide FOBs (6 m is one of two standard widths announced by Indian Railways, PIB 2115507), 4.5 m concourse stairs, 3 m platform stairs. |
| Zones | Crowding is uniform inside a zone. Landings (40 m²) are separate zones because that is where queues form. |
| Walking | Weidmann (1993) curves: level 1.34 m/s, stairs up 0.61 m/s, stairs down 0.694 m/s, jam at 5.4 people/m². |
| Packed crowds | Shuffling speed 0.05 m/s. 20% of peak flow is kept for people leaving stairs, 5% for people joining. Nobody enters above 6.5/m². |
| Two-way stairs | Balanced two-way flow costs 15% of capacity. Staff reduce that loss by 60% and add 5% capacity. |
| Passengers | 10% come late, 15% walk slowly, group sizes 1 to 5, 8% use the rear entrance, 70% follow a reroute request. |
| Trains | Times follow a public timetable (datameet, CC0). Loads, specials, delays and platform changes are invented. |
| Reaction to announcements | 20 s plus an exponential delay averaging 45 s. Coach-by-coach announcements spread it over 6 more minutes. |
| Requests to operations | A 5 minute train hold is accepted 60% of the time, keeping a platform 40%. The search assumes 50% for both. |
| Cameras | 12% random error, 5% calibration error, undercount up to 25% (15 to 35% in the "real" station) in dense crowds, 20 s delay, short outages. Faulty scenario: 35% of cameras die, freeze, read half or read 60% high. |
| What the control room knows | Timetable, bookings, running late trains, and platform changes 4 to 8 minutes before the public hears. |
| Twin mismatch | The "real" station differs from the twin in walking speed, compliance, reaction time, stair capacity and number of passengers. The twin never sees the true values. |
| Harm score | Person-minutes above 4/m² (weight 1), above 3/m² (0.25), missed trains (3), waiting minutes (0.05), each action (5). |
