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

## Free hosting (not published yet)
The server needs about 215 MB of memory, so it should fit a 512 MB free plan. Free plans sleep when idle and have slow processors, so the first visit takes longer.

- **Render:** `render.yaml` describes the service. Connect the GitHub repository and choose Blueprint.
- **Hugging Face Spaces:** create a Docker Space, push the repository, and add `sdk: docker` and `app_port: 8000` to the README header it asks for.

Before publishing, check that you are happy with a public page that carries your name, and keep the "simulated, not certified" notice visible. The page stores one anonymous cookie to keep visitors apart. It collects no personal data.

## Models
`models/selected.json` is the registry: selected model, version, training settings, and a hash of every model file. The server refuses to start with a model file that does not match its hash.
