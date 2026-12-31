# Runtime image of the dashboard: no PyTorch, no GPU, non-root, one worker.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/* && useradd -m app
WORKDIR /app
COPY pyproject.toml README.md ./
COPY stationtwin ./stationtwin
COPY configs ./configs
COPY data/timetable_evening.csv ./data/
COPY docs/knowledge ./docs/knowledge
COPY models/gnn.npz models/gnn_offsets.npy models/selected.json ./models/
RUN pip install --no-cache-dir -e . && chown -R app /app
USER app
# generic CPU: the compiled simulator then loads on whatever processor the host gives us
ENV PORT=8000 MAX_SESSIONS=6 NUMBA_NUM_THREADS=1 NUMBA_CPU_NAME=generic NUMBA_CPU_FEATURES=
# compile the simulator now, so the first visitor does not wait for it
RUN python -c "import stationtwin.dashboard.server as s; from stationtwin.dashboard.session import *; Session(DEMO_SCENARIO, DEMO_SEED, s.FORECASTER)"
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ[\"PORT\"]}/health')"
CMD ["python", "-m", "stationtwin.dashboard", "--host", "0.0.0.0"]
