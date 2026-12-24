// Reads the saved CSV files (dashboard_data.js holds their unchanged text) and draws the page. No libraries.
"use strict";

const $ = id => document.getElementById(id);
const parse = text => {
  const [head, ...lines] = text.trim().split(/\r?\n/).map(l => (l.match(/("([^"]*)"|[^,]*)(,|$)/g) || []).slice(0, l.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).length).map(c => c.replace(/,$/, "").replace(/^"|"$/g, "")));
  return lines.map(l => Object.fromEntries(head.map((h, i) => [h, l[i] !== "" && !isNaN(l[i]) ? +l[i] : l[i]])));
};
const data = Object.fromEntries(Object.entries(window.CSV || {}).map(([k, v]) => [k, parse(v)]));
const int = v => Math.round(v).toLocaleString("en-US");
const pct = (v, d = 1) => isFinite(v) ? (100 * v).toFixed(d) + "%" : "no data";
const usd = (v, d = 0) => isFinite(v) ? "$" + v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) : "no data";
const toDate = d => new Date(Date.UTC(+String(d).slice(0, 4), +String(d).slice(4, 6) - 1, +String(d).slice(6)));
const show = (d, year) => toDate(d).toLocaleDateString("en-GB", { day: "numeric", month: year ? "long" : "short", ...(year && { year: "numeric" }), timeZone: "UTC" });
const range = (a, b, year) => a === b ? show(a, year) : `${show(a, year)} to ${show(b, year)}`;
const COLUMNS = ["sessions", "product_view", "cart", "checkout", "payment", "purchase", "buying_sessions", "orders", "revenue"];
const STEPS = [["product_view", "Product view recorded"], ["cart", "Reached the cart"], ["checkout", "Began checkout"], ["payment", "Entered payment"], ["purchase", "Bought"]];
const NAME = { all: "All visitors", new: "New visitors", returning: "Returning visitors" };
// The numbers above the chart. Numbers that grow with the length of a week are drawn as an average per day.
const daily = key => r => r[key] / r.days;
const METRICS = {
  rate: { name: "Buying rate", verb: "was", total: t => pct(t.buying_sessions / t.sessions, 2), week: r => r.buying_sessions / r.sessions, format: v => pct(v, 2), axis: v => pct(v, v && v < 0.01 ? 1 : 0), low: true, note: "Visits with a purchase as a share of all visits, by week." },
  visits: { name: "Visits", verb: "were", total: t => int(t.sessions), week: daily("sessions"), format: int, axis: int, note: "Average visits a day, by week." },
  buying: { name: "Visits that buy", verb: "were", total: t => int(t.buying_sessions), week: daily("buying_sessions"), format: v => v.toFixed(1), axis: v => String(+v.toFixed(1)), note: "Average number a day, by week." },
  orders: { name: "Orders", verb: "were", total: t => int(t.orders), week: daily("orders"), format: v => v.toFixed(1), axis: v => String(+v.toFixed(1)), note: "Average orders a day, by week." },
  revenue: { name: "Revenue", verb: "was", total: t => usd(t.revenue), week: daily("revenue"), format: v => usd(v), axis: v => usd(v), note: "Average US dollars a day, by week, before refunds and without tax." },
  value: { name: "Average order", verb: "was", total: t => usd(t.revenue / t.orders, 2), week: r => r.revenue / r.orders, format: v => usd(v, 2), axis: v => usd(v), note: "Revenue divided by orders, by week, before refunds and without tax." },
};
const make = (tag, className, ...content) => { const n = document.createElement(tag); if (className) n.className = className; n.append(...content); return n; };

const sum = rows => Object.fromEntries(COLUMNS.map(c => [c, rows.reduce((t, r) => t + r[c], 0)]));

// ---- small drawing helpers ----
const NS = "http://www.w3.org/2000/svg";
function svg(box, height, label) {
  box.replaceChildren();
  // Charts are drawn in units that grow with the text size of the browser.
  const space = Math.max(box.clientWidth, 260), scale = Math.max(1, Math.min(parseFloat(getComputedStyle(document.documentElement).fontSize) / 16, space / 260));
  const width = space / scale, el = document.createElementNS(NS, "svg");
  el.setAttribute("viewBox", `0 0 ${width} ${height}`);
  el.setAttribute("height", height * scale);
  el.setAttribute("role", "group");
  el.setAttribute("aria-label", `${label}. Use the arrow keys to move between values.`);
  el.addEventListener("keydown", moveFocus);
  box.append(el);
  const add = (tag, attrs, text) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== undefined) n.textContent = text;
    if (attrs.class !== "hit") n.setAttribute("aria-hidden", "true"); // the hit areas carry the same words
    el.append(n);
    return n;
  };
  return { width, add };
}
// One tab stop for each chart: the arrow keys move between its values.
function moveFocus(e) {
  const hits = [...e.currentTarget.querySelectorAll(".hit")], i = hits.indexOf(document.activeElement);
  const to = { ArrowRight: i + 1, ArrowDown: i + 1, ArrowLeft: i - 1, ArrowUp: i - 1, Home: 0, End: hits.length - 1 }[e.key];
  if (to === undefined) return;
  e.preventDefault();
  if (!hits[to]) return;
  hits.forEach((h, k) => h.setAttribute("tabindex", k === to ? 0 : -1));
  hits[to].focus();
}
let owner = null; // the focused value whose tooltip is open
const hideTip = () => { $("tip").hidden = true; owner = null; document.querySelectorAll(".cross").forEach(n => n.setAttribute("visibility", "hidden")); };
function placeTip(node, text, e = {}) {
  const t = $("tip"), r = node.getBoundingClientRect(), x = e.clientX ?? r.left + r.width / 2, y = e.clientY ?? r.top;
  t.textContent = text; t.hidden = false;
  t.style.left = Math.max(8, Math.min(x + 12, innerWidth - t.offsetWidth - 8)) + "px";
  t.style.top = Math.max(8, y - t.offsetHeight - 12) + "px";
}
function tip(node, text, show = () => {}) {
  const move = e => { owner = null; placeTip(node, text, e); show(); };
  node.setAttribute("role", "img");
  node.setAttribute("tabindex", node.parentNode.querySelector(".hit") === node ? "0" : "-1");
  node.setAttribute("aria-label", text.replace(/\n/g, ", "));
  node.addEventListener("pointermove", move);
  node.addEventListener("pointerdown", move);
  node.addEventListener("focus", () => { if (node.matches(":focus-visible")) { owner = [node, text]; placeTip(node, text); show(); } });
  for (const e of ["pointerleave", "blur"]) node.addEventListener(e, hideTip);
}
// Escape closes the tooltip. Scrolling closes it too, unless it belongs to the focused value: then it moves along.
addEventListener("keydown", e => { if (e.key === "Escape") hideTip(); });
addEventListener("scroll", () => { if (owner) placeTip(...owner); else hideTip(); }, { capture: true, passive: true });
const barRight = (x, y, w, h) => { const r = Math.min(4, w); return `M${x},${y}h${w - r}q${r},0 ${r},${r}v${h - 2 * r}q0,${r} ${-r},${r}h${r - w}z`; };
function table(box, title, head, rows) {
  const make = (tag, text, scope) => { const n = document.createElement(tag); if (text !== undefined) n.textContent = text; if (scope) n.scope = scope; return n; };
  const t = make("table"), h = make("thead"), b = make("tbody"), first = make("tr");
  first.append(...head.map(c => make("th", c, "col")));
  h.append(first);
  b.append(...rows.map(r => { const tr = make("tr"); tr.append(...r.map((c, i) => i ? make("td", c) : make("th", c, "row"))); return tr; }));
  t.append(make("caption", title), h, b);
  box.replaceChildren(t);
}
const list = (box, items) => box.replaceChildren(...items.map(t => { const li = document.createElement("li"); li.textContent = t; return li; }));
function ticks(max, count = 4) {
  const raw = max / count, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * p).find(s => s >= raw);
  return Array.from({ length: Math.ceil(max / step - 1e-9) + 1 }, (_, i) => i * step);
}

// ---- the stream: its thickness is the number of visits ----
// Shapes are described by the distance along the stream and across it. On a narrow page the two swap, so the stream runs down.
function stream(forced) {
  $("stream").classList.toggle("play", !$("stream").firstElementChild); // only the first drawing moves
  const t = sum(data["60_daily_funnel"].filter(r => r.day >= 20201126 && r.day <= 20210125 && r.scripted === "False")), all = t.product_view;
  const steps = [[all, "viewed a product"], [t.cart, "reached the cart"], [t.checkout, "began checkout"], [t.payment, "entered payment"], [t.purchase, "bought"]];
  const ends = ["stopped before the cart", "stopped at the cart", "stopped at checkout", "stopped at payment"];
  $("path-title").textContent = `How far ${int(all)} visits with a recorded product view went`;
  list($("path-list"), [...steps.map(([n, name]) => `${int(n)} ${name}`), ...ends.map((name, i) => `${int(steps[i][0] - steps[i + 1][0])} ${name}, ${pct((steps[i][0] - steps[i + 1][0]) / all)}`)]);

  const box = $("stream");
  box.replaceChildren();
  const space = forced || box.clientWidth, k = forced ? 1 : Math.max(1, Math.min(parseFloat(getComputedStyle(document.documentElement).fontSize) / 16, space / 340));
  const W = space / k, flat = W >= 1160, text = Math.min(W, 1280), edge = flat ? (W - text) / 2 + 40 : W < 600 ? 20 : 40;
  const size = 300, h = steps.map(([n]) => size * n / all), lost = h.slice(1).map((v, i) => h[i] - v), r = flat ? 20 : 14;
  const top = flat ? 78 : 66, base = flat ? 0 : edge, out = flat ? top + size + 92 : W; // where the lost visits leave the drawing
  // Where each group of lost visits starts to turn away, and where each step has its label.
  const turn = [], label = [flat ? edge : 0];
  if (flat) {
    turn.push(edge + 250);
    const first = turn[0] + r + lost[0] + 48, last = edge + text - 80 - 128, gap = (last - first) / 3;
    for (let i = 1; i < 5; i++) label.push(first + gap * (i - 1));
    for (let i = 1; i < 4; i++) turn.push(label[i] + 34);
  } else {
    turn.push(top + 54);
    for (let i = 1; i < 5; i++) { label.push(turn[i - 1] + r + lost[i - 1] + (i > 1 ? 70 : 26)); if (i < 4) turn.push(label[i] + 40); }
  }
  const H = flat ? out : label[4] + 64, L = flat ? W : H;
  const el = document.createElementNS(NS, "svg");
  for (const [a, v] of Object.entries({ viewBox: `0 0 ${W} ${H}`, height: H * k, preserveAspectRatio: "xMinYMin", class: flat ? "flat" : "down" })) el.setAttribute(a, v);
  const add = (tag, attrs, words) => { const n = document.createElementNS(NS, tag); for (const [a, v] of Object.entries(attrs)) n.setAttribute(a, v); if (words) n.textContent = words; el.append(n); return n; };
  const at = (along, across) => flat ? `${along},${top + across}` : `${base + across},${along}`;
  const arc = (radius, turnRight, to) => `A${radius},${radius} 0 0 ${+(turnRight === flat)} ${to}`;
  const start = flat ? 0 : top;
  const flow = add("g", { class: "flow" });
  h.forEach((v, i) => { // visits that are still there
    const from = i ? turn[i - 1] - 1 : start, to = i < 4 ? turn[i] : L;
    flow.append(add("path", { d: `M${at(from, 0)}L${at(to, 0)}L${at(to, v)}L${at(from, v)}Z`, fill: "var(--keep)", "data-kept": v }));
  });
  lost.forEach((T, i) => { // visits that leave before the next step
    const d = turn[i], from = i ? d : flat ? edge - 24 : top + 14, u = h[i + 1], R = r + T, end = out - (flat ? top : base);
    flow.append(add("path", { d: `M${at(from, u)}L${at(d, u)}${arc(R, true, at(d + R, u + R))}L${at(d + R, end)}L${at(d + r, end)}L${at(d + r, u + R)}${arc(r, false, at(d, u + T))}L${at(from, u + T)}Z`, fill: "var(--lost)", "data-lost": T }));
    flow.append(add("path", { d: `M${at(from, u + T)}L${at(from, u)}L${at(d + 1, u)}`, fill: "none", stroke: "var(--page)", "stroke-width": 2 })); // a thin gap between the two colours
  });
  const words = (x, y, number, name, cls = "") => { add("text", { x, y, class: "number " + cls }, number); add("text", { x, y: y + 22, class: "name " + cls }, name); };
  steps.forEach(([n, name], i) => {
    if (flat) words(label[i], 34, int(n), name);
    else words(i ? base + h[1] + 18 : base, i ? label[i] + 4 : 24, int(n), name);
  });
  lost.forEach((T, i) => {
    const n = int(steps[i][0] - steps[i + 1][0]), share = pct((steps[i][0] - steps[i + 1][0]) / all);
    if (!i) {
      const x = flat ? edge : base + h[1] + 18, y = flat ? top + h[1] + 104 : top + 74;
      add("text", { x, y, class: "big on" }, n); add("text", { x, y: y + 28, class: "name on" }, ends[0]); add("text", { x, y: y + 50, class: "name on" }, `${share} of these visits`);
    } else if (flat) words(turn[i] + r + T + 12, out - 34, n, `${ends[i].replace("stopped ", "")}, ${share}`);
    else if (T > 30) add("text", { x: base + h[1] + 18, y: turn[i] + r + T / 2 + 5, class: "name on strong" }, `${n} ${W < 350 ? ends[i].replace("stopped ", "") : ends[i]}, ${share}`);
    else add("text", { x: base + h[1] + 18, y: turn[i] + r + T + 20, class: "name" }, `${n} ${ends[i]}, ${share}`);
  });
  box.append(el);
}

// ---- parts that follow the filters ----
const FIRST = "2020-11-26", LAST = "2021-01-25", iso = d => String(d).replace(/(\d{4})(\d\d)(\d\d)/, "$1-$2-$3");
const chosen = name => document.querySelector(`[name=${name}]:checked`).value, visitor = () => chosen("visitor");
let dates = null; // the last valid dates: they stay in use while the fields hold an error
function readDates() {
  const own = $("period").value === "custom", [a, b] = own ? [$("from").value, $("to").value] : $("period").value.split("-").map(iso);
  const outside = d => d && (d < FIRST || d > LAST), bad = [!a || outside(a), !b || outside(b)];
  let error = "";
  if (!a || !b) error = "Choose both dates.";
  else if (bad[0] || bad[1]) error = "Choose dates from 26 November 2020 to 25 January 2021.";
  else if (a > b) { error = "The start date must be before the end date."; bad.fill(true); }
  document.querySelectorAll(".own").forEach(n => { n.hidden = !own; });
  ["from", "to"].forEach((k, i) => $(k).setAttribute("aria-invalid", bad[i]));
  $("date-error").textContent = error;
  if (!error) dates = [a, b];
  return !error;
}
function selection() {
  const valid = readDates(), [from, to] = dates.map(d => +d.replace(/-/g, "")), who = visitor();
  const days = data["60_daily_funnel"].filter(r => r.day >= from && r.day <= to && ($("scripted").checked || r.scripted === "False"));
  return { valid, from, to, who, days, rows: days.filter(r => who === "all" || r.visitor === who) };
}
// The selection is kept in the address, so a view can be reloaded and shared.
function saveToAddress(s) {
  const q = new URLSearchParams();
  if (dates[0] !== FIRST || dates[1] !== LAST) { q.set("from", dates[0]); q.set("to", dates[1]); }
  if (s.who !== "all") q.set("visitors", s.who);
  if ($("scripted").checked) q.set("automated", "1");
  $("reset-filters").disabled = !String(q) && $("period").value !== "custom";
  if (chosen("metric") !== "rate") q.set("metric", chosen("metric")); // a choice of view, so the reset leaves it alone
  try { history.replaceState(null, "", (String(q) ? "?" + q : location.pathname) + location.hash); } catch { /* some browsers forbid this for local files */ }
}
function readAddress() {
  const q = new URLSearchParams(location.search), from = q.get("from"), to = q.get("to"), who = q.get("visitors");
  const good = d => /^\d{4}-\d\d-\d\d$/.test(d || "") && d >= FIRST && d <= LAST && !isNaN(new Date(d));
  if (good(from) && good(to) && from <= to) {
    const preset = [...$("period").options].find(o => o.value === `${from}-${to}`.replace(/(\d)-(\d\d)-(\d\d)/g, "$1$2$3"));
    $("period").value = preset ? preset.value : "custom";
    $("from").value = from; $("to").value = to;
  }
  if (who === "new" || who === "returning") document.querySelector(`[name=visitor][value=${who}]`).checked = true;
  $("scripted").checked = q.get("automated") === "1";
  if (Object.hasOwn(METRICS, q.get("metric") || "")) document.querySelector(`[name=metric][value=${q.get("metric")}]`).checked = true;
}
function weeks(rows) {
  const out = new Map();
  for (const r of rows) {
    const d = toDate(r.day), key = +d - ((d.getUTCDay() + 6) % 7) * 864e5;
    if (!out.has(key)) out.set(key, []);
    out.get(key).push(r);
  }
  return [...out].sort((a, b) => a[0] - b[0]).map(([key, r]) => ({ first: Math.min(...r.map(x => x.day)), last: Math.max(...r.map(x => x.day)), days: new Set(r.map(x => x.day)).size, ...sum(r) }));
}
const span = k => `${range(k.first, k.last)} (${k.days} ${k.days === 1 ? "day" : "days"})`;
function metricButtons() {
  $("metrics").append(...Object.entries(METRICS).map(([key, m], i) => {
    const input = make("input"), line = document.createElementNS(NS, "svg");
    Object.assign(input, { type: "radio", name: "metric", value: key, defaultChecked: !i });
    for (const [a, v] of Object.entries({ viewBox: "0 0 96 28", "aria-hidden": "true" })) line.setAttribute(a, v);
    line.append(document.createElementNS(NS, "path"));
    return make("label", "", input, make("span", "metric", make("span", "", m.name), make("strong"), line));
  }));
}
function metrics(t, rows) {
  const w = weeks(rows);
  for (const label of $("metrics").querySelectorAll("label")) {
    const m = METRICS[label.firstChild.value], v = w.map(r => m.week(r) || 0), low = Math.min(...v), high = Math.max(...v);
    label.querySelector("strong").textContent = m.total(t);
    label.querySelector("path").setAttribute("d", v.length > 1 ? "M" + v.map((k, i) => `${(2 + 92 * i / (v.length - 1)).toFixed(1)},${(25 - 22 * (k - low) / (high - low || 1)).toFixed(1)}`).join("L") : "");
  }
}
function trend(s) {
  const m = METRICS[chosen("metric")], groups = s.who === "all" ? ["all", "returning", "new"] : [s.who];
  const series = groups.map(g => ({ g, w: weeks(s.days.filter(r => g === "all" || r.visitor === g)) })), w = series[0].w, value = r => { const v = m.week(r); return isFinite(v) ? v : 0; };
  const usable = w.filter(r => isFinite(m.week(r))), whole = usable.filter(r => r.days === 7), pool = whole.length ? whole : usable.length ? usable : w;
  const best = pool.reduce((a, b) => (m.low ? value(b) < value(a) : value(b) > value(a)) ? b : a), part = usable.some(r => m.low ? value(r) < value(best) : value(r) > value(best)) ? ", among full weeks" : "";
  $("metric-title").textContent = whole.length > 1 ? `${m.name} ${m.verb} ${m.low ? "lowest" : "highest"} from ${range(best.first, best.last)}${part}` : `${m.name} by week`;
  $("metric-note").textContent = m.note + (w.some(r => r.days < 7) ? " Hollow points are weeks with fewer than seven days." : "");
  const height = 380, { width, add } = svg($("trend"), height, `${m.name} by week`), left = 60, right = series.length > 1 ? 88 : 20, bottom = height - 34, up = 16;
  const marks = ticks(Math.max(...series.flatMap(k => k.w.map(value))) || 1), max = marks.at(-1), y = v => bottom - (bottom - up) * v / max, slot = (width - left - right) / w.length, x = i => left + slot * (i + 0.5);
  for (const v of marks) {
    add("line", { x1: left, x2: width - right, y1: y(v), y2: y(v), stroke: v ? "var(--line)" : "var(--control)" });
    add("text", { x: left - 12, y: y(v) + 5, "text-anchor": "end" }, m.axis(v));
  }
  const every = Math.ceil(56 / slot);
  w.forEach((r, i) => { if (i % every === 0) add("text", { x: x(i), y: bottom + 24, "text-anchor": "middle" }, show(r.first)); });
  const cross = add("line", { y1: up, y2: bottom, stroke: "var(--ink)", class: "cross", visibility: "hidden" });
  const line = k => k.w.map((r, i) => `${x(i)},${y(value(r))}`).join("L"), names = [];
  add("path", { d: `M${x(0)},${bottom}L${line(series[0])}L${x(w.length - 1)},${bottom}Z`, fill: "var(--keep)", "fill-opacity": 0.1 });
  [...series].reverse().forEach(k => {
    const main = k === series[0], end = k.w.at(-1);
    add("path", { d: "M" + line(k), fill: "none", stroke: main ? "var(--keep)" : "var(--muted)", "stroke-width": main ? 3 : 2, "stroke-linejoin": "round", "stroke-linecap": "round", ...(k.g === "new" && !main && { "stroke-dasharray": "2 6" }) });
    if (main) k.w.forEach((r, i) => add("circle", { cx: x(i), cy: y(value(r)), r: 5, fill: r.days < 7 ? "var(--surface)" : "var(--keep)", stroke: r.days < 7 ? "var(--keep)" : "var(--surface)", "stroke-width": 2 }));
    names.push({ text: NAME[k.g].split(" ")[0], y: y(value(end)), main });
  });
  // Each line has its name at the end; names that would touch move apart.
  if (series.length > 1) {
    names.sort((a, b) => a.y - b.y).forEach((n, i) => { if (i) n.y = Math.max(n.y, names[i - 1].y + 18); });
    names.reverse().forEach((n, i) => { n.y = Math.min(n.y, i ? names[i - 1].y - 18 : bottom - 2); });
    for (const n of names) add("text", { x: x(w.length - 1) + 14, y: n.y + 5, class: n.main ? "value strong" : "value" }, n.text);
  }
  const words = (k, i) => isFinite(m.week(k.w[i])) ? m.format(m.week(k.w[i])) : "no data";
  w.forEach((r, i) => tip(add("rect", { x: x(i) - slot / 2, y: up, width: slot, height: bottom - up, class: "hit" }), `${span(r)}\n` + series.map(k => `${words(k, i)} ${NAME[k.g].toLowerCase()}`).join("\n"),
    () => { cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible"); }));
  table($("trend-table"), `${m.name} by week`, ["Days", ...groups.map(g => NAME[g])], w.map((r, i) => [range(r.first, r.last), ...series.map(k => words(k, i))]));
}
const MOVES = ["Product view to cart", "Cart to checkout", "Checkout to payment", "Payment to purchase"];
function funnel(t) {
  $("steps-title").textContent = `${pct(t.purchase / t.product_view, 0)} of visits with a product view go through every step`;
  const losses = MOVES.map((_, i) => t[STEPS[i][0]] - t[STEPS[i + 1][0]]), worst = losses.indexOf(Math.max(...losses));
  if (!$("steps").children.length) $("steps").append(...MOVES.map(name => make("li", "", make("h4", "", name), make("strong"), make("div", "bar", make("i")), make("p", "soft"), make("p", "worst"))));
  [...$("steps").children].forEach((li, i) => {
    const before = t[STEPS[i][0]], after = t[STEPS[i + 1][0]], bad = i === worst && losses[i] > 0;
    li.classList.toggle("largest", bad);
    li.querySelector("strong").textContent = pct(after / before);
    li.querySelector("i").style.width = before ? `${100 * after / before}%` : "0";
    li.querySelector(".soft").textContent = `${int(after)} of ${int(before)} visits`;
    li.querySelector(".worst").textContent = bad ? `Largest loss: ${int(losses[i])} visits` : "";
  });
  $("funnel-note").textContent = `Each visit must do the steps in this order, starting with a recorded product view. In total ${int(t.buying_sessions)} visits ended with a purchase, and ${int(t.purchase)} of them followed this exact path. The others added products from a list or have no recorded product view.`;
  table($("funnel-table"), "Visits at each step", ["Step", "Visits", "Of the step before"], STEPS.map(([k, l], i) => [l, int(t[k]), i ? pct(t[k] / t[STEPS[i - 1][0]]) : ""]));
}
function filtered() {
  const s = selection(), t = sum(s.rows);
  $("selection").textContent = `${s.valid ? "Showing" : "Still showing"} ${range(s.from, s.to, true)}, ${NAME[s.who].toLowerCase()}, traffic that looks automated ${$("scripted").checked ? "included" : "left out"}.`;
  $("missing-views").hidden = s.from !== 20201126 || s.to !== 20210125 || s.who !== "all" || $("scripted").checked;
  $("small").hidden = t.buying_sessions >= 100;
  $("small").textContent = t.buying_sessions >= 100 ? "" : `Only ${int(t.buying_sessions)} ${t.buying_sessions === 1 ? "visit" : "visits"} in this selection ended with a purchase, so the rates can change a lot by chance.`;
  metrics(t, s.rows); trend(s); funnel(t);
  saveToAddress(s);
}
function changed(e) {
  // Custom dates start from the period that was on screen.
  if (e.target === $("period") && $("period").value === "custom") [$("from").value, $("to").value] = dates;
  filtered();
}

// ---- fixed parts ----
function sql() {
  $("sql").replaceChildren(...Object.entries(window.SQL || {}).map(([title, text]) => {
    const d = document.createElement("details"), s = document.createElement("summary"), p = document.createElement("pre");
    s.textContent = title; p.textContent = text.trim(); p.tabIndex = 0; p.setAttribute("aria-label", title); d.append(s, p); return d;
  }));
}
function risk() {
  const [a, b] = data.test_design, safe = data.test_safety_rule.find(r => r.case === "cautious" && r.true_effect === "no effect").revenue_per_week_at_limit;
  const { width, add } = svg($("risk"), 236, "Possible gain and unseen loss of the test, in dollars a week"), x = v => width * v / safe, wide = 56;
  const row = (y, title, note, bars) => {
    add("text", { x: 0, y: y + 20, class: "number" }, title); add("text", { x: 0, y: y + 42, class: "name" }, note);
    for (const [from, to, fill, opacity] of bars) add("rect", { x: x(from), y: y + 54, width: x(to) - x(from), height: wide - 16, fill, "fill-opacity": opacity, "data-usd": to - from });
  };
  row(0, `${usd(a.extra_revenue_per_week)} to ${usd(b.extra_revenue_per_week)}`, "more sales a week if the test succeeds", [[0, a.extra_revenue_per_week, "var(--keep)", 1], [a.extra_revenue_per_week, b.extra_revenue_per_week, "var(--keep)", 0.45]]);
  row(130, usd(safe), "loss a week that the test could miss", [[0, safe, "var(--lost)", 1]]);
  tip(add("rect", { x: 0, y: 0, width, height: 104, class: "hit" }), `Gain if the test succeeds\n${usd(a.extra_revenue_per_week)} a week with the traffic after Christmas\n${usd(b.extra_revenue_per_week)} a week with the average traffic`);
  tip(add("rect", { x: 0, y: 130, width, height: 104, class: "hit" }), `Loss that the test could miss\n${usd(safe)} a week`);
}
function automated() {
  const [raw, clean] = data.rule_effect, keys = ["view_to_cart", "cart_to_checkout", "checkout_to_payment", "payment_to_purchase"];
  const row = 72, { width, add } = svg($("auto"), keys.length * row + 8, "Share of visits that go on to the next step, with and without traffic that looks automated"), narrow = width < 560, left = narrow ? 0 : 180, room = width - left - 60, x = v => left + room * v;
  keys.forEach((key, i) => {
    const y = i * row + (narrow ? 46 : 32), [p, q] = [raw[key], clean[key]], first = p < q;
    add("text", narrow ? { x: 0, y: y - 22, class: "value strong" } : { x: 0, y: y + 5, class: "value strong" }, MOVES[i]);
    add("line", { x1: x(0), x2: x(1), y1: y, y2: y, stroke: "var(--line)" });
    add("line", { x1: x(p), x2: x(q), y1: y, y2: y, stroke: "var(--keep)", "stroke-width": 4, "stroke-opacity": 0.35 });
    add("circle", { cx: x(p), cy: y, r: 7, fill: "var(--page)", stroke: "var(--muted)", "stroke-width": 3, "data-v": p });
    add("circle", { cx: x(q), cy: y, r: 8, fill: "var(--keep)", "data-v": q });
    add("text", { class: "over", x: x(p) + (first ? -14 : 14), y: y + 5, "text-anchor": first ? "end" : "start" }, pct(p));
    add("text", { x: x(q) + (first ? 14 : -14), y: y + 5, "text-anchor": first ? "start" : "end", class: "value strong over" }, pct(q));
    tip(add("rect", { x: 0, y: i * row, width, height: row, class: "hit" }), `${MOVES[i]}\n${pct(p)} all traffic\n${pct(q)} without traffic that looks automated`);
  });
  const cost = data.rule_cost.map(r => r.normal_first_sessions), n = data.scripted_totals[0].users;
  $("auto-text").textContent = "Many first visits opened the page of the same cap and then repeated the same long paths. This page leaves them out.";
  $("auto-rule").textContent = `Every user whose first visit opened that page up to 15 December is left out, ${int(n)} in total. The visits look automated, but the data cannot prove it, and more than one program may be behind them. The rule probably also removes ${int(Math.min(...cost))} to ${int(Math.max(...cost))} normal visitors, depending on which of three estimates you use. ` +
    `It hardly changes revenue in the 61 days: ${usd(raw.revenue_61_days)} with this traffic and ${usd(clean.revenue_61_days)} without it.`;
  table($("auto-table"), "Share of visits that go on to the next step", ["Step", "All traffic", "Without traffic that looks automated"], keys.map((k, i) => [MOVES[i], pct(raw[k]), pct(clean[k])]));
}
function cohorts() {
  const rows = data.retention_weekly.filter(r => r.cohort_week_start >= "2020-11-02" && r.week <= 6), max = Math.max(...rows.map(r => r.retention)), starts = [...new Set(rows.map(r => r.cohort_week_start))];
  const name = s => show(s.replace(/-/g, ""));
  table($("cohorts"), "Returning users by week of first visit", ["First visit in week of", "New users", ...[1, 2, 3, 4, 5, 6].map(w => "Week " + w)], starts.map(s => {
    const k = rows.filter(r => r.cohort_week_start === s);
    return [name(s), int(k[0].new_users), ...[1, 2, 3, 4, 5, 6].map(w => { const c = k.find(r => r.week === w); return c ? pct(c.retention) : ""; })];
  }));
  [...$("cohorts").querySelectorAll("tbody tr")].forEach((tr, i) => [...tr.cells].slice(2).forEach((td, w) => {
    const c = rows.find(r => r.cohort_week_start === starts[i] && r.week === w + 1);
    if (c) td.style.background = `rgba(var(--heat),${(0.4 * c.retention / max).toFixed(3)})`;
  }));
  // On a phone the number of new users moves under the week, so that all columns fit.
  for (const tr of $("cohorts").querySelectorAll("tbody tr")) {
    const n = document.createElement("small");
    n.textContent = `${tr.cells[1].textContent} new`; tr.cells[0].append(n);
  }
  const box = $("cohorts"), wide = box.scrollWidth > box.clientWidth + 1; // only a table that scrolls needs a tab stop
  for (const [k, v] of [["tabindex", "0"], ["role", "region"], ["aria-label", "Returning users by week of first visit"]]) wide ? box.setAttribute(k, v) : box.removeAttribute(k);
}
function channels() {
  const c = data.channels.filter(r => r.rule === "channel").map(r => ({ ...r, channel: r.channel === "Unattributable" ? "Hidden source" : r.channel })).sort((a, b) => b.users - a.users), row = 46;
  const { width, add } = svg($("channels"), c.length * row + 28, "Conversion by channel label with intervals"), left = 112, room = width - left - 20, x = v => left + room * v / 0.02, end = c.length * row;
  for (const v of [0, 0.005, 0.01, 0.015, 0.02]) { add("line", { x1: x(v), x2: x(v), y1: 0, y2: end, stroke: v ? "var(--line)" : "var(--control)" }); add("text", { x: x(v), y: end + 20, "text-anchor": "middle" }, pct(v)); }
  c.forEach((r, i) => {
    const y = i * row + 28;
    add("text", { x: left - 12, y: y + 4, "text-anchor": "end", class: "value" }, r.channel);
    add("line", { x1: x(r.conversion_low), x2: x(r.conversion_high), y1: y, y2: y, stroke: "var(--keep)", "stroke-width": 2 });
    add("circle", { cx: x(r.conversion), cy: y, r: 4, fill: "var(--keep)" });
    add("text", { x: x(r.conversion), y: y - 11, "text-anchor": "middle", class: "value" }, pct(r.conversion, 2));
    tip(add("rect", { x: left, y: i * row, width: room, height: row, class: "hit" }), `${r.channel}\n${pct(r.conversion, 2)} of ${int(r.users)} users\nInterval ${pct(r.conversion_low, 2)} to ${pct(r.conversion_high, 2)}`);
  });
  table($("channels-table"), "Users with an order, by channel label", ["Label", "Users", "With an order", "Interval"], c.map(r => [r.channel, int(r.users), pct(r.conversion, 2), `${pct(r.conversion_low, 2)} to ${pct(r.conversion_high, 2)}`]));
}
function texts() {
  const paid = data.label_channel_click_id.find(r => r.value === "Paid search"), zh = c => data.label_country_language.find(r => r.country === c).zh;
  const pair = (title, note, ...values) => make("div", "", make("h4", "", title), make("dl", "", ...values.map(([name, v]) => make("div", "", make("dt", "", name), make("dd", "", v)))), make("p", "", note));
  $("label-evidence").replaceChildren(
    pair("Labelled as paid search", "Visits from a Google ad should carry this label. Few do, and other visits carry it just as often.", ["with an ad click", pct(paid.share_with_click_id, 2)], ["without an ad click", pct(paid.share_without_click_id, 2)]),
    pair("Browser set to Chinese", "If the country labels were right, China would be far ahead.", ["labelled China", pct(zh("China"))], ["labelled Germany", pct(zh("Germany"))]));
  const seen = data["66_labels_and_first_visit"].filter(r => r.label === "channel"), k = (v, n) => seen.find(r => r.value === v && r.has_first_visit === n), rate = (v, n) => k(v, n).buyers / k(v, n).users;
  const before = v => k(v, "False").users / (k(v, "False").users + k(v, "True").users);
  $("channel-text").textContent = `The named channels are almost equal. Because the labels fail the checks above, that does not show that the channels work equally well. The group with a hidden source is higher mainly because it holds more browsers that were seen before (${pct(before("Unattributable"))} against ${pct(before("Organic search"))} for organic search). Among new browsers it is ${pct(rate("Unattributable", "True"), 2)} against ${pct(rate("Organic search", "True"), 2)}.`;
  const [a, b] = data.test_design, s = data["58_signin_context"].filter(r => r.page_before === "basket"), all = s.reduce((t, r) => t + r.sessions, 0), on = s.reduce((t, r) => t + r.info_later, 0);
  const safe = data.test_safety_rule.find(r => r.case === "cautious" && r.true_effect === "no effect"), full = data.opportunity.find(r => r.leak === "cart to checkout"), value = data.test_expected_value.find(r => r.case === "cautious");
  const first = data["63_signin_to_form_by_visitor"].find(r => r.visitor === "new"), user = k => data.test_candidates.find(r => r.candidate === k && r.period === "full").purchase_rate;
  const same = k => data.test_first_choice.find(r => r.candidate === k && r.case === "cautious" && r.assumption === "7% lift"), limits = data.test_limits.filter(r => r.candidate === "sign-in page" && r.case === "cautious");
  $("fig-cost").textContent = usd(value.three_months_80_percent);
  $("fig-time").textContent = `${a.weeks + 2} weeks`;
  $("guest-signs").textContent = `The data hints that it is: of ${int(first.sessions)} first visits that came from the cart to the sign-in page, ${int(first.straight_to_form)} went straight on to the name and address form.`;
  $("money").textContent = `If the test succeeds, about ${usd(a.extra_revenue_per_week)} more sales a week with the lower traffic seen after Christmas, or ${usd(b.extra_revenue_per_week)} with the average of 26 November to 18 January. ` +
    `This assumes that 7% more people reach the name and address form (after Christmas ${pct(a.target_rate)} of users instead of ${pct(a.baseline)}) and that the extra people buy half as often as others. The 7% is the smallest rise that this test can reliably show, not a forecast.`;
  $("cost-limit").textContent = `Spend at most ${usd(value.three_months_80_percent)} times your profit margin. With a margin of 40%, for example, that is ${usd(0.4 * value.three_months_80_percent)}. ${usd(value.three_months_80_percent)} is three months of extra sales after a success, with 1 in 5 users kept on the old page. ` +
    `Even if the 7% is real, only ${pct(value.chance_of_rollout, 0)} of such tests end with the new page in use, so the expected value is about ${usd(value.expected_value)}.`;
  $("safety-short").textContent = `With the traffic after Christmas you hope to gain ${usd(a.extra_revenue_per_week)} a week, while a loss of almost ${usd(safe.revenue_per_week_at_limit)} a week could go unseen.`;
  $("length").textContent = `The test takes ${a.weeks + 2} weeks: one week in which both groups see the old page, ${a.weeks} weeks of test and one week of waiting for late purchases. It does not fit in next quarter.`;
  $("safety-people").textContent = `Of 100 people who come from the cart to the sign-in page, about ${Math.round(100 * safe.purchase_rate)} buy within 7 days today. The test only notices a fall to about ${Math.round(100 * (safe.purchase_rate - 0.035))}. That is why 1 in 5 users would stay on the old page for another three months, to compare their purchases.`;
  table($("limits-table"), "Weeks of test for each safety limit", ["Loss a week you accept", "Fall in buyers per 100 people", "Weeks of test"], limits.filter(r => r.limit_points >= 0.02 && r.limit_points <= 0.035).map(r => [usd(r.loss_per_week_at_limit), String(+(100 * r.limit_points).toFixed(1)), int(r.weeks)]));
  const weeks = k => data.test_limits.find(r => r.candidate === k && r.case === "cautious" && r.limit_points === 0.035).weeks;
  const sign = same("sign-in page"), form = same("information form");
  list($("choice"), [
    `The choice is close. In ${int(all)} visits people came to the sign-in page straight from the cart, and in ${int(all - on)} of these they did not reach the name and address form. We do not know why; some may only have wanted to sign in.`,
    `For the form: with the same 7% it brings more money, ${usd(form.gain_per_week)} a week instead of ${usd(sign.gain_per_week)}, and shows it sooner, after ${form.weeks} weeks instead of ${sign.weeks}. More of its visitors buy within 7 days: ${pct(user("information form"))} against ${pct(user("sign-in page"))}.`,
    `For the sign-in page: this step can be removed, but an address form can only be shortened. The form would have to keep ${pct(form.share_of_leavers, 0)} of the people who leave there, the sign-in page ${pct(sign.share_of_leavers, 0)}. With the same safety limit of 3.5 buyers per 100 people, the form also needs longer in total: ${weeks("information form")} weeks instead of ${weeks("sign-in page")}.`,
    "If checkout without an account already exists, a shorter form is the next idea to test."]);
  list($("plan"), [
    `The test compares two groups of ${int(a.per_group)} users. With the average traffic of 26 November to 18 January it would take ${b.weeks_for_planned_sample} weeks instead of ${a.weeks}, plus the same two extra weeks.`,
    "At the end, keep the new page only if clearly more people reach the form, purchases stay above your safety limit, and neither sales nor visits to the payment page clearly fell. Otherwise go back to the old page.",
    `It counts users, not visits. After Christmas ${pct(a.baseline)} of users reached the form. In the full period it is ${pct(on / all, 0)} of visits.`,
    `The ${int(all)} visits to the sign-in page are more than "Began checkout" in the steps below, because those count only visits with a recorded product view. Without that condition, ${int(full.sessions_going_on)} visits went from cart to checkout.`]);
  const v = data["62_product_view_recording"].filter(r => r.view_recorded === "False"), dino = v.find(r => r.dino_page === "True").sessions, w = data["62_product_view_recording"], count = k => w.reduce((t, r) => t + r[k], 0);
  const main = data.funnel_rates.find(r => r.dimension === "all" && r.from_step === "view" && r.to_step === "cart");
  $("missing-views").textContent = `The 95% interval of the ${pct(main.rate)} that go on to the cart is ${pct(main.low)} to ${pct(main.high)}. Another ${int(v.reduce((t, r) => t + r.sessions, 0))} visits opened a product page, but the view was not recorded. ${int(dino)} of them opened the page of one T-shirt, almost always nothing else. With them, ${pct(count("cart") / count("sessions"))} of product page visits go on to the cart instead of 26%. The 26% is good for comparing steps, but the true share may be lower.`;
}

function place() {
  const links = [...document.querySelectorAll("nav a")], atEnd = scrollY > 0 && scrollY + innerHeight >= document.documentElement.scrollHeight - 2;
  const current = atEnd ? links.at(-1) : links.filter(a => document.querySelector(a.hash).getBoundingClientRect().top <= innerHeight / 3).at(-1) || links[0];
  for (const a of links) a === current ? a.setAttribute("aria-current", "true") : a.removeAttribute("aria-current");
}
const fixed = () => { stream(); risk(); automated(); cohorts(); channels(); };
function start() {
  document.documentElement.classList.add("ready"); // shows the parts that need the data, so that the charts can measure their width
  metricButtons(); readAddress(); texts(); sql(); fixed(); filtered(); place();
  addEventListener("scroll", place, { passive: true });
  $("filters").addEventListener("input", changed);
  $("filters").addEventListener("submit", e => e.preventDefault());
  $("metrics").addEventListener("input", filtered);
  $("reset-filters").addEventListener("click", () => { $("filters").reset(); filtered(); $("period").focus(); });
  $("channel-details").addEventListener("toggle", channels);
  let last = innerWidth;
  addEventListener("resize", () => { if (innerWidth !== last) { last = innerWidth; fixed(); filtered(); } });
  addEventListener("beforeprint", () => stream(700)); // on paper the stream runs down the page
  addEventListener("afterprint", () => stream());
}
try {
  start();
} catch (error) {
  document.documentElement.classList.remove("ready"); // the message in the page says what to do
  console.error(error);
}
