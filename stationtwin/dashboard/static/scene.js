// The station as a 3D drawing. World units are roughly metres: x along the tracks, y away from the city, z up.
// People are drawn from zone counts. Where a dot stands inside its zone is only illustrative.
const Scene = (() => {
  const RAMP = [[0, 68, 78, 140], [.5, 92, 84, 150], [1, 133, 88, 146], [2, 186, 92, 124], [3, 226, 94, 92], [4, 255, 98, 66]];
  const css = (c, k = 1) => `rgb(${c.map(v => Math.round(v * k)).join(",")})`;
  const heat = d => { for (let i = 1; i < RAMP.length; i++) if (d < RAMP[i][0]) { const a = RAMP[i - 1], b = RAMP[i], t = (d - a[0]) / (b[0] - a[0]); return [1, 2, 3].map(k => a[k] + (b[k] - a[k]) * t); } return RAMP[5].slice(1); };
  const FOBX = { 1: 66, 2: 156 }, DECK = 10, ROW = { c: 25, _23: 59, _45: 81, _6: 101 };
  const TRACK = { 1: 44, 2: 50, 3: 66.5, 4: 72, 5: 88.5, 6: 94 };
  // zone -> [x0, x1, y0, y1, height at x0, height at x1]
  const Z = { FORE: [64, 176, 0, 13, 0, 0], HOLD: [6, 56, 0, 13, 0, 0], GATE: [104, 136, 13.6, 18, 0, 0], CONC: [16, 224, 18.6, 32, 0, 0], RENT: [168, 214, 108, 115, 0, 0] };
  for (const [p, y0, y1] of [["P1", 33, 42], ["P23", 53.5, 64.5], ["P45", 75.5, 86.5], ["P6", 97, 106]]) { Z[p + "a"] = [4, 119.6, y0, y1, 0, 0]; Z[p + "b"] = [120.4, 236, y0, y1, 0, 0]; }
  for (const k of [1, 2]) {
    const x = FOBX[k];
    for (const r in ROW) { const y = ROW[r], w = r == "c" ? 4 : 3.4; Z[`S${k}${r}`] = [x + 7, x + 25, y - w, y + w, DECK, 0]; Z[`A${k}${r}`] = [x + 25.4, x + 36, y - w - .4, y + w + .4, 0, 0]; }
    Z[`D${k}1`] = [x, x + 7, 21, 62.4, DECK, DECK]; Z[`D${k}2`] = [x, x + 7, 62.4, 84.4, DECK, DECK]; Z[`D${k}3`] = [x, x + 7, 84.4, 104.4, DECK, DECK];
  }
  const NEXT = {}; const link = (a, b) => { (NEXT[a] ??= []).push(b); (NEXT[b] ??= []).push(a); };
  link("FORE", "GATE"); link("FORE", "HOLD"); link("GATE", "CONC"); link("CONC", "P1a"); link("CONC", "P1b"); link("RENT", "P6b");
  for (const k of [1, 2]) { link("CONC", `A${k}c`); for (const r in ROW) link(`A${k}${r}`, `S${k}${r}`); link(`S${k}c`, `D${k}1`); link(`D${k}1`, `S${k}_23`); link(`D${k}1`, `D${k}2`); link(`D${k}2`, `S${k}_45`); link(`D${k}2`, `D${k}3`); link(`D${k}3`, `S${k}_6`); for (const [r, p] of [["_23", "P23"], ["_45", "P45"], ["_6", "P6"]]) { link(`A${k}${r}`, p + "a"); link(`A${k}${r}`, p + "b"); } }

  let cv, g, names, area, W = 0, H = 0, S = 1, ox = 0, oy = 0, dens = {}, people = {}, trains = {}, opt = {}, onPick = () => {}, onHover = () => {}, last = 0, moving = 0, hover = null, asked = false;
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const P = (x, y, z = 0) => [ox + S * (x + .78 * y), oy - S * (.98 * y + 1.05 * z)];
  const path = q => { g.beginPath(); q.forEach((p, i) => i ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1])); g.closePath(); };
  const poly = (q, f) => { path(q); g.fillStyle = f; g.fill(); };
  const top = n => { const [a, b, c, d, h, l] = Z[n]; return [P(a, c, h), P(b, c, l), P(b, d, l), P(a, d, h)]; };
  const spot = (n, u, v) => { const [a, b, c, d, h, l] = Z[n], m = Math.min(.8, (d - c) / 8); return [a + .8 + u * (b - a - 1.6), c + m + v * (d - c - 2 * m), h + (l - h) * u]; };

  function size() {
    const r = cv.getBoundingClientRect(), dpr = Math.min(devicePixelRatio || 1, 2); W = r.width; H = r.height; if (!W) return;
    cv.width = W * dpr; cv.height = H * dpr; g.setTransform(dpr, 0, 0, dpr, 0, 0);
    S = Math.min((W - 40) / 330, (H - 46) / 126); ox = (W - S * 330) / 2; oy = H - Math.max(16, (H - S * 126) / 2.6); ask();
  }
  function people_to(jump) {
    const want = {}, spare = [];
    for (const n in Z) { const i = names.indexOf(n); want[n] = Math.round(dens[n] * area[i]); people[n] ??= []; }
    const place = (p, n) => { p.a = p.a && !jump ? at(p) : null; p.n = n; p.u = Math.random(); p.v = Math.random(); p.t = p.a ? 0 : 1; people[n].push(p); };
    const cut = n => { const l = people[n]; return l.splice(Math.floor(Math.random() * l.length), 1)[0]; };
    if (!jump) for (let round = 0; round < 3; round++) for (const n in Z) for (const m of NEXT[n] || []) while (people[n].length > want[n] && people[m].length < want[m]) { const p = cut(n); p.a = at(p); place(p, m); }
    for (const n in Z) { while (people[n].length > want[n]) spare.push(cut(n)); while (people[n].length < want[n]) { const p = { w: Math.random() * 6.3, s: .7 + Math.random() * .6 }; p.fade = jump ? 1 : 0; place(p, n); } }
    moving = 1;
  }
  const at = p => { const b = spot(p.n, p.u, p.v); if (p.t >= 1 || !p.a) return b; const e = p.t * p.t * (3 - 2 * p.t); return [0, 1, 2].map(i => p.a[i] + (b[i] - p.a[i]) * e); };

  function slab(n, thick = 1.1) {
    const [a, b, c, d, h, l] = Z[n], q = top(n), k = heat(shut(n) ? 0 : dens[n]);
    if (h == l) { poly([q[0], q[1], P(b, c, l - thick), P(a, c, h - thick)], css(k, .62)); poly([q[1], q[2], P(b, d, l - thick), P(b, c, l - thick)], css(k, .74)); }
    else poly([q[0], q[1], P(a, c, 0)], css(k, .5));
    poly(q, css(k));
    if (h != l) { g.strokeStyle = "rgba(31,36,73,.38)"; g.lineWidth = 1; for (let i = 1; i < 12; i++) { const x = a + (b - a) * i / 12, z = h + (l - h) * i / 12, s = P(x, c, z), e = P(x, d, z); g.beginPath(); g.moveTo(...s); g.lineTo(...e); g.stroke(); } }
    if (shut(n)) { g.save(); path(q); g.clip(); g.strokeStyle = "rgba(253,241,218,.5)"; g.lineWidth = 1.5; for (let x = q[0][0] - 200; x < q[2][0] + 60; x += 8) { g.beginPath(); g.moveTo(x, q[0][1] + 60); g.lineTo(x + 260, q[0][1] - 200); g.stroke(); } g.restore(); }
    if ((opt.lost || []).includes(n) || n == opt.sel || n == hover) { path(q); g.strokeStyle = n == opt.sel || n == hover ? "#fdf1da" : "rgba(253,241,218,.65)"; g.setLineDash(n == opt.sel || n == hover ? [] : [4, 4]); g.lineWidth = n == opt.sel ? 2.5 : 1.3; g.stroke(); g.setLineDash([]); }
  }
  const shut = n => opt.closed && new RegExp(`^[ASD]${opt.closed}`).test(n);
  function crowd(n, now) {
    const r = Math.max(1.05, S * .34), l = people[n]; if (!l) return;
    const seen = opt.view == "now" || opt.view == "shadow"; g.fillStyle = seen ? "#fff3dc" : "#bfe3ff";
    for (const p of l) {
      const [x, y, z] = at(p), w = still.matches ? 0 : Math.sin(now / 900 * p.s + p.w) * .28, q = P(x + w, y, z);
      g.globalAlpha = (p.fade ?? 1) * (seen ? .95 : .85); g.fillRect(q[0] - r * .6, q[1] - r * 2.7, r * 1.2, r * 2.7);
    }
    g.globalAlpha = 1;
  }
  function track(y) { const a = P(-6, y), b = P(246, y); g.lineWidth = Math.max(1, S * .3); for (const d of [-.9, .9]) { const s = P(-6, y + d), e = P(246, y + d); g.strokeStyle = "#5a64a3"; g.beginPath(); g.moveTo(...s); g.lineTo(...e); g.stroke(); } }
  function train(p) {
    const t = trains[p]; if (!t || t.x < -258) return; const y = TRACK[p], w = 1.9, h = 4.2; g.globalAlpha = Math.min(1, (t.x + 258) / 40);
    for (let c = 0; c < 11; c++) {
      const a = 14 + c * 19.4 + t.x, b = a + 18.6, col = c == 10 ? [214, 104, 62] : [74, 128, 196]; if (b < -8 || a > 248) continue;
      poly([P(a, y - w, h), P(b, y - w, h), P(b, y + w, h), P(a, y + w, h)], css(col, 1.12)); poly([P(a, y - w), P(b, y - w), P(b, y - w, h), P(a, y - w, h)], css(col, .7)); poly([P(b, y - w), P(b, y + w), P(b, y + w, h), P(b, y - w, h)], css(col, .85));
      if (c < 10) { g.fillStyle = "#ffd98c"; for (let i = 0; i < 7; i++) { const q = P(a + 1.6 + i * 2.4, y - w, 2.9); g.fillRect(q[0], q[1], S * 1.5, S * .95); } }
    }
    g.globalAlpha = 1;
  }
  function pin(n, text, hot, below) {
    const [a, b, c, d, h, l] = Z[n], s = P((a + b) / 2, (c + d) / 2, (h + l) / 2), up = 30; g.font = "600 17px Khand, sans-serif"; const w = g.measureText(text).width + 14;
    g.strokeStyle = hot ? "#ff6242" : "#fdf1da"; g.lineWidth = 2; g.beginPath(); g.moveTo(s[0], s[1]); g.lineTo(s[0], s[1] - up); g.stroke();
    g.fillStyle = hot ? "#ff6242" : "#fdf1da"; g.beginPath(); g.roundRect(s[0] - w / 2, s[1] - up - 21, w, 22, 3); g.fill(); if (hot) { g.strokeStyle = "#fdf1da"; g.lineWidth = 1.5; g.stroke(); }
    g.fillStyle = "#1d1e3d"; g.textAlign = "center"; g.textBaseline = "alphabetic"; g.fillText(text, s[0], s[1] - up - 4.5);
  }
  function word(t, x, y, z = 0, al = "right", size = 15) { const q = P(x, y, z); g.font = `500 ${Math.max(13, Math.min(size, S * 4.6))}px Khand, sans-serif`; g.textAlign = al; g.textBaseline = "middle"; g.fillStyle = "#c3c6e6"; g.fillText(t, q[0], q[1]); }

  function draw(now) {
    asked = false; const dt = Math.min(60, now - last); last = now; g.clearRect(0, 0, W, H); let busy = false;
    for (const n in people) for (const p of people[n]) { if (p.t < 1) { p.t = still.matches ? 1 : Math.min(1, p.t + dt / 620); busy = true; } if ((p.fade ?? 1) < 1) { p.fade = still.matches ? 1 : Math.min(1, p.fade + dt / 400); busy = true; } }
    for (const k in trains) { const t = trains[k], d = t.goal - t.x; if (Math.abs(d) > .3) { t.x += still.matches ? d : d * Math.min(1, dt / 420); busy = true; } else { t.x = t.goal; if (t.goal > 1) t.x = t.goal = -260; } }
    poly([P(-6, -5), P(246, -5), P(246, 118), P(-6, 118)], "#2d3465");
    const row = (list) => { list.forEach(n => slab(n)); list.forEach(n => crowd(n, now)); };
    const stairs = r => { for (const k of [1, 2]) { slab(`A${k}${r}`, .3); crowd(`A${k}${r}`, now); slab(`S${k}${r}`); crowd(`S${k}${r}`, now); } };
    const deck = s => { for (const k of [1, 2]) { const n = `D${k}${s}`, [a, b, c, d] = Z[n]; for (const y of [c + 1]) { poly([P(a + 2.5, y), P(b - 2.5, y), P(b - 2.5, y, DECK), P(a + 2.5, y, DECK)], "#353d75"); } slab(n, 1.4); crowd(n, now); for (const x of [a, b]) { g.strokeStyle = "rgba(195,198,230,.65)"; g.lineWidth = 1.2; g.beginPath(); g.moveTo(...P(x, c, DECK + 2)); g.lineTo(...P(x, d, DECK + 2)); g.stroke(); } } };
    row(["RENT"]); row(["P6a", "P6b"]); stairs("_6"); track(TRACK[6]); train(6); track(TRACK[5]); train(5); deck(3);
    row(["P45a", "P45b"]); stairs("_45"); track(TRACK[4]); train(4); track(TRACK[3]); train(3); deck(2);
    row(["P23a", "P23b"]); stairs("_23"); track(TRACK[2]); train(2); track(TRACK[1]); train(1);
    row(["P1a", "P1b"]); deck(1); row(["CONC"]); for (const k of [1, 2]) { const [a, b, c, d] = Z[`D${k}1`], q = [P(a, c, DECK), P(b, c, DECK), P(b, 32, DECK), P(a, 32, DECK)]; poly(q, css(heat(shut(`D${k}1`) ? 0 : dens[`D${k}1`]))); poly([P(a, c, DECK), P(b, c, DECK), P(b, c, DECK - 1.4), P(a, c, DECK - 1.4)], css(heat(dens[`D${k}1`]), .62)); poly([P(a + 2.5, c), P(b - 2.5, c), P(b - 2.5, c, DECK - 1.4), P(a + 2.5, c, DECK - 1.4)], "#353d75"); crowd(`D${k}1`, now); }
    stairs("c"); row(["GATE"]); row(["HOLD", "FORE"]);
    for (const [t, y] of [["Platform 6", 101], ["Platforms 4, 5", 81], ["Platforms 2, 3", 59], ["Platform 1", 37.5]]) word(t, 238.5, y, 0, "left");
    word("Concourse", 226.5, 25, 0, "left"); word("Holding area", 8, -3.4, 0, "left"); word("Forecourt", 66, -3.4, 0, "left"); word("FOB 1", FOBX[1] + 3.5, 109, DECK + 2, "center", 17); word("FOB 2", FOBX[2] + 3.5, 109, DECK + 2, "center", 17);
    const pins = Object.keys(Z).filter(n => dens[n] >= 2 && !shut(n)).sort((a, b) => Z[b][2] - Z[a][2]);
    for (const n of pins) if (dens[n] >= 4 || !pins.some(m => m != n && dens[m] > dens[n] && m.slice(1) == n.slice(1))) pin(n, dens[n].toFixed(1), dens[n] >= 4);
    if (opt.sel && Z[opt.sel] && !pins.includes(opt.sel)) pin(opt.sel, dens[opt.sel].toFixed(1), false);
    if (busy || !still.matches) ask();
  }
  const ask = () => { if (!asked && !document.hidden && W) { asked = true; requestAnimationFrame(draw); } };
  const inside = (q, x, y) => { let c = false; for (let i = 0, j = 3; i < 4; j = i++) if ((q[i][1] > y) != (q[j][1] > y) && x < (q[j][0] - q[i][0]) * (y - q[i][1]) / (q[j][1] - q[i][1]) + q[i][0]) c = !c; return c; };
  const hit = e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, rank = n => "DSAGHFRCP".indexOf(n[0]); return Object.keys(Z).filter(n => inside(top(n), x, y)).sort((a, b) => rank(a) - rank(b))[0] || null; };
  return {
    heat: d => css(heat(d)),
    init(canvas, layout, pick, over) {
      cv = canvas; g = cv.getContext("2d"); names = layout.names; area = layout.area; for (const n in Z) dens[n] = 0; new ResizeObserver(size).observe(cv); size();
      cv.addEventListener("click", e => pick(hit(e))); cv.addEventListener("mousemove", e => { hover = hit(e); over(hover, e); ask(); }); cv.addEventListener("mouseleave", e => { hover = null; over(null, e); ask(); }); document.addEventListener("visibilitychange", ask); for (const f of ["500 16px Khand", "600 17px Khand"]) document.fonts.load(f).then(ask);
    },
    show(values, options, jump) {
      opt = options; for (const n in Z) dens[n] = shut(n) ? 0 : values[names.indexOf(n)]; people_to(jump);
      const here = new Set((options.trains || []).filter(t => t.here).map(t => t.platform));
      for (const p in TRACK) { const t = trains[p] ??= { x: -260, goal: -260 }; if (here.has(+p)) { if (t.goal != 0) { t.goal = 0; if (jump) t.x = 0; } } else if (t.goal == 0) { t.goal = 290; if (jump) t.x = t.goal = -260; } }
      ask();
    },
    zones: () => Object.keys(Z),
  };
})();
