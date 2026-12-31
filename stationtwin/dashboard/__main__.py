"""Starts the dashboard: python -m stationtwin.dashboard"""

import argparse
import os
import socket
import threading
import time
import urllib.error
import urllib.request
import webbrowser

import uvicorn

FIRST_PORT = 8000


def is_free(host: str, port: int) -> bool:
    """True if nothing answers on the port and we can take it."""
    with socket.socket() as probe:
        probe.settimeout(0.3)
        if probe.connect_ex(("127.0.0.1", port)) == 0:
            return False
    with socket.socket() as probe:
        try:
            probe.bind((host, port))
        except OSError:
            return False
    return True


def free_port(host: str, first: int = FIRST_PORT, tries: int = 50) -> int:
    for port in range(first, first + tries):
        if is_free(host, port):
            return port
    raise SystemExit(f"Ports {first} to {first + tries - 1} are all in use. Choose one with --port.")


def open_when_ready(url: str) -> None:
    for _ in range(240):
        try:
            with urllib.request.urlopen(f"{url}/health", timeout=2):
                webbrowser.open(url)
                return
        except (urllib.error.URLError, OSError):
            time.sleep(0.5)


def main() -> None:
    p = argparse.ArgumentParser(description="Station Twin dashboard")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, help="default: PORT, or the first free port from 8000")
    p.add_argument("--open", action="store_true", help="open the page in the browser when it is ready")
    a = p.parse_args()
    port = a.port or int(os.environ.get("PORT") or 0) or free_port(a.host)
    url = f"http://127.0.0.1:{port}"
    print(f"Station Twin dashboard: {url}  (API documentation at /docs)", flush=True)
    if a.open:
        threading.Thread(target=open_when_ready, args=(url,), daemon=True).start()
    uvicorn.run("stationtwin.dashboard.server:app", host=a.host, port=port, log_level="warning")


if __name__ == "__main__":
    main()
