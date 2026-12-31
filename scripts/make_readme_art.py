"""Draws the animated README pictures. Numbers come from results/main.csv.

Needs fonttools and brotli: pip install fonttools brotli
"""

import base64
import csv
import io
import random
from collections import defaultdict
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/images"
FONTS = ROOT / "stationtwin/dashboard/static"
DUSK, LOW, SLAB, SOFT = "#262c57", "#1f2449", "#444e8c", "#c3c6e6"
CREAM, LAMP, HOT, BLUE, INK = "#fdf1da", "#ffc864", "#ff6242", "#4a80c4", "#23264a"


def face(name: str, weight: int, file: str, text: str) -> str:
    font = TTFont(FONTS / file)
    options = subset.Options(layout_features=["*"], flavor="woff2")
    s = subset.Subsetter(options)
    s.populate(text=text)
    s.subset(font)
    font.flavor = "woff2"
    buffer = io.BytesIO()
    font.save(buffer)
    data = base64.b64encode(buffer.getvalue()).decode()
    return f"@font-face{{font-family:{name};font-weight:{weight};src:url(data:font/woff2;base64,{data})}}"


ASCII = "".join(map(chr, range(32, 127))) + "²"
STYLE = (
    face("K", 600, "khand-latin-600-normal.woff2", ASCII)
    + face("M", 400, "mukta-latin-400-normal.woff2", ASCII)
    + ".k{font-family:K,'Arial Narrow',sans-serif;font-weight:600}.m{font-family:M,Arial,sans-serif}"
)
STILL = "@media(prefers-reduced-motion:reduce){*{animation-duration:.01s!important;animation-iteration-count:1!important}}"


def save(name: str, w: int, h: int, title: str, css: str, body: str) -> None:
    (OUT / name).write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-label="{title}">'
        f"<title>{title}</title><style>{STYLE}{css}{STILL}</style>{body}</svg>\n",
        encoding="utf-8",
    )


def banner() -> None:
    rng = random.Random(4)
    w, h = 1280, 440
    hindi = face("H", 600, "khand-devanagari-600-normal.woff2", "नवरंग जंक्शन")
    css = hindi + f"""
.h{{font-family:H,sans-serif;font-weight:600}}
.train{{animation:train 14s cubic-bezier(.3,0,.3,1) infinite}}
@keyframes train{{0%,6%{{transform:translateX(-1420px)}}24%,64%{{transform:none}}86%,100%{{transform:translateX(1420px)}}}}
.w{{animation:walk linear infinite}}@keyframes walk{{from{{transform:translateX(-60px)}}to{{transform:translateX(1340px)}}}}
.b{{animation:walkback linear infinite}}@keyframes walkback{{from{{transform:translateX(1340px)}}to{{transform:translateX(-60px)}}}}
.hot{{animation:heat 14s ease-in-out infinite}}@keyframes heat{{0%,18%{{fill:{SLAB}}}40%{{fill:#ba5c7c}}50%,56%{{fill:{HOT}}}78%,100%{{fill:{SLAB}}}}}
.q{{animation:gather 14s ease-in-out infinite}}@keyframes gather{{0%,18%{{opacity:0}}44%,58%{{opacity:1}}78%,100%{{opacity:0}}}}
.pin{{animation:pin 14s ease-in-out infinite}}@keyframes pin{{0%,40%{{opacity:0;transform:translateY(8px)}}46%,60%{{opacity:1;transform:none}}66%,100%{{opacity:0;transform:none}}}}
.lamp{{animation:lamp 5s ease-in-out infinite}}@keyframes lamp{{50%{{opacity:.55}}}}"""
    b = [f'<rect width="{w}" height="{h}" fill="{DUSK}"/>']
    # overbridge and its stairs
    b.append(
        '<path d="M905 118H1280V136H905z" fill="#5a659f"/><path d="M905 136H1280V146H905z" fill="#353d75"/>'
    )
    b.append(
        f'<path d="M905 82H1280M905 82V118M985 82V118M1065 82V118M1145 82V118M1225 82V118" stroke="{SOFT}" stroke-width="3" opacity=".6" fill="none"/>'
    )
    b.append('<path d="M1150 146h26v176h-26z" fill="#353d75"/>')
    b.append(
        f'<path d="M905 118L690 322H905z" fill="#1b2042"/><path class="hot" d="M905 118L690 322H728L905 154z" fill="{SLAB}"/>'
    )
    # track and train, behind the platform edge
    coaches = "".join(
        f'<g transform="translate({x},0)"><rect y="232" width="196" height="78" rx="4" fill="{BLUE}"/><rect y="232" width="196" height="14" rx="4" fill="#6ba0de"/>'
        + "".join(
            f'<rect x="{14 + 25 * i}" y="258" width="16" height="20" rx="2" fill="#ffd98c"/>'
            for i in range(7)
        )
        + "</g>"
        for x in range(-30, 1000, 202)
    )
    engine = '<path d="M980 232h190q30 6 44 46v32H980z" fill="#d6683e"/><path d="M1160 246h20q14 6 20 28h-40z" fill="#ffd98c"/>'
    # people queueing on the stairs
    queue = []
    for _ in range(95):
        u = rng.random()
        x, y = 716 + u * 178, 311 - u * 169 + rng.uniform(-3, 16)
        queue.append(f'<rect x="{x:.0f}" y="{y - 15:.0f}" width="5" height="14" rx="2" fill="{CREAM}"/>')
    b.append(f'<g class="train">{coaches}{engine}</g>')
    b.append(
        f'<path d="M905 118L690 322H728L905 154z" class="hot" fill="{SLAB}"/><g class="q">{"".join(queue)}</g>'
    )
    b.append(
        f'<g class="pin"><path d="M800 188v-62" stroke="{HOT}" stroke-width="4"/><rect x="742" y="88" width="116" height="40" rx="4" fill="{HOT}" stroke="{CREAM}" stroke-width="2.5"/><text x="800" y="118" text-anchor="middle" font-size="29" class="k" fill="{INK}">Too full</text></g>'
    )
    b.append(f'<path d="M0 322H1280V440H0z" fill="{SLAB}"/><path d="M0 322H1280V330H0z" fill="{LAMP}"/>')
    for i in range(110):
        y = rng.uniform(346, 432)
        size = 15 + (y - 346) * 0.12
        dur = rng.uniform(26, 60)
        shade = rng.choice([CREAM, CREAM, CREAM, "#ffd9a0", "#bfe3ff", "#ffb7a0"])
        b.append(
            f'<rect class="{"w" if i % 3 else "b"}" y="{y - size:.0f}" width="{size * 0.36:.1f}" height="{size:.0f}" rx="{size * 0.16:.1f}" fill="{shade}" style="animation-duration:{dur:.0f}s;animation-delay:-{rng.uniform(0, dur):.1f}s"/>'
        )
    # name
    b.append(f'<text x="56" y="62" font-size="32" class="h lamp" fill="{LAMP}">नवरंग जंक्शन</text>')
    b.append(f'<text x="54" y="154" font-size="102" class="k" fill="{CREAM}">Station Twin</text>')
    b.append(
        f'<text x="56" y="200" font-size="29" class="m" fill="{CREAM}">Act before a crowd becomes dangerous.</text>'
    )
    save(
        "banner.svg",
        w,
        h,
        "Station Twin. Act before a crowd becomes dangerous. A train arrives and a staircase fills with people, then clears.",
        css,
        "".join(b),
    )


def results() -> None:
    total, count = defaultdict(float), defaultdict(int)
    with open(ROOT / "results/main.csv", newline="") as f:
        for r in csv.DictReader(f):
            if r["scenario"] != "normal":
                total[r["policy"]] += float(r["danger_person_min"])
                count[r["policy"]] += 1
    rows = [
        ("no_action", "Do nothing", "#8a93c9"),
        ("reactive_limit", "React at the danger limit", "#8a93c9"),
        ("forecast_tuned", "Same rule, acting on the forecast", LAMP),
        ("rl", "Reinforcement learning", "#8a93c9"),
        ("habit", "One habit: announce coach by coach", "#8a93c9"),
        ("habit_reactive", "That habit + the reactive rule", "#8a93c9"),
        ("search", "Search on three digital twins", LAMP),
    ]
    mean = {k: total[k] / count[k] for k, _, _ in rows}
    w, h, x0, full = 1000, 92 + 50 * len(rows) + 40, 372, 520
    css = ".bar{transform-box:fill-box;transform-origin:left;animation:grow 1.4s cubic-bezier(.2,.7,.2,1) both}@keyframes grow{from{transform:scaleX(0)}}.v{animation:in .5s both}@keyframes in{from{opacity:0}}"
    b = [
        f'<rect width="{w}" height="{h}" fill="{DUSK}"/>',
        f'<text x="32" y="50" font-size="33" class="k" fill="{CREAM}">Dangerous crowding on a busy evening</text>',
    ]
    for i, (key, label, colour) in enumerate(rows):
        y, v = 82 + 50 * i, mean[key]
        width = full * v / mean["no_action"]
        strong = colour == LAMP
        b.append(
            f'<text x="{x0 - 16}" y="{y + 23}" text-anchor="end" font-size="20" class="m" fill="{CREAM if strong else SOFT}">{label}</text>'
        )
        b.append(
            f'<path class="bar" style="animation-delay:{0.18 * i:.2f}s" d="M{x0} {y}h{width - 4:.0f}q4 0 4 4v24q0 4 -4 4h-{width - 4:.0f}z" fill="{colour}"/>'
        )
        b.append(
            f'<text class="k v" style="animation-delay:{0.18 * i + 1:.2f}s" x="{x0 + width + 12:.0f}" y="{y + 25}" font-size="25" fill="{CREAM}">{v:,.0f}</text>'
        )
    b.append(
        f'<text x="32" y="{h - 18}" font-size="17" class="m" fill="{SOFT}">Person-minutes above 4 people per m². Mean of {count["search"]} simulated evenings the system had never seen. Lower is better.</text>'
    )
    save(
        "results.svg",
        w,
        h,
        "Dangerous crowding by method: " + ", ".join(f"{lab} {mean[k]:,.0f}" for k, lab, _ in rows),
        css,
        "".join(b),
    )


def route() -> None:
    w, h = 1000, 400
    stops = [
        (110, 130, "Cameras", "Noisy counts, no faces"),
        (370, 130, "Three twins", "Corrected every minute"),
        (630, 130, "Forecast", "5, 10 and 15 minutes"),
        (890, 130, "Decision", "Tries what is allowed"),
        (890, 300, "Safety layer", "Blocks unsafe orders"),
        (500, 300, "Operator", "Approves or rejects"),
        (110, 300, "Station", "Simulated people"),
    ]
    line = "M110 130H890Q950 130 950 190V240Q950 300 890 300H110Q50 300 50 240V190Q50 130 110 130z"
    css = ".s{animation:pulse 14s infinite}@keyframes pulse{0%,7%{fill:#ffc864}14%,100%{fill:#262c57}}"
    b = [
        f'<rect width="{w}" height="{h}" fill="{DUSK}"/><path d="{line}" fill="none" stroke="{BLUE}" stroke-width="13"/>'
    ]
    length = [0, 260, 520, 780, 1060, 1450, 1840]  # rough distance of each stop along the line
    for (x, y, name, note), d in zip(stops, length, strict=True):
        b.append(
            f'<circle class="s" style="animation-delay:{14 * d / 2130 - 0.5:.1f}s" cx="{x}" cy="{y}" r="17" fill="{DUSK}" stroke="{CREAM}" stroke-width="6"/>'
        )
        up = y < 200
        b.append(
            f'<text x="{x}" y="{y - 62 if up else y + 54}" text-anchor="middle" font-size="29" class="k" fill="{CREAM}">{name}</text><text x="{x}" y="{y - 36 if up else y + 79}" text-anchor="middle" font-size="18" class="m" fill="{SOFT}">{note}</text>'
        )
    b.append(
        f'<rect x="-23" y="-9" width="46" height="18" rx="5" fill="{HOT}"><animateMotion dur="14s" repeatCount="indefinite" rotate="auto" path="{line}"/></rect>'
    )
    b.append(
        f'<text x="500" y="222" text-anchor="middle" font-size="21" class="m" fill="{LAMP}">One loop every simulated minute</text>'
    )
    save(
        "how_it_works.svg",
        w,
        h,
        "How it works, as a loop: cameras, three twins, forecast, decision, safety layer, operator, station, and back to the cameras.",
        css,
        "".join(b),
    )


if __name__ == "__main__":
    banner()
    results()
    route()
