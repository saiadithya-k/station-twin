# One-page summary for a railway professional or professor

**Station Twin** is a student research prototype. Everything in it is simulated, and it is not meant for use in a real station.

**The problem.** On festival evenings, crowds build up at the foot of overbridge stairs, often after a late platform change. Staff usually react once it is already crowded.

**What the prototype does.** It simulates a fictional junction with six platforms and two foot overbridges. From noisy camera counts it estimates the crowd, forecasts it 5 to 15 minutes ahead, and suggests one action: hold early passengers outside, slow entry, direct people to the other bridge, make the bridges one-way, announce platforms coach by coach, or ask operations to hold a train or keep a platform. A safety layer blocks unsafe suggestions, and a person approves or rejects each one.

**What I found.** See the results table in the README. The most useful simple measure was announcing platforms coach by coach, but that depends on passengers following the calls, which I had to assume.

**What I am unsure about.** My numbers for passenger behaviour, stair capacity with luggage, and how operations staff really decide are assumptions. That is why I am asking you.

## Ten questions

1. Where in a large station do you see crowding start first: stairs, landings, platforms or entrances? Did I miss a place?
2. How long before departure do passengers usually learn their platform, and how often does it change late?
3. Are coach-by-coach announcements realistic? Roughly what share of passengers would follow them on a festival evening?
4. Who can decide to hold a train, keep a platform or make a bridge one-way, and how long does each decision take?
5. Which of my actions would you never use, and which one is missing?
6. What do staff look at today to judge crowding? Is there a number, a camera view or only experience?
7. I treat 4 people per m² as the danger limit. Which limit or sign of danger do you use?
8. How many people per minute really get up a 3 m wide stair with luggage?
9. How many false alarms in one shift would make you stop trusting such a system?
10. What evidence would you need before trying this next to the normal procedure, without acting on it?

## How feedback is used
Replies are recorded in `docs/career/feedback_log.md` with the date and the person's role, and only with their permission. Each reply leads to a change, a new test, or a note on why nothing changed. Nobody has reviewed the project yet.
