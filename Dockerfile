FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
# CPU build of PyTorch keeps the image small; the dashboard needs no GPU
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu
COPY pyproject.toml README.md ./
COPY stationtwin ./stationtwin
COPY configs ./configs
COPY data/timetable_evening.csv data/README.md ./data/
COPY docs/knowledge ./docs/knowledge
COPY models ./models
COPY results ./results
COPY tests ./tests
RUN pip install --no-cache-dir -e ".[dev]"
EXPOSE 8000
CMD ["python", "-m", "stationtwin.dashboard", "--host", "0.0.0.0"]
