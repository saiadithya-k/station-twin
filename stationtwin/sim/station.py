"""Station layout as a graph of cells (zones, stairs, decks) joined by portals, plus routing tables."""

import heapq
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from ..config import station_cfg

OUTSIDE, OPEN, STAIRS, DECK, PLATFORM = range(5)
KIND = dict(outside=OUTSIDE, open=OPEN, stairs=STAIRS, deck=DECK, platform=PLATFORM)
# one-way modes: the pair of FOBs works as a loop
TWO_WAY, F1_OUT_F2_IN, F2_OUT_F1_IN = 0, 1, 2


@dataclass(frozen=True)
class Station:
    names: tuple
    labels: tuple
    kind: np.ndarray
    area: np.ndarray
    length: np.ndarray
    fob: np.ndarray  # 0 = not on an FOB, else 1 or 2 (approach, stairs, deck)
    pa: np.ndarray  # portal ends
    pb: np.ndarray
    pw: np.ndarray  # portal width
    pid: np.ndarray  # pid[i, j] = portal index or -1

    def ix(self, name):
        return self.names.index(name)

    @property
    def n(self):
        return len(self.names)

    @property
    def monitored(self):
        return np.where(self.kind != OUTSIDE)[0]


def island_decks(islands):
    """Deck segments that each platform area's stairs open onto."""
    return {p: ((i, i + 1) if i < len(islands) else (i,)) for i, p in enumerate(islands, 1)}


def _platform_label(p):
    return f"platforms {'-'.join(split_faces(p))}" if len(split_faces(p)) > 1 else f"platform {p}"


def split_faces(p):
    return [p] if p in ("1", "6", "8", "10", "12") else [p[: len(p) // 2], p[len(p) // 2 :]]


def _deck_labels(islands):
    short = ["1"] + ["-".join(split_faces(p)) for p in islands]
    return [f"platforms {a} to {b}" for a, b in zip(short, short[1:])]


@lru_cache
def build_station():
    cfg = station_cfg()
    cells = [(k, v["label"], KIND[v["kind"]], v["area"], v["length"], 0) for k, v in cfg["cells"].items()]
    portals = [tuple(p) for p in cfg["portals"]]
    f, isl = cfg["fob"], cfg["islands"]
    for k, side in ((1, "a"), (2, "b")):

        def ap(n, lab):
            cells.append(
                (n, f"FOB {k} landing, {lab}", OPEN, f["approach"]["area"], f["approach"]["length"], k)
            )

        def st(n, lab, t):
            cells.append((n, f"FOB {k} stairs, {lab}", STAIRS, t["area"], t["length"], k))

        ap(f"A{k}c", "concourse")
        st(f"S{k}c", "concourse", f["stair_conc"])
        for d, lab in enumerate(_deck_labels(isl), 1):
            cells.append(
                (f"D{k}{d}", f"FOB {k} deck, {lab}", DECK, f["deck"]["area"], f["deck"]["length"], k)
            )
        wc, wp, wd = f["stair_conc"]["width"], f["stair_plat"]["width"], f["deck"]["width"]
        portals += [
            ("CONC", f"A{k}c", 6),
            (f"A{k}c", f"S{k}c", wc),
            (f"S{k}c", f"D{k}1", wc),
            *[(f"D{k}{d}", f"D{k}{d + 1}", wd) for d in range(1, len(isl))],
        ]
        for p, decks in island_decks(isl).items():
            lab = _platform_label(p)
            ap(f"A{k}_{p}", lab)
            st(f"S{k}_{p}", lab, f["stair_plat"])
            portals += [(f"P{p}{side}", f"A{k}_{p}", 6), (f"A{k}_{p}", f"S{k}_{p}", wp)]
            portals += [(f"S{k}_{p}", f"D{k}{d}", wp) for d in decks]
    names = tuple(c[0] for c in cells)
    n = len(names)
    pid = -np.ones((n, n), np.int64)
    pa: list[int] = []
    pb: list[int] = []
    pw: list[float] = []
    for a, b, w in portals:
        i, j = names.index(a), names.index(b)
        pid[i, j] = pid[j, i] = len(pa)
        pa.append(i)
        pb.append(j)
        pw.append(float(w))
    return Station(
        names,
        tuple(c[1] for c in cells),
        np.array([c[2] for c in cells]),
        np.array([c[3] for c in cells], float),
        np.array([c[4] for c in cells], float),
        np.array([c[5] for c in cells]),
        np.array(pa),
        np.array(pb),
        np.array(pw),
        pid,
    )


def blocked_edges(st, oneway, closed_fob):
    """Directed moves that are not allowed: entry to stairs against a one-way order, or into a closed FOB."""
    out = set()
    decks = {f"_{p}": d for p, d in island_decks(station_cfg()["islands"]).items()}
    for k in (1, 2):
        if closed_fob == k:
            out |= {(st.ix(f"A{k}{s}"), st.ix(f"S{k}{s}")) for s in ["c", *decks]}
            out |= {
                (int(a), int(b))
                for x, y in zip(st.pa, st.pb)
                for a, b in ((x, y), (y, x))
                if st.fob[b] == k and st.fob[a] != k
            }
        elif oneway != TWO_WAY:
            outbound = (oneway == F1_OUT_F2_IN) == (k == 1)
            if outbound:  # up from the concourse, down to the platforms
                out.add((st.ix(f"D{k}1"), st.ix(f"S{k}c")))
                out |= {(st.ix(f"A{k}{s}"), st.ix(f"S{k}{s}")) for s in decks}
            else:  # up from the platforms, down to the concourse
                out.add((st.ix(f"A{k}c"), st.ix(f"S{k}c")))
                out |= {(st.ix(f"D{k}{d}"), st.ix(f"S{k}{s}")) for s, ds in decks.items() for d in ds}
    return out


@lru_cache(maxsize=64)
def routing_table(oneway=TWO_WAY, closed_fob=0):
    """nxt[variant, destination, cell] -> next cell. variant 0 prefers FOB 1, variant 1 prefers FOB 2.
    -1 means unreachable."""
    st = build_station()
    blocked = blocked_edges(st, oneway, closed_fob)
    speed = np.where(st.kind == STAIRS, 0.6, 1.2)
    out = -np.ones((2, st.n, st.n), np.int64)
    rev: list[list[int]] = [[] for _ in range(st.n)]
    for a, b in zip(st.pa, st.pb):
        for i, j in ((int(a), int(b)), (int(b), int(a))):
            if (i, j) not in blocked:
                rev[j].append(i)
    for v in (0, 1):
        avoid = 2 - v  # the other FOB's number
        cost_in = st.length / speed + np.where(st.fob == avoid, 1e4, 0)
        for dest in range(st.n):
            dist = np.full(st.n, np.inf)
            dist[dest] = 0
            pq = [(0.0, dest)]
            while pq:
                d, c = heapq.heappop(pq)
                if d > dist[c]:
                    continue
                if c != dest and st.kind[c] == OUTSIDE:
                    continue  # never route through the city
                for i in rev[c]:
                    nd = d + cost_in[c]
                    if nd < dist[i] - 1e-9:
                        dist[i] = nd
                        out[v, dest, i] = c
                        heapq.heappush(pq, (nd, i))
    return out
