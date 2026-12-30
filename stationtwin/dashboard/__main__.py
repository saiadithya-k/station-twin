import argparse
import uvicorn

p = argparse.ArgumentParser(); p.add_argument("--host", default="127.0.0.1"); p.add_argument("--port", type=int, default=8000); a = p.parse_args()
print(f"Station Twin dashboard: http://localhost:{a.port}")
uvicorn.run("stationtwin.dashboard.server:app", host=a.host, port=a.port, log_level="warning")
