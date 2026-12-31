# Running and hosting

## On your computer
`pip install -e .` and `python -m stationtwin.dashboard`. On Windows, double-click `start_dashboard.bat`.

| Variable | Meaning | Default |
|---|---|---|
| `PORT` | Port of the web server | first free port from 8000 |
| `MAX_SESSIONS` | Visitors kept in memory at once; the oldest is dropped | 12 |
| `LOG_LEVEL`, `LOG_FORMAT=text` | Logging; JSON lines by default | `INFO` |
| `OLLAMA_MODEL` | Let a local LLM phrase explanations, for example `llama3.2` | off |
| `STATION_FILE` | Another station layout, for example `configs/station_large.yaml` (experiments only; the map is drawn for the default station) | default station |

- `/docs`: interactive API documentation
- `/health`: version and loaded model
- `/metrics`: request counts and times, decisions, and how well the forecast band is holding, in Prometheus format

## Hosting
The live version runs on Vercel's free plan at [station-twin.vercel.app](https://station-twin.vercel.app). `vercel.json` tells Vercel to build the `Dockerfile` and run it in Mumbai. Every push to `main` publishes a new version.

Vercel may answer one visitor from several servers. So the browser keeps a short recipe of the evening (scenario, number and clicks) in a cookie, and any server can repeat it exactly. A whole evening takes about 14 seconds or more to repeat, so a reopened page starts a new evening if the old one is long.

`render.yaml` describes the same service for Render, which asks for a payment card even on its free plan.

The page stores two anonymous cookies, one to keep visitors apart and one for the recipe. It collects no personal data.

## Models
`models/selected.json` is the registry: selected model, version, training settings, and a hash of every model file. The server refuses to start with a model file that does not match its hash.
