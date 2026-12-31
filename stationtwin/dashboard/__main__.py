"""Starts the dashboard: python -m stationtwin.dashboard"""

import argparse
import os

import uvicorn


def main() -> None:
    p = argparse.ArgumentParser(description="Station Twin dashboard")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    a = p.parse_args()
    print(f"Station Twin dashboard: http://localhost:{a.port}  (API documentation at /docs)")
    uvicorn.run("stationtwin.dashboard.server:app", host=a.host, port=a.port, log_level="warning")


if __name__ == "__main__":
    main()
