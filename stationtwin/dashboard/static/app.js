const $ = s => document.querySelector(s), NS = "http://www.w3.org/2000/svg";
let L, S, view = "now", sel = "A1c", timer = null, busy = false;
const RAMP = [[0, "#eef1f4"], [.5, "#f6ddd3"], [1, "#efb9a6"], [2, "#e08d78"], [3, "#c65650"], [4, "#8f1b22"]];
const colour = d => { let c = RAMP[0][1]; for (const [t, k] of RAMP) if (d >= t) c = k; return c; };
const inkOn = d => d >= 3 ? "#fff" : "#15233b";
const clock = m => `${String(17 + Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const el = (n, a = {}, t) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };

// plan of the station: name -> [x, y, w, h]
const G = { FORE: [330, 505, 340, 46], HOLD: [120, 505, 190, 46], GATE: [430, 452, 140, 40], CONC: [120, 396, 760, 44], RENT: [800, 8, 170, 34] };
const PY = { P1: 338, P23: 238, P45: 138, P6: 56 };
for (const p in PY) { G[p + "a"] = [30, PY[p], 465, p == "P1" ? 40 : 34]; G[p + "b"] = [505, PY[p], 465, p == "P1" ? 40 : 34]; }
for (const [k, x] of [[1, 215], [2, 705]]) {
  G[`D${k}1`] = [x + 34, 276, 34, 58]; G[`D${k}2`] = [x + 34, 176, 34, 58]; G[`D${k}3`] = [x + 34, 94, 34, 40];
  G[`S${k}c`] = [x + 72, 338, 52, 40]; G[`A${k}c`] = [x + 72, 380, 52, 34];
  for (const [p, y] of [["_23", 238], ["_45", 138], ["_6", 56]]) { G[`S${k}${p}`] = [x + 72, y, 44, 34]; G[`A${k}${p}`] = [x + 118, y, 44, 34]; }
}
const ORDER = n => /^(P|CONC|FORE|HOLD|GATE|RENT)/.test(n) ? 0 : 1;

async function api(p, body) {
  const r = await fetch("/api/" + p, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Error(typeof d.detail == "string" ? d.detail : "The server did not accept that. Check the scenario and evening number."); }
  return r.json();
}
function say(text) { const m = $("#message"); m.hidden = !text; m.textContent = text || ""; }
async function run(f) {
  if (busy) return; busy = true;
  try { await f(); say(""); }
  catch (e) { stop(); say(e instanceof TypeError ? "The dashboard cannot reach its server. If you run it yourself, start it again with: python -m stationtwin.dashboard" : e.message); }
  finally { busy = false; }
}

function drawMap() {
  const m = $("#map"); m.innerHTML = "";
  for (const [y, a] of [[228, 1], [274, 1], [128, 1], [174, 1], [48, 1], [334, 1]]) { m.append(el("line", { x1: 10, x2: 990, y1: y, y2: y, stroke: "#b9c3ce", "stroke-width": 3 })); }
  const i = n => L.names.indexOf(n);
  for (const n of Object.keys(G).sort((a, b) => ORDER(a) - ORDER(b))) {
    const [x, y, w, h] = G[n], g = el("g"), r = el("rect", { x, y, width: w, height: h, class: "cell", tabindex: 0, "data-n": n }); g.append(r);
    const wide = /^(P|CONC|FORE|HOLD|GATE|RENT)/.test(n);
    if (wide) g.append(el("text", { x: x + 8, y: y + h / 2 + 5, class: "maplab", "data-lab": n }, n[0] == "P" ? (n.endsWith("a") ? L.labels[i(n)].replace(" west", "") : "") : L.labels[i(n)]));
    g.append(el("text", { x: wide ? x + w - 24 : x + w / 2, y: y + h / 2 + 1, class: "mapval", "data-v": n }));
    r.addEventListener("click", () => { sel = n; render(); }); r.addEventListener("keydown", e => { if (e.key == "Enter" || e.key == " ") { e.preventDefault(); sel = n; render(); } });
    r.addEventListener("mousemove", e => tip(e, () => { const k = i(n); return `<b>${esc(L.labels[k])}</b><br>Now ${S.now[k].toFixed(1)}, in 10 min ${S.forecast.median[1][k].toFixed(1)} (${S.forecast.lower[1][k].toFixed(1)} to ${S.forecast.upper[1][k].toFixed(1)}) people/m²<br>About ${Math.round(S.now[k] * L.area[k])} people on ${L.area[k]} m²`; }));
    r.addEventListener("mouseleave", hide); m.append(g);
  }
  for (const [k, x] of [[1, 215], [2, 705]]) m.append(el("text", { x: x + 26, y: 310, class: "maplab", "text-anchor": "end" }, "FOB " + k));
  $("#key").innerHTML = RAMP.map(([t, c], j) => `<span style="background:${c};color:${inkOn(t)}">${j == 0 ? "0" : t}${j == RAMP.length - 1 ? "+ danger" : ""}</span>`).join("");
}
function tip(e, f) { const t = $("#tip"); t.innerHTML = f(); t.style.display = "block"; t.style.left = Math.min(e.clientX + 14, innerWidth - 290) + "px"; t.style.top = Math.min(e.clientY + 14, innerHeight - 90) + "px"; }
const hide = () => $("#tip").style.display = "none";

function chart(svg, xs, lines, band, now) {
  svg.innerHTML = ""; const W = 480, H = 190, l = 30, r = 12, t = 12, b = 24, x0 = xs[0], x1 = xs[xs.length - 1] || x0 + 1, X = v => l + (v - x0) / (x1 - x0 || 1) * (W - l - r), Y = v => H - b - Math.min(v, 7) / 7 * (H - t - b);
  for (const g of [0, 2, 4, 6]) { svg.append(el("line", { x1: l, x2: W - r, y1: Y(g), y2: Y(g), stroke: g == 4 ? "#9d1c1f" : "#e3e8ed", "stroke-width": g == 4 ? 1.5 : 1 })); svg.append(el("text", { x: l - 6, y: Y(g) + 4, "text-anchor": "end", "font-size": 12, fill: "#566379" }, g)); }
  svg.append(el("text", { x: l + 4, y: Y(4) - 5, "font-size": 12, fill: "#566379" }, "Danger limit"));
  const step = x1 - x0 > 40 ? 15 : 10; for (let m = Math.ceil(x0 / step) * step; m <= x1; m += step) svg.append(el("text", { x: X(m), y: H - 7, "text-anchor": "middle", "font-size": 12, fill: "#566379" }, clock(m)));
  if (band) svg.append(el("path", { d: "M" + band.map(p => `${X(p[0])},${Y(p[2])}`).join("L") + "L" + band.slice().reverse().map(p => `${X(p[0])},${Y(p[1])}`).join("L") + "Z", fill: "#1f4e8c", opacity: .18 }));
  for (const s of lines) svg.append(el("path", { d: "M" + s.p.map(p => `${X(p[0])},${Y(p[1])}`).join("L"), fill: "none", stroke: s.c, "stroke-width": 2, "stroke-dasharray": s.d || "" }));
  if (now != null) svg.append(el("line", { x1: X(now), x2: X(now), y1: t, y2: H - b, stroke: "#15233b", "stroke-dasharray": "2 3" }));
  svg.onmousemove = e => { const q = svg.getBoundingClientRect(), m = Math.round(x0 + ((e.clientX - q.left) / q.width * W - l) / (W - l - r) * (x1 - x0)); const out = lines.map(s => { const p = s.p.find(a => a[0] == m); return p ? `${s.n}: ${p[1].toFixed(1)}` : null; }).filter(Boolean); if (out.length) tip(e, () => `<b>${clock(m)}</b><br>${out.join("<br>")}`); else hide(); };
  svg.onmouseleave = hide;
}

function render() {
  const k = L.names.indexOf(sel), arr = view == "now" ? S.now : view == "shadow" ? S.shadow : S.forecast.median[+view];
  $("#clock").textContent = clock(S.minute); $("#scname").textContent = S.scenario_label;
  document.querySelectorAll("[data-n]").forEach(r => { const n = r.dataset.n, d = arr[L.names.indexOf(n)]; r.setAttribute("fill", S.closed_fob && n.match(/^[ASD](\d)/)?.[1] == S.closed_fob ? "#c4ccd5" : colour(d)); r.classList.toggle("sel", n == sel); r.classList.toggle("over", d >= 4); r.classList.toggle("lost", view == "now" && S.missing_cells.includes(n)); r.setAttribute("aria-label", `${L.labels[L.names.indexOf(n)]}, ${d.toFixed(1)} people per square metre`); });
  document.querySelectorAll("[data-v]").forEach(t => { const d = arr[L.names.indexOf(t.dataset.v)]; t.textContent = d >= .05 ? d.toFixed(1) : ""; t.setAttribute("fill", inkOn(d)); });
  document.querySelectorAll("[data-lab]").forEach(t => t.setAttribute("fill", inkOn(arr[L.names.indexOf(t.dataset.lab)])));
  $("#zname").textContent = L.labels[k];
  const h = S.series.slice(-30).map(s => [s.minute, s.est[k]]), last = h[h.length - 1] || [S.minute, 0];
  const f = [last, ...S.forecast.horizons.map((m, j) => [S.minute + m, S.forecast.median[j][k]])];
  chart($("#zone"), [h[0][0], S.minute + 15], [{ n: "Estimate", p: h, c: "#1f4e8c" }, { n: "Forecast", p: f, c: "#1f4e8c", d: "5 4" }], [[last[0], last[1], last[1]], ...S.forecast.horizons.map((m, j) => [S.minute + m, S.forecast.lower[j][k], S.forecast.upper[j][k]])], S.minute);
  chart($("#versus"), [S.series[0].minute, S.minute], [{ n: "If nobody had acted", p: S.series.map(s => [s.minute, s.shadow_max]), c: "#a15c00", d: "6 4" }, { n: "With your decisions", p: S.series.map(s => [s.minute, s.with_max]), c: "#1f4e8c" }]);
  rec(); lists();
  const fh = S.forecast_health; $("#healthline").textContent = fh.state == "collecting" ? "Forecast check: collecting data." : `Forecast check: ${pct(fh.inside_band)} of ${fh.checked} recent forecasts held (target 80%)${fh.state == "poor" ? ". Treat forecasts with care." : "."}`;
}
function rec() {
  const r = $("#rec"), p = S.pending; r.classList.toggle("idle", !p);
  if (!p) { r.innerHTML = `<h2>${S.done ? "The evening is over" : "No action needed now"}</h2><p>${S.done ? "Start again to try other decisions on the same evening." : S.platform_change ? `Train ${S.platform_change.train} will change platform. Passengers hear about it in ${S.platform_change.announced_in} min.` : "No zone needs it, or the twins found nothing better than leaving things as they are."}</p>${S.blind ? "<p class='no'>Sensors or forecast are unreliable, so only gentle actions are allowed.</p>" : ""}`; return; }
  const x = p.explanation;
  r.innerHTML = `<h2>${esc(p.label)}</h2><p>${esc(x.text)}</p><table><tr><th>Option, next 15 minutes</th><th class="n">Harm score</th></tr>${p.options.map(o => `<tr class="${o.action == p.action ? "pick" : ""}"><td>${esc(o.label)}</td><td class="n">${o.harm}</td></tr>`).join("")}</table>
  <div class="btns"><button class="primary" id="ok">Approve</button><button id="no">Reject</button></div><div class="src">${x.sources.map(s => `${s.id}: <a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.source)}</a>`).join("<br>")}<br>Harm score adds crowding above the limits, missed trains, waiting and disruption. Lower is better.</div>`;
  $("#ok").onclick = () => run(async () => { S = (await api("approve", { action: p.action })).state; render(); });
  $("#no").onclick = () => run(async () => { S = await api("reject", {}); render(); });
}
function lists() {
  $("#alerts").innerHTML = S.alerts.length ? S.alerts.map(a => `<li class="${a.level}" data-c="${a.cell}"><b>${esc(a.zone)}</b>${a.level == "danger" ? `Above the danger limit now: ${a.now} people/m²` : a.level == "forecast" ? `Could pass the danger limit within ${a.minutes} min (up to ${a.high}, now ${a.now})` : `Getting crowded: ${a.now} now, up to ${a.high}`}</li>`).join("") : "<li class='watch'>No zone is near its limit.</li>";
  document.querySelectorAll("#alerts [data-c]").forEach(e => e.onclick = () => { sel = e.dataset.c; render(); });
  const w = S.with_actions, o = S.without_actions, row = (n, a) => `<tr><td>${n}</td><td class="n">${w[a].toLocaleString()}</td><td class="n">${o[a].toLocaleString()}</td></tr>`;
  $("#score").innerHTML = `<tr><th></th><th class="n">With your decisions</th><th class="n">If nobody had acted</th></tr>` + row("People exposed above the limit", "exposed") + row("Person-minutes above the limit", "danger_person_min") + row("Minutes with a zone above the limit", "minutes_over") + row("Missed trains", "missed");
  $("#trains").innerHTML = "<tr><th>Train</th><th>Platform</th><th>Departs</th><th class='n'>Passengers</th></tr>" + S.trains.map(t => `<tr><td>${t.id}${t.here ? ", in platform" : ""}</td><td>${t.platform}${t.moving_to ? `, moving to ${t.moving_to}` : ""}</td><td>${clock(t.departs)}${t.late ? ` (${t.late} min late)` : ""}</td><td class="n">${t.load}</td></tr>`).join("");
  $("#log").innerHTML = S.log.length ? S.log.map(x => `<li>${clock(x.minute)} ${esc(x.label)}<small>${esc(x.who)}${x.detail ? ": " + esc(x.detail) : ""}</small></li>`).join("") : "<li>No decisions yet.</li>";
  const wi = $("#wi"), v = wi.value; wi.innerHTML = L.actions.map(a => `<option value="${a.id}">${esc(a.label)}${S.allowed[a.id] ? "" : " (not allowed now)"}</option>`).join(""); if (v) wi.value = v;
}
// ---- guided tour: replays four recorded moments, then hands over to the live evening
let story = null, beat = -1, live = null, clockId = null, left = 0; const SECONDS = 22;
const pct = v => `${Math.round(v * 100)}%`, num = v => Math.round(v).toLocaleString("en-IN");
function caption(b) {
  const s = b.state, a = story.averages, o = s.without_actions, w = s.with_actions;
  if (b.key == "problem") return ["1. The problem", `It is ${b.clock} and nobody has acted. ${b.zone} holds ${b.density} people per m², above the danger limit of 4. ${o.exposed.toLocaleString("en-IN")} people have already stood in a zone that full tonight.`];
  if (b.key == "prediction") return ["2. The prediction", `Back to ${b.clock}, ${b.before} minutes earlier. The system sees only camera counts with real-world error rates. The map shows its forecast for 15 minutes ahead. The chart below shows the range it expects for ${b.zone.startsWith("FOB") ? b.zone : b.zone.toLowerCase()}.`];
  if (b.key == "decision") return ["3. The decision", `At ${b.clock} it recommends: ${s.pending.label.charAt(0).toLowerCase() + s.pending.label.slice(1)}. It tried the options on three twins of the station, and a safety layer checked them. The operator decides.`];
  return ["4. The result", `Same evening, recommendations approved: ${num(w.exposed)} people exposed instead of ${num(o.exposed)}. This evening was picked because the effect is clear.` + (a ? ` Over ${a.no_action.evenings} unseen simulated evenings, dangerous crowding fell by ${pct(a.no_action.reduction)} against doing nothing (95% interval ${pct(a.no_action.low)} to ${pct(a.no_action.high)}).` : "")];
}
function showBeat(i) {
  if (i >= story.beats.length) return endTour();
  beat = Math.max(0, i); const b = story.beats[beat]; left = SECONDS; S = b.state; sel = b.focus; view = b.view;
  document.querySelectorAll("[data-view]").forEach(x => x.classList.toggle("on", x.dataset.view == view));
  const [h, t] = caption(b); $("#guidehead").textContent = h; $("#guidetext").textContent = t; $("#next").textContent = beat == story.beats.length - 1 ? "Try it yourself" : "Next"; $("#back").disabled = beat == 0;
  document.body.classList.add("touring"); render(); document.querySelectorAll("#rec button").forEach(x => x.disabled = true); bar();
}
const bar = () => $("#bar").style.width = `${100 * (beat + 1 - left / SECONDS) / story.beats.length}%`;
function runClock(on) { clearInterval(clockId); clockId = on ? setInterval(() => { left -= .25; bar(); if (left <= 0) beat == story.beats.length - 1 ? runClock(false) : showBeat(beat + 1); }, 250) : null; $("#hold").textContent = on ? "Pause" : "Resume"; }
function nav(tour) { for (const k of ["back", "hold", "next"]) $("#" + k).style.display = tour ? "" : "none"; $("#tour").style.display = tour ? "none" : ""; }
const startTour = () => run(async () => { stop(); story = story || await api("story"); live = S; nav(true); showBeat(0); runClock(true); });
function endTour() {
  runClock(false); beat = -1; S = live; view = "now"; sel = "A1c"; document.body.classList.remove("touring"); nav(false); $("#bar").style.width = 0; $("#tour").textContent = "Watch the tour again";
  $("#guidehead").textContent = "Your turn"; $("#guidetext").textContent = "Press Play. The evening stops when there is a recommendation, and you approve or reject it. The lower right chart compares your evening with one where nobody acts.";
  document.querySelectorAll("[data-view]").forEach(x => x.classList.toggle("on", x.dataset.view == view)); render();
}
function welcome() { nav(false); $("#guidehead").textContent = "Can a forecast keep a station from getting dangerously crowded?"; $("#guidetext").textContent = "This is a simulated railway junction on a festival evening. Watch the tour, or press Play and run the station yourself."; }
$("#tour").onclick = startTour; $("#next").onclick = () => showBeat(beat + 1); $("#back").onclick = () => showBeat(beat - 1); $("#hold").onclick = () => runClock(!clockId);
function stop() { clearInterval(timer); timer = null; $("#play").textContent = "Play"; }
async function tick(n = 1) { await run(async () => { S = await api("step", { minutes: n, auto: $("#auto").checked }); render(); if (S.done) stop(); if (S.pending && !$("#auto").checked) stop(); }); }
$("#play").onclick = () => { if (timer) return stop(); $("#play").textContent = "Pause"; tick(); timer = setInterval(tick, 700); };
$("#step1").onclick = () => tick(1); $("#step5").onclick = () => tick(5);
const start = (sc, seed) => run(async () => { stop(); S = await api("start", { scenario: sc, seed }); $("#scenario").value = sc; $("#seed").value = seed; $("#wiout").innerHTML = ""; render(); });
$("#restart").onclick = () => start($("#scenario").value, +$("#seed").value);
$("#scenario").onchange = () => start($("#scenario").value, +$("#seed").value);
$("#closeguide").onclick = () => { if (beat >= 0) endTour(); $("#guide").hidden = true; };
document.querySelectorAll("[data-view]").forEach(b => b.onclick = () => { view = b.dataset.view; document.querySelectorAll("[data-view]").forEach(x => x.classList.toggle("on", x == b)); render(); });
$("#wigo").onclick = () => run(async () => {
  const r = await api("whatif", { action: $("#wi").value }), d = r.with, n = r.without;
  $("#wiout").innerHTML = `<table><tr><th></th><th class="n">With it</th><th class="n">Without</th></tr><tr><td>Highest density (range over twins)</td><td class="n">${d.peak} (${d.low} to ${d.high})</td><td class="n">${n.peak} (${n.low} to ${n.high})</td></tr><tr><td>Where</td><td class="n">${esc(d.zone)}</td><td class="n">${esc(n.zone)}</td></tr><tr><td>Person-minutes above the limit</td><td class="n">${d.danger_person_min}</td><td class="n">${n.danger_person_min}</td></tr></table>` +
    (r.allowed ? `<p><button id="wiok">Do it now</button></p>` : `<p class="no">The safety layer does not allow this now: ${esc(r.reason)}.</p>`);
  const a = $("#wi").value; if (r.allowed) $("#wiok").onclick = () => run(async () => { S = (await api("approve", { action: a })).state; $("#wiout").innerHTML = ""; render(); });
});
(async () => { L = await api("layout"); S = await api("state"); $("#scenario").innerHTML = Object.entries(L.scenarios).map(([k, v]) => `<option value="${k}">${esc(v)}</option>`).join(""); $("#scenario").value = S.scenario; $("#seed").value = S.seed; $("#models").textContent = `Forecast model: ${L.forecaster.replaceAll("_", " ")}. Explanations: ${L.explainer}.`; drawMap(); welcome(); render(); })();
