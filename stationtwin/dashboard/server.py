"""HTTP API and page of the operator dashboard. Interactive API documentation: /docs"""

from __future__ import annotations

import json
import logging
import os
import re
import secrets
import time
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import __version__
from ..config import ROOT, limits_table
from ..explain.engine import OllamaLLM
from ..forecast.models import load, registry
from ..logs import setup_logging
from ..safety.actions import ACTIONS, LABELS
from ..sim.demand import SCENARIO_LABELS, SCENARIOS
from ..sim.station import build_station
from .monitoring import Monitor
from .session import DEMO_SCENARIO, DEMO_SEED, Session, SessionStore, minutes_in

setup_logging()
log = logging.getLogger("stationtwin.dashboard")
HERE = Path(__file__).parent
FORECASTER = load()
LLM = OllamaLLM(os.environ["OLLAMA_MODEL"]) if os.environ.get("OLLAMA_MODEL") else None
STORE = SessionStore(FORECASTER, LLM, capacity=int(os.environ.get("MAX_SESSIONS", "12")))
MONITOR = Monitor()
app = FastAPI(
    title="Station Twin",
    version=__version__,
    description="Simulated station: state, forecast, recommendations and what-if tests. All data is simulated. "
    "Research prototype, not certified for safety.",
)
app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")


class Start(BaseModel):
    scenario: str = Field(DEMO_SCENARIO, description="One of the scenario ids listed by /api/layout")
    seed: int = Field(
        DEMO_SEED, ge=0, le=999_999, description="Evening number; the same number gives the same evening"
    )


class Step(BaseModel):
    minutes: int = Field(1, ge=1, le=30)
    auto: bool = Field(False, description="Approve every recommendation automatically")


class Act(BaseModel):
    action: str = Field(description="One of the action ids listed by /api/layout")


class Decision(BaseModel):
    ok: bool
    detail: str
    state: dict[str, Any]


@app.middleware("http")
async def observe(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
    """Gives each visitor an anonymous session, times every request and turns a crash into a clear message."""
    sid = request.cookies.get("sid", "")
    fresh = not re.fullmatch(r"[0-9a-f]{32}", sid)
    if fresh:
        sid = secrets.token_hex(16)
    request.state.sid = sid
    t = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        log.exception("request failed", extra=dict(path=request.url.path, session=sid[:6]))
        response = JSONResponse(
            dict(detail="The server hit an unexpected error. Press Start again to reset this evening."), 500
        )
    route = request.scope.get("route")
    MONITOR.record(getattr(route, "path", "other"), response.status_code, time.perf_counter() - t)
    if fresh:
        response.set_cookie("sid", sid, httponly=True, samesite="lax", max_age=86_400)
    if request.url.path.startswith("/static"):
        response.headers["Cache-Control"] = "no-cache"  # check for a new version, reuse the file if unchanged
    session = getattr(request.state, "session", None)
    if session and response.status_code < 400:  # lets another server continue this evening
        response.set_cookie("evening", session.recipe(), httponly=True, samesite="lax", max_age=86_400)
    return response


def mine(request: Request) -> Session:
    s = STORE.get(request.state.sid, request.cookies.get("evening", ""))
    s.used = time.monotonic()
    request.state.session = s
    return s


def known(action: str) -> str:
    if action not in ACTIONS:
        raise HTTPException(422, "Unknown action")
    return action


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(HERE / "static/index.html")


@app.get("/health", tags=["operations"])
def health() -> dict[str, Any]:
    """Liveness, version and which model is loaded."""
    r = registry()
    return dict(
        status="ok",
        version=__version__,
        model=r["selected"],
        model_version=r.get("version"),
        sessions=len(STORE.items),
    )


@app.get("/metrics", tags=["operations"], response_class=PlainTextResponse)
def metrics() -> str:
    """Counters in Prometheus text format, including how well the forecast band is holding."""
    return MONITOR.prometheus([s.watch.report() for s in list(STORE.items.values())])


@app.get("/api/layout", tags=["station"])
def layout() -> dict[str, Any]:
    st = build_station()
    return dict(
        names=st.names,
        labels=st.labels,
        area=st.area.tolist(),
        kind=st.kind.tolist(),
        scenarios=SCENARIO_LABELS,
        actions=[dict(id=a, label=LABELS[a]) for a in ACTIONS if a != "noop"],
        limits=limits_table(),
        forecaster=FORECASTER.name,
        explainer=LLM.name if LLM else "template",
        demo=dict(scenario=DEMO_SCENARIO, seed=DEMO_SEED),
    )


@app.get("/api/story", tags=["demo"])
def story() -> dict[str, Any]:
    """The recorded guided demo: four moments from one simulated evening, plus the averages over all test evenings."""
    f = HERE / "static/story.json"
    if not f.exists():
        raise HTTPException(
            404, "The guided demo has not been recorded. Run: python -m stationtwin.dashboard.story"
        )
    return json.loads(f.read_text(encoding="utf-8"))


@app.get("/api/state", tags=["station"])
def state(request: Request) -> dict[str, Any]:
    """Called once when the page opens. A long evening from another server would take too long to rebuild here."""
    if request.state.sid not in STORE.items and minutes_in(request.cookies.get("evening", "")) > 45:
        s = STORE.start(request.state.sid, DEMO_SCENARIO, DEMO_SEED)
        request.state.session = s
        return s.state()
    s = mine(request)
    with s.lock:
        return s.state()


@app.post("/api/start", tags=["station"])
def start(x: Start, request: Request) -> dict[str, Any]:
    if x.scenario not in SCENARIOS:
        raise HTTPException(422, "Unknown scenario")
    s = STORE.start(request.state.sid, x.scenario, x.seed)
    request.state.session = s
    return s.state()


@app.post("/api/step", tags=["station"])
def step(x: Step, request: Request) -> dict[str, Any]:
    s = mine(request)
    with s.lock:
        s.visitor_step(x.minutes, x.auto)
        return s.state()


@app.post("/api/approve", tags=["decisions"])
def approve(x: Act, request: Request) -> Decision:
    """Carry out an action if the safety layer allows it. The operator cannot override the safety layer."""
    s = mine(request)
    with s.lock:
        ok, detail = s.visitor_decide(known(x.action))
        MONITOR.decisions["approved" if ok else "blocked"] += 1
        return Decision(ok=ok, detail=detail, state=s.state())


@app.post("/api/reject", tags=["decisions"])
def reject(request: Request) -> dict[str, Any]:
    s = mine(request)
    with s.lock:
        s.visitor_reject()
        MONITOR.decisions["rejected"] += 1
        return s.state()


@app.post("/api/whatif", tags=["decisions"])
def whatif(x: Act, request: Request) -> dict[str, Any]:
    """Test one action on the twins only."""
    s = mine(request)
    with s.lock:
        return s.whatif(known(x.action))


__all__ = ["ROOT", "app"]
