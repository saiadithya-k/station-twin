const $ = s => document.querySelector(s), NS = "http://www.w3.org/2000/svg";
let L, S, view = "now", sel = null, timer = null, busy = false, hist = {}, panel = null, shown = null;
const clock = m => `${String(17 + Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const el = (n, a = {}, t) => { const e = document.createElementNS(NS, n); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };
const pct = v => `${Math.round(v * 100)}%`, num = v => Math.round(v).toLocaleString("en-IN"), idx = n => L.names.indexOf(n);

async function api(p, body) {
  const r = await fetch("/api/" + p, body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  if (!r.ok) { const d = await r.json().catch(() => ({})); throw Error(typeof d.detail == "string" ? d.detail : "The server did not accept that. Check the scenario and evening number."); }
  return r.json();
}
function say(text) { const m = $("#message"); m.hidden = !text; m.textContent = text || ""; }
async function run(f) {
  if (busy || !S) return; busy = true;
  try { await f(); say(""); }
  catch (e) { stop(); say(e instanceof TypeError ? "The dashboard cannot reach its server. If you run it yourself, start it again." : e.message); }
  finally { busy = false; }
}
function tip(e, html) { const t = $("#tip"); if (!html) { t.style.display = "none"; return; } t.innerHTML = html; t.style.display = "block"; t.style.left = Math.min(e.clientX + 16, innerWidth - 300) + "px"; t.style.top = Math.min(e.clientY + 16, innerHeight - 110) + "px"; }

// ---- drawing the current state
const values = () => view == "now" ? S.now : view == "shadow" ? S.shadow : S.forecast.median[+view];
function render(jump = false) {
  for (const s of S.series) hist[s.minute] = s;
  $("#clock").textContent = clock(S.minute); $("#scname").textContent = S.scenario_label;
  const k = `${S.scenario}|${S.seed}|${view}`; Scene.show(values(), { view, sel, closed: S.closed_fob, lost: view == "now" ? S.missing_cells : [], trains: S.trains }, jump || k != shown); shown = k;
  const w = S.with_actions.exposed, o = S.without_actions.exposed;
  $("#score").innerHTML = `<b>${num(w)}</b> ${w == 1 ? "person" : "people"} in dangerous crowding so far. <span class="other">${num(o)} if nobody had acted.</span>`;
  const a = view == "now" || view == "shadow" ? 0 : +view + 1; $("#ahead").value = a; $("#ahead").disabled = view == "shadow"; $("#aheadout").textContent = a ? `+${S.forecast.horizons[a - 1]} min` : "Now"; $("#ahead").setAttribute("aria-valuetext", $("#aheadout").textContent); $("#ghost").checked = view == "shadow";
  timeline(); inspect(); rec(); if (panel) fill(panel);
}
function timeline() {
  const svg = $("#time"), W = svg.clientWidth || 900, H = 92, l = 26, r = 8, t = 8, b = 20, x0 = 30, x1 = 255; svg.setAttribute("viewBox", `0 0 ${W} ${H}`); svg.innerHTML = "";
  const X = m => l + (m - x0) / (x1 - x0) * (W - l - r), Y = v => H - b - Math.min(v, 7) / 7 * (H - t - b);
  const pts = Object.values(hist).filter(s => s.minute >= x0 && s.minute <= S.minute).sort((a, c) => a.minute - c.minute), segs = f => { let d = "", p = -9; for (const s of pts) { d += (s.minute - p > 1 ? "M" : "L") + X(s.minute).toFixed(1) + "," + Y(f(s)).toFixed(1); p = s.minute; } return d; };
  let over = ""; for (let i = 0; i < pts.length; i++) if (pts[i].shadow_max > 4) { let j = i; while (pts[j + 1]?.shadow_max > 4 && pts[j + 1].minute == pts[j].minute + 1) j++; over += `M${X(pts[i].minute)},${Y(4)}` + pts.slice(i, j + 1).map(s => `L${X(s.minute)},${Y(s.shadow_max)}`).join("") + `L${X(pts[j].minute)},${Y(4)}Z`; i = j; }
  svg.append(el("path", { d: over, fill: "#ff6242", opacity: .5 }));
  svg.append(el("line", { x1: l, x2: W - r, y1: Y(4), y2: Y(4), stroke: "#ff6242", "stroke-width": 1.5 })); svg.append(el("line", { x1: l, x2: W - r, y1: Y(0), y2: Y(0), stroke: "#6570b3" }));
  svg.append(el("text", { x: l - 7, y: Y(4) + 5, "text-anchor": "end", fill: "#fdf1da", "font-size": 14 }, 4)); svg.append(el("text", { x: l - 7, y: Y(0) + 4, "text-anchor": "end", fill: "#c3c6e6", "font-size": 14 }, 0));
  svg.append(el("text", { x: W - r, y: Y(4) - 6, "text-anchor": "end", fill: "#c3c6e6", "font-size": 14 }, "Danger limit, 4 people per m²"));
  for (let m = 30; m <= 240; m += W < 560 ? 60 : 30) svg.append(el("text", { x: X(m), y: H - 4, "text-anchor": m == 30 ? "start" : "middle", fill: "#c3c6e6", "font-size": 14 }, clock(m)));
  svg.append(el("path", { d: segs(s => s.shadow_max), fill: "none", stroke: "#ff9a7d", "stroke-width": 1.8, "stroke-dasharray": "5 4" })); svg.append(el("path", { d: segs(s => s.with_max), fill: "none", stroke: "#fdf1da", "stroke-width": 2.4 }));
  if (!S.done && pts.length) {
    const z = Scene.zones().map(idx), mx = q => Math.max(...z.map(i => q[i])), n = pts[pts.length - 1].with_max, h = S.forecast.horizons, up = h.map((m, j) => [S.minute + m, mx(S.forecast.upper[j])]), lo = h.map((m, j) => [S.minute + m, mx(S.forecast.lower[j])]), P = q => `${X(q[0]).toFixed(1)},${Y(q[1]).toFixed(1)}`;
    svg.append(el("path", { d: `M${P([S.minute, n])}L${up.map(P).join("L")}L${lo.reverse().map(P).join("L")}Z`, fill: "#bfe3ff", opacity: .4 }));
    svg.append(el("path", { d: `M${P([S.minute, n])}L${h.map((m, j) => P([S.minute + m, mx(S.forecast.median[j])])).join("L")}`, fill: "none", stroke: "#bfe3ff", "stroke-width": 2 }));
  }
  const at = S.minute + (view == "now" || view == "shadow" ? 0 : S.forecast.horizons[+view]); svg.append(el("line", { x1: X(at), x2: X(at), y1: 2, y2: H - b, stroke: "#ffc864", "stroke-width": 2 }));
  svg.onmousemove = e => { const q = svg.getBoundingClientRect(), m = Math.round(x0 + (e.clientX - q.left - l) / (W - l - r) * (x1 - x0)), s = m <= S.minute && hist[m]; tip(e, s && `<b>${clock(m)}</b>, most crowded zone<br>With your decisions ${s.with_max.toFixed(1)}<br>If nobody had acted ${s.shadow_max.toFixed(1)}`); }; svg.onmouseleave = () => tip();
}
function inspect() {
  $("#inspect").hidden = !sel; if (!sel) return; const k = idx(sel), svg = $("#zone"), h = S.series.slice(-30).map(s => [s.minute, s.est[k]]), z = h[h.length - 1] || [S.minute, 0], f = S.forecast; svg.innerHTML = "";
  $("#zname").textContent = L.labels[k]; $("#znow").textContent = `About ${num(S.now[k] * L.area[k])} people now. In 15 minutes: ${f.median[2][k].toFixed(1)} per m² (${f.lower[2][k].toFixed(1)} to ${f.upper[2][k].toFixed(1)}).`;
  const x0 = S.minute - 30, X = m => 22 + (m - x0) / 45 * 312, Y = v => 108 - Math.min(v, 7.5) / 7.5 * 100, P = q => `${X(q[0]).toFixed(1)},${Y(q[1]).toFixed(1)}`, F = a => f.horizons.map((m, j) => [S.minute + m, a[j][k]]);
  svg.append(el("path", { d: `M${P(z)}L${F(f.upper).map(P).join("L")}L${F(f.lower).reverse().map(P).join("L")}Z`, fill: "#8fa3dd", opacity: .55 }));
  for (const v of [0, 4]) { svg.append(el("line", { x1: 22, x2: 334, y1: Y(v), y2: Y(v), stroke: v ? "#c63a1f" : "#8f8ba3" })); svg.append(el("text", { x: 14, y: Y(v) + 5, "text-anchor": "middle", "font-size": 13, fill: "#23264a" }, v)); }
  svg.append(el("text", { x: 26, y: Y(4) - 5, "font-size": 13, fill: "#a62310" }, "Danger limit"));
  svg.append(el("path", { d: `M${h.map(P).join("L")}`, fill: "none", stroke: "#23264a", "stroke-width": 2.2 })); svg.append(el("path", { d: `M${[z, ...F(f.median)].map(P).join("L")}`, fill: "none", stroke: "#2f3a86", "stroke-width": 2.2, "stroke-dasharray": "5 4" }));
  for (const m of [S.minute - 30, S.minute, S.minute + 15]) svg.append(el("text", { x: X(m), y: 126, "text-anchor": m < S.minute ? "start" : m > S.minute ? "end" : "middle", "font-size": 13, fill: "#5b5c78" }, clock(m)));
}
let recKey = null;
function rec() {
  const r = $("#rec"), p = S.pending; r.classList.toggle("on", !!p); r.hidden = !!panel; const key = p ? `${S.minute}|${p.action}|${beat}` : null; if (p && key == recKey) return; recKey = key;
  if (!p) { r.innerHTML = `<p>${S.done ? "The evening is over. Choose another, or start this one again." : S.platform_change ? `Train ${esc(S.platform_change.train)} will change platform. Passengers hear in ${S.platform_change.announced_in} min.` : "No action needed now."}</p>${S.blind ? "<p>Sensors or forecast are unreliable, so only gentle actions are allowed.</p>" : ""}`; return; }
  const x = p.explanation, s = x.text.split(/(?<=\.)\s+(?=[A-Z])/);
  r.innerHTML = `<h2>${esc(p.label)}</h2><p>${esc(s.slice(0, 2).join(" "))}</p><div class="btns"><button class="solid" id="ok">Approve</button><button id="no">Reject</button></div>
  <details><summary>Why this one?</summary><p>${esc(s.slice(2).join(" "))}</p><table><tr><th>Option, next 15 minutes</th><th class="n">Harm score</th></tr>${p.options.map(o => `<tr class="${o.action == p.action ? "pick" : ""}"><td>${esc(o.label)}</td><td class="n">${num(o.harm)}</td></tr>`).join("")}</table><p class="src">Harm adds up crowding, missed trains, waiting and disruption. Lower is better.<br>${x.sources.map(q => `${esc(q.id)}: <a href="${esc(q.url)}" target="_blank" rel="noopener">${esc(q.source)}</a>`).join("<br>")}</p></details>`;
  $("#ok").onclick = () => run(async () => { S = (await api("approve", { action: p.action })).state; render(); });
  $("#no").onclick = () => run(async () => { S = await api("reject", {}); render(); });
}

// ---- panels, one at a time
const PANELS = {
  evening: () => `<h2>Choose evening</h2><label>What goes wrong<select id="scenario">${Object.entries(L.scenarios).map(([k, v]) => `<option value="${k}"${k == S.scenario ? " selected" : ""}>${esc(v)}</option>`).join("")}</select></label><label>Evening number<input id="seed" type="number" min="0" max="999999" value="${S.seed}"></label><button id="restart" class="solid">Start this evening</button><p class="src">The same number always gives the same passengers and trains.</p>`,
  trains: () => `<h2>Trains</h2><table><tr><th>Train</th><th>Platform</th><th>Departs</th><th class="n">Passengers</th></tr>${S.trains.map(t => `<tr><td>${t.id}${t.here ? ", at platform" : ""}</td><td>${t.platform}${t.moving_to ? `, moving to ${t.moving_to}` : ""}</td><td>${clock(t.departs)}${t.late ? `, ${t.late} min late` : ""}</td><td class="n">${num(t.load)}</td></tr>`).join("")}</table>`,
  zones: () => { const v = values(); return `<h2>Zones</h2><p class="src">People per m², most crowded first. Danger starts at 4.</p><table><tr><th>Zone</th><th class="n">${view == "now" ? "Now" : view == "shadow" ? "Unmanaged" : $("#aheadout").textContent}</th><th class="n">+15 min</th></tr>${Scene.zones().map(n => [n, idx(n)]).sort((a, b) => v[b[1]] - v[a[1]]).map(([n, i]) => `<tr class="${v[i] >= 4 ? "dangerrow" : ""}"><td><button data-zone="${n}">${esc(L.labels[i])}</button></td><td class="n">${v[i].toFixed(1)}</td><td class="n">${S.forecast.median[2][i].toFixed(1)}</td></tr>`).join("")}</table>`; },
  whatif: () => `<h2>What if?</h2><p>Try one action on the three twins for the next 15 minutes. Nothing changes in the station.</p><select id="wi" aria-label="Action">${L.actions.map(a => `<option value="${a.id}">${esc(a.label)}${S.allowed[a.id] ? "" : " (not allowed now)"}</option>`).join("")}</select><button id="wigo" class="solid">Try it</button><div id="wiout"></div>`,
  log: () => `<h2>Decisions</h2><table>${S.log.length ? S.log.map(x => `<tr><td>${clock(x.minute)}</td><td>${esc(x.label)}<div class="src">${esc(x.who)}${x.detail ? ": " + esc(x.detail) : ""}</div></td></tr>`).join("") : "<tr><td>No decisions yet. Press Play.</td></tr>"}</table>`,
  about: () => { const h = S.forecast_health, w = S.with_actions, o = S.without_actions, row = (n, a) => `<tr><td>${n}</td><td class="n">${num(w[a])}</td><td class="n">${num(o[a])}</td></tr>`; return `<h2>About</h2><p>A digital twin of a fictional junction. It reads noisy camera counts, forecasts crowding and recommends actions that must pass a safety layer. Each dot is one simulated person. Where a dot stands inside its zone is only illustrative. A dashed outline marks a zone whose camera is not reporting.</p><h3>This evening</h3><table><tr><th></th><th class="n">With your decisions</th><th class="n">If nobody had acted</th></tr>${row("People exposed above the limit", "exposed")}${row("Person-minutes above the limit", "danger_person_min")}${row("Minutes above the limit", "minutes_over")}${row("Missed trains", "missed")}</table><h3>Forecast check</h3><p>${h.state == "collecting" ? "Still collecting data." : `${pct(h.inside_band)} of ${num(h.checked)} recent forecasts held. The target is 80%.${h.state == "poor" ? " Treat forecasts with care." : ""}`}</p><p class="src">Forecast model: ${esc(L.forecaster.replaceAll("_", " "))}. Explanations: ${esc(L.explainer)}. Must not be used to run a real station.</p>`; },
};
function fill(name) {
  if ((name == "whatif" || name == "evening") && $("#panelbody").dataset.p == name) return; const box = $("#panel"), y = box.scrollTop; $("#panelbody").dataset.p = name; $("#panelbody").innerHTML = PANELS[name](); box.scrollTop = y;
  if (name == "evening") $("#restart").onclick = () => start($("#scenario").value, +$("#seed").value);
  if (name == "zones") document.querySelectorAll("[data-zone]").forEach(b => b.onclick = () => { sel = b.dataset.zone; render(); });
  if (name == "whatif") $("#wigo").onclick = whatif;
}
function open_(name) { if (!S) return; panel = name; $("#panelbody").dataset.p = ""; $("#panel").hidden = !name; document.querySelectorAll("[data-panel]").forEach(b => b.setAttribute("aria-expanded", b.dataset.panel == name)); if (name) fill(name); recKey = null; rec(); }
document.querySelectorAll("[data-panel]").forEach(b => b.onclick = () => open_(panel == b.dataset.panel ? null : b.dataset.panel));
$("#panelclose").onclick = () => open_(null); $("#inspectclose").onclick = () => { sel = null; render(); };
addEventListener("keydown", e => { if (e.key == "Escape") { if (panel) open_(null); else if (sel) { sel = null; render(); } } });
const whatif = () => run(async () => {
  const a = $("#wi").value, r = await api("whatif", { action: a }), d = r.with, n = r.without;
  $("#wiout").innerHTML = `<table><tr><th></th><th class="n">With it</th><th class="n">Without</th></tr><tr><td>Highest density (range over twins)</td><td class="n">${d.peak} (${d.low} to ${d.high})</td><td class="n">${n.peak} (${n.low} to ${n.high})</td></tr><tr><td>Where</td><td class="n">${esc(d.zone)}</td><td class="n">${esc(n.zone)}</td></tr><tr><td>Person-minutes above the limit</td><td class="n">${d.danger_person_min}</td><td class="n">${n.danger_person_min}</td></tr></table>` + (r.allowed ? `<button id="wiok" class="solid">Do it now</button>` : `<p class="no">The safety layer does not allow this now: ${esc(r.reason)}.</p>`);
  if (r.allowed) $("#wiok").onclick = () => run(async () => { S = (await api("approve", { action: a })).state; open_(null); render(); });
});

// ---- guided tour: replays four recorded moments, then hands over to the live evening
let story = null, beat = -1, live = null, liveHist = {}, clockId = null, left = 0; const SECONDS = 22;
function caption(b) {
  const s = b.state, a = story.averages, o = s.without_actions, w = s.with_actions;
  if (b.key == "problem") return ["The problem", `It is ${b.clock} and nobody has acted. ${b.zone} holds ${b.density} people per m². Danger starts at 4. So far, ${num(o.exposed)} people have stood in dangerous crowding.`];
  if (b.key == "prediction") return ["The prediction", `Back to ${b.clock}, ${b.before} minutes earlier. The system sees only imperfect camera counts. The blue figures are its forecast for 15 minutes ahead.`];
  if (b.key == "decision") return ["The decision", `At ${b.clock} it recommends a change. It tried the options on three twins of the station, and a safety layer checked them. A person decides.`];
  return ["The result", `${num(w.exposed)} people exposed instead of ${num(o.exposed)}. This evening was picked because the effect is clear.` + (a ? ` Over ${a.no_action.evenings} simulated evenings, dangerous crowding fell by ${pct(a.no_action.reduction)} against doing nothing (95% interval ${pct(a.no_action.low)} to ${pct(a.no_action.high)}).` : "")];
}
function showBeat(i) {
  if (i >= story.beats.length) return endTour();
  beat = Math.max(0, i); const b = story.beats[beat]; left = SECONDS; S = b.state; sel = b.key == "prediction" ? b.focus : null; view = b.view; hist = {}; for (const q of story.beats) for (const s of q.state.series) hist[s.minute] = s;
  const [h, t] = caption(b); $("#guidehead").textContent = h; $("#guidetext").textContent = t.replace(/(\d)-(\d)/g, "$1\u2011$2"); $("#next").textContent = beat == story.beats.length - 1 ? "Try it yourself" : "Next"; $("#back").disabled = beat == 0;
  document.body.classList.add("touring"); render(); document.querySelectorAll("#rec .btns button").forEach(x => x.disabled = true); $("#rec").hidden = b.key != "decision"; bar();
}
const bar = () => $("#bar").style.width = `${100 * (beat + 1 - left / SECONDS) / story.beats.length}%`;
function runClock(on) { clearInterval(clockId); clockId = on ? setInterval(() => { left -= .25; bar(); if (left <= 0) beat == story.beats.length - 1 ? runClock(false) : showBeat(beat + 1); }, 250) : null; $("#hold").textContent = on ? "Pause" : "Resume"; }
function nav(tour) { for (const k of ["back", "hold", "next"]) $("#" + k).hidden = !tour; $("#tour").hidden = tour; }
const startTour = () => run(async () => { stop(); open_(null); story = story || await api("story"); live = S; liveHist = hist; nav(true); showBeat(0); runClock(true); });
function endTour() {
  runClock(false); beat = -1; S = live; hist = liveHist; view = "now"; sel = null; document.body.classList.remove("touring"); nav(false); $("#bar").style.width = 0; $("#tour").textContent = "Watch the tour again";
  $("#guidehead").textContent = "Your turn"; $("#guidetext").textContent = "Press Play. The evening stops when there is a recommendation, and you approve or reject it."; render();
}
function welcome() { nav(false); $("#guidehead").textContent = "Can a station act before a crowd becomes dangerous?"; $("#guidetext").textContent = "Watch the tour, or press Play and run a festival evening yourself."; }
$("#tour").onclick = startTour; $("#next").onclick = () => showBeat(beat + 1); $("#back").onclick = () => showBeat(beat - 1); $("#hold").onclick = () => runClock(!clockId);
$("#closeguide").onclick = () => { if (beat >= 0) endTour(); $("#guide").hidden = true; };

// ---- running the evening
function stop() { clearInterval(timer); timer = null; $("#play").textContent = "Play"; }
async function tick(n = 1) { await run(async () => { S = await api("step", { minutes: n, auto: $("#auto").checked }); render(); if (S.done || (S.pending && !$("#auto").checked)) stop(); }); }
$("#play").onclick = () => { if (timer) return stop(); if (beat < 0) $("#guide").hidden = true; $("#play").textContent = "Pause"; tick(); timer = setInterval(tick, 800); };
$("#step5").onclick = () => tick(5);
const start = (scenario, seed) => run(async () => { stop(); S = await api("start", { scenario, seed }); hist = {}; view = "now"; sel = null; open_(null); render(true); });
$("#ahead").oninput = e => { view = +e.target.value ? String(e.target.value - 1) : "now"; render(); }; $("#ghost").onchange = e => { view = e.target.checked ? "shadow" : "now"; render(); };
addEventListener("resize", () => S && timeline());
(async () => {
  nav(false); $("#guidehead").textContent = "Can a station act before a crowd becomes dangerous?"; $("#guidetext").textContent = "Setting up the station. The first visit can take a few seconds.";
  try { L = await api("layout"); S = await api("state"); } catch { return say("The dashboard cannot reach its server. If you run it yourself, start it again."); }
  Scene.init($("#scene"), L, n => { if (beat < 0) { sel = n == sel ? null : n; render(); } }, (n, e) => { const v = values(); tip(e, n && `<b>${esc(L.labels[idx(n)])}</b><br>${v[idx(n)].toFixed(1)} people per m², about ${num(v[idx(n)] * L.area[idx(n)])} people`); });
  const box = $("#scenebox"); box.scrollLeft = (box.scrollWidth - box.clientWidth) * .55;
  welcome(); render(true);
})();
