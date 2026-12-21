// Reads the saved CSV files (dashboard_data.js holds their unchanged text) and draws the page. No libraries.
"use strict";

const $ = id => document.getElementById(id);
const parse = text => {
  const [head, ...lines] = text.trim().split(/\r?\n/).map(l => (l.match(/("([^"]*)"|[^,]*)(,|$)/g) || []).slice(0, l.split(/,(?=(?:[^"]*"[^"]*")*[^"]*$)/).length).map(c => c.replace(/,$/, "").replace(/^"|"$/g, "")));
  return lines.map(l => Object.fromEntries(head.map((h, i) => [h, l[i] !== "" && !isNaN(l[i]) ? +l[i] : l[i]])));
};
const data = Object.fromEntries(Object.entries(window.CSV).map(([k, v]) => [k, parse(v)]));
const int = v => Math.round(v).toLocaleString("en-US");
const pct = (v, d = 1) => isFinite(v) ? (100 * v).toFixed(d) + "%" : "no data";
const usd = (v, d = 0) => isFinite(v) ? "$" + v.toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }) : "no data";
const toDate = d => new Date(Date.UTC(+String(d).slice(0, 4), +String(d).slice(4, 6) - 1, +String(d).slice(6)));
const show = (d, year) => toDate(d).toLocaleDateString("en-GB", { day: "numeric", month: year ? "long" : "short", ...(year && { year: "numeric" }), timeZone: "UTC" });
const range = (a, b, year) => a === b ? show(a, year) : `${show(a, year)} to ${show(b, year)}`;
const COLUMNS = ["sessions", "product_view", "cart", "checkout", "payment", "purchase", "buying_sessions", "orders", "revenue"];
const STEPS = [["product_view", "Product view recorded"], ["cart", "Reached the cart"], ["checkout", "Began checkout"], ["payment", "Entered payment"], ["purchase", "Bought"]];
const COLOUR = { all: "var(--all)", new: "var(--new)", returning: "var(--returning)" };
const NAME = { all: "All visitors", new: "New visitors", returning: "Returning visitors" };

const sum = rows => Object.fromEntries(COLUMNS.map(c => [c, rows.reduce((t, r) => t + r[c], 0)]));

// ---- small drawing helpers ----
const NS = "http://www.w3.org/2000/svg";
function svg(box, height, label) {
  box.replaceChildren();
  const width = Math.max(box.clientWidth, 260), el = document.createElementNS(NS, "svg");
  el.setAttribute("viewBox", `0 0 ${width} ${height}`);
  el.setAttribute("height", height);
  el.setAttribute("role", "img");
  el.setAttribute("aria-label", label);
  box.append(el);
  const add = (tag, attrs, text) => {
    const n = document.createElementNS(NS, tag);
    for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
    if (text !== undefined) n.textContent = text;
    el.append(n);
    return n;
  };
  return { width, add };
}
function tip(node, text) {
  const t = $("tip");
  const move = e => {
    t.textContent = text; t.hidden = false;
    const r = node.getBoundingClientRect(), x = e.clientX ?? r.left + r.width / 2, y = e.clientY ?? r.top;
    t.style.left = Math.max(8, Math.min(x + 12, innerWidth - t.offsetWidth - 8)) + "px";
    t.style.top = Math.max(8, y - t.offsetHeight - 12) + "px";
  };
  node.setAttribute("tabindex", "0");
  node.setAttribute("aria-label", text.replace(/\n/g, ", "));
  node.addEventListener("pointermove", move);
  node.addEventListener("pointerdown", move);
  node.addEventListener("focus", () => move({}));
  for (const e of ["pointerleave", "blur"]) node.addEventListener(e, () => { t.hidden = true; });
}
const barRight = (x, y, w, h) => { const r = Math.min(4, w); return `M${x},${y}h${w - r}q${r},0 ${r},${r}v${h - 2 * r}q0,${r} ${-r},${r}h${r - w}z`; };
const barUp = (x, y, w, h) => { const r = Math.min(4, h); return `M${x},${y + h}v${r - h}q0,${-r} ${r},${-r}h${w - 2 * r}q${r},0 ${r},${r}v${h - r}z`; };
function table(box, head, rows) {
  const t = document.createElement("table"), line = (cells, tag) => {
    const tr = document.createElement("tr");
    for (const c of cells) { const n = document.createElement(tag); n.textContent = c; tr.append(n); }
    return tr;
  };
  const h = document.createElement("thead"), b = document.createElement("tbody");
  h.append(line(head, "th")); b.append(...rows.map(r => line(r, "td"))); t.append(h, b);
  box.replaceChildren(t);
}
function legend(box, items) {
  box.replaceChildren(...items.map(([name, colour]) => {
    const s = document.createElement("span"), i = document.createElement("i");
    i.style.background = colour; s.append(i, name); return s;
  }));
}
const list = (box, items) => box.replaceChildren(...items.map(t => { const li = document.createElement("li"); li.textContent = t; return li; }));
function ticks(max, count = 4) {
  const raw = max / count, p = 10 ** Math.floor(Math.log10(raw)), step = [1, 2, 2.5, 5, 10].map(m => m * p).find(s => s >= raw);
  return Array.from({ length: Math.ceil(max / step - 1e-9) + 1 }, (_, i) => i * step);
}

// ---- parts that follow the filters ----
function selection() {
  const own = $("period").value === "custom";
  document.querySelectorAll(".own").forEach(n => { n.hidden = !own; });
  let [from, to] = own ? [$("from").value, $("to").value].map(v => +v.replace(/-/g, "")) : $("period").value.split("-").map(Number);
  from = Math.max(from || 20201126, 20201126); to = Math.min(to || 20210125, 20210125);
  if (from > to) [from, to] = [to, from];
  const days = data["60_daily_funnel"].filter(r => r.day >= from && r.day <= to && ($("scripted").checked || r.scripted === "False"));
  return { from, to, who: $("visitor").value, days, rows: days.filter(r => $("visitor").value === "all" || r.visitor === $("visitor").value) };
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
function tiles(t) {
  const items = [["Visits", int(t.sessions)], ["Visits that buy", int(t.buying_sessions)], ["Buying rate", pct(t.buying_sessions / t.sessions, 2)], ["Orders", int(t.orders)], ["Revenue", usd(t.revenue)], ["Average order", usd(t.revenue / t.orders, 2)]];
  $("tiles").replaceChildren(...items.map(([k, v]) => {
    const d = document.createElement("div"), a = document.createElement("span"), b = document.createElement("strong");
    d.className = "tile"; a.textContent = k; b.textContent = v; d.append(a, b); return d;
  }));
}
function funnel(t, who) {
  $("funnel-title").textContent = `${pct(t.cart / t.product_view, 0)} of visits with a product view go on to the cart, ${pct(t.purchase / t.product_view, 0)} end with a purchase`;
  $("funnel-note").textContent = `In total ${int(t.buying_sessions)} visits ended with a purchase; ${int(t.purchase)} of them followed this exact path. The others added products from a list or have no recorded product view.`;
  const row = 52, { width, add } = svg($("funnel"), STEPS.length * row + 4, "Funnel from product view to purchase"), narrow = width < 560;
  const left = narrow ? 0 : 190, room = width - left - 64, max = t.product_view || 1;
  STEPS.forEach(([key, label], i) => {
    const y = i * row + 4, w = Math.max(room * t[key] / max, 1), before = i ? t[STEPS[i - 1][0]] : null;
    const share = i ? `${pct(t[key] / before)} of the step before` : "";
    if (narrow) add("text", { x: 0, y: y + 13 }, share ? `${label}: ${share}` : label);
    else { add("text", { x: left - 12, y: y + (share ? 16 : 24), "text-anchor": "end", class: "value" }, label); if (share) add("text", { x: left - 12, y: y + 33, "text-anchor": "end" }, share); }
    const top = narrow ? y + 20 : y + 8;
    add("path", { d: barRight(left, top, w, 22), fill: COLOUR[who] });
    add("text", { x: left + w + 8, y: top + 16, class: "value" }, int(t[key]));
    tip(add("rect", { x: 0, y, width, height: row - 4, class: "hit" }), `${label}\n${int(t[key])} visits` + (share ? `\n${share}` : ""));
  });
  table($("funnel-table"), ["Step", "Visits", "Of the step before"], STEPS.map(([k, l], i) => [l, int(t[k]), i ? pct(t[k] / t[STEPS[i - 1][0]]) : ""]));
}
function frame(box, label, top, height, format, count) {
  const { width, add } = svg(box, height, label), left = 52, right = 14, bottom = height - 28, up = 22;
  const marks = ticks(top || 1), max = marks.at(-1), y = v => bottom - (bottom - up) * v / max, slot = (width - left - right) / count;
  for (const m of marks) {
    add("line", { x1: left, x2: width - right, y1: y(m), y2: y(m), stroke: m ? "var(--grid)" : "var(--axis)" });
    add("text", { x: left - 8, y: y(m) + 4, "text-anchor": "end" }, format(m));
  }
  return { add, y, slot, bottom, up, x: i => left + slot * (i + 0.5) };
}
function xLabels(f, w) {
  const every = Math.ceil(52 / f.slot);
  w.forEach((k, i) => { if (i % every === 0) f.add("text", { x: f.x(i), y: f.bottom + 20, "text-anchor": "middle" }, show(k.first)); });
}
const span = k => `${range(k.first, k.last)} (${k.days} ${k.days === 1 ? "day" : "days"})`;
function rate(s) {
  const groups = s.who === "all" ? ["all", "new", "returning"] : [s.who];
  const series = groups.map(g => ({ g, w: weeks(s.days.filter(r => g === "all" || r.visitor === g)) })), w = series[0].w;
  const top = Math.max(...series.flatMap(k => k.w.map(r => r.buying_sessions / r.sessions || 0)));
  const whole = w.filter(r => r.days === 7 && r.sessions), lowest = (whole.length ? whole : w).reduce((a, b) => b.buying_sessions / b.sessions < a.buying_sessions / a.sessions ? b : a);
  $("rate-title").textContent = whole.length > 1 ? `The share of visits that buy was lowest from ${range(lowest.first, lowest.last)}` : "Visits that buy, by week";
  $("rate-note").textContent = "Visits with a purchase as a share of all visits. The first and last week can be shorter; the title compares full weeks only.";
  legend($("rate-legend"), groups.map(g => [NAME[g], COLOUR[g]]));
  const f = frame($("rate"), "Buying rate by week", top, 260, v => pct(v, top < 0.02 ? 1 : 0), w.length);
  for (const { g, w } of series) {
    const p = w.map((r, i) => [f.x(i), f.y(r.buying_sessions / r.sessions || 0)]);
    f.add("path", { d: "M" + p.map(q => q.join(",")).join("L"), fill: "none", stroke: COLOUR[g], "stroke-width": 2, "stroke-linejoin": "round" });
    for (const [x, y] of p) f.add("circle", { cx: x, cy: y, r: 4.5, fill: COLOUR[g], stroke: "var(--surface)", "stroke-width": 2 });
  }
  const at = (k, i) => pct(k.w[i].buying_sessions / k.w[i].sessions, 2);
  w.forEach((r, i) => tip(f.add("rect", { x: f.x(i) - f.slot / 2, y: f.up, width: f.slot, height: f.bottom - f.up, class: "hit" }), `${span(r)}\n` + series.map(k => `${at(k, i)} ${NAME[k.g].toLowerCase()}`).join("\n")));
  xLabels(f, w);
  table($("rate-table"), ["Days", ...groups.map(g => NAME[g])], w.map((r, i) => [`${range(r.first, r.last)}`, ...series.map(k => at(k, i))]));
}
function revenue(rows, who) {
  const w = weeks(rows), top = Math.max(...w.map(r => r.revenue / r.days));
  const whole = w.filter(r => r.days === 7), best = (whole.length ? whole : w).reduce((a, b) => b.revenue / b.days > a.revenue / a.days ? b : a);
  $("revenue-title").textContent = whole.length > 1 ? `Revenue per day was highest from ${range(best.first, best.last)}` : "Revenue per day";
  const f = frame($("revenue"), "Revenue per day by week", top, 260, v => usd(v), w.length), bar = Math.min(24, f.slot - 4);
  w.forEach((r, i) => {
    const v = r.revenue / r.days, h = f.bottom - f.y(v);
    if (h > 0.5) f.add("path", { d: barUp(f.x(i) - bar / 2, f.y(v), bar, h), fill: COLOUR[who] });
    tip(f.add("rect", { x: f.x(i) - f.slot / 2, y: f.up, width: f.slot, height: f.bottom - f.up, class: "hit" }), `${span(r)}\n${usd(v)} a day\n${usd(r.revenue)} in total`);
  });
  xLabels(f, w);
  table($("revenue-table"), ["Days", "Per day", "Total"], w.map(r => [`${range(r.first, r.last)}`, usd(r.revenue / r.days), usd(r.revenue)]));
}
function filtered() {
  const s = selection(), t = sum(s.rows);
  $("selection").textContent = `${range(s.from, s.to, true)}, ${NAME[s.who].toLowerCase()}, traffic that looks automated ${$("scripted").checked ? "included" : "left out"}.`;
  $("missing-views").hidden = s.from !== 20201126 || s.to !== 20210125 || s.who !== "all" || $("scripted").checked;
  const typed = ["from", "to"].map(k => +$(k).value.replace(/-/g, "")), changed = $("period").value === "custom" && (typed[0] !== s.from || typed[1] !== s.to);
  $("date-note").hidden = !changed;
  $("date-note").textContent = "Your dates were changed: the data covers 26 November to 25 January, and the earlier date comes first.";
  tiles(t); funnel(t, s.who); rate(s); revenue(s.rows, s.who);
}

// ---- fixed parts ----
function automated() {
  const [raw, clean] = data.rule_effect, pairs = [["view_to_cart", "Product view to cart"], ["cart_to_checkout", "Cart to checkout"], ["checkout_to_payment", "Checkout to payment"], ["payment_to_purchase", "Payment to purchase"]];
  legend($("auto-legend"), [["All traffic", "var(--raw)"], ["Without traffic that looks automated", "var(--all)"]]);
  const row = 66, { width, add } = svg($("auto"), pairs.length * row, "Step rates with and without traffic that looks automated"), narrow = width < 560, left = narrow ? 0 : 170, room = width - left - 60;
  pairs.forEach(([key, label], i) => {
    const y = i * row;
    add("text", narrow ? { x: 0, y: y + 14 } : { x: left - 12, y: y + 34, "text-anchor": "end", class: "value" }, label);
    [[raw, "var(--raw)", "all traffic"], [clean, "var(--all)", "without traffic that looks automated"]].forEach(([r, colour, name], k) => {
      const top = y + (narrow ? 20 : 10) + k * 20, w = room * r[key];
      add("path", { d: barRight(left, top, w, 18), fill: colour });
      add("text", { x: left + w + 8, y: top + 14, class: "value" }, pct(r[key]));
      tip(add("rect", { x: left, y: top - 1, width: width - left, height: 20, class: "hit" }), `${label}\n${pct(r[key])} ${name}`);
    });
  });
  const cost = data.rule_cost.map(r => r.normal_first_sessions), n = data.scripted_totals[0].users;
  $("auto-text").textContent = `Many first visits opened the page of the same cap and repeated the same long paths. This looks automated, but the data cannot prove it, and it may be more than one program. Every user whose first visit opened that page up to 15 December is left out, ${int(n)} in total. This probably also removes ${int(Math.min(...cost))} to ${int(Math.max(...cost))} normal visitors: three ways to estimate it give different numbers. ` +
    `Revenue in the 61 days is ${usd(raw.revenue_61_days)} with this traffic and ${usd(clean.revenue_61_days)} without it.`;
  table($("auto-table"), ["Step", "All traffic", "Without traffic that looks automated"], pairs.map(([k, l]) => [l, pct(raw[k]), pct(clean[k])]));
}
function cohorts() {
  const rows = data.retention_weekly.filter(r => r.cohort_week_start >= "2020-11-02" && r.week <= 6), max = Math.max(...rows.map(r => r.retention)), starts = [...new Set(rows.map(r => r.cohort_week_start))];
  const name = s => show(s.replace(/-/g, ""));
  table($("cohorts"), ["First visit in week of", "New users", ...[1, 2, 3, 4, 5, 6].map(w => "Week " + w)], starts.map(s => {
    const k = rows.filter(r => r.cohort_week_start === s);
    return [name(s), int(k[0].new_users), ...[1, 2, 3, 4, 5, 6].map(w => { const c = k.find(r => r.week === w); return c ? pct(c.retention) : ""; })];
  }));
  [...$("cohorts").querySelectorAll("tbody tr")].forEach((tr, i) => [...tr.cells].slice(2).forEach((td, w) => {
    const c = rows.find(r => r.cohort_week_start === starts[i] && r.week === w + 1);
    if (c) td.style.background = `rgba(var(--heat),${(0.55 * c.retention / max).toFixed(3)})`;
  }));
}
function channels() {
  const c = data.channels.filter(r => r.rule === "channel").map(r => ({ ...r, channel: r.channel === "Unattributable" ? "Hidden source" : r.channel })).sort((a, b) => b.users - a.users), row = 46;
  const { width, add } = svg($("channels"), c.length * row + 28, "Conversion by channel label with intervals"), left = 112, room = width - left - 20, x = v => left + room * v / 0.02, end = c.length * row;
  for (const v of [0, 0.005, 0.01, 0.015, 0.02]) { add("line", { x1: x(v), x2: x(v), y1: 0, y2: end, stroke: v ? "var(--grid)" : "var(--axis)" }); add("text", { x: x(v), y: end + 20, "text-anchor": "middle" }, pct(v)); }
  c.forEach((r, i) => {
    const y = i * row + 28;
    add("text", { x: left - 12, y: y + 4, "text-anchor": "end", class: "value" }, r.channel);
    add("line", { x1: x(r.conversion_low), x2: x(r.conversion_high), y1: y, y2: y, stroke: "var(--all)", "stroke-width": 2 });
    add("circle", { cx: x(r.conversion), cy: y, r: 4, fill: "var(--all)" });
    add("text", { x: x(r.conversion), y: y - 11, "text-anchor": "middle", class: "value" }, pct(r.conversion, 2));
    tip(add("rect", { x: left, y: i * row, width: room, height: row, class: "hit" }), `${r.channel}\n${pct(r.conversion, 2)} of ${int(r.users)} users\nInterval ${pct(r.conversion_low, 2)} to ${pct(r.conversion_high, 2)}`);
  });
  table($("channels-table"), ["Label", "Users", "With an order", "Interval"], c.map(r => [r.channel, int(r.users), pct(r.conversion, 2), `${pct(r.conversion_low, 2)} to ${pct(r.conversion_high, 2)}`]));
}
function texts() {
  const paid = data.label_channel_click_id.find(r => r.value === "Paid search"), zh = c => data.label_country_language.find(r => r.country === c).zh;
  list($("label-evidence"), [
    `Visits that came from a click on a Google ad should be labelled paid search. Only ${pct(paid.share_with_click_id, 2)} are, the same as for visits without an ad click (${pct(paid.share_without_click_id, 2)}).`,
    `Browsers labelled China use Chinese about as often as browsers labelled Germany: ${pct(zh("China"))} against ${pct(zh("Germany"))}.`,
    "The visits that look automated have the same mix of channels, countries and devices as everyone else. That would be a surprise if they came from one source."]);
  const seen = data["66_labels_and_first_visit"].filter(r => r.label === "channel"), k = (v, n) => seen.find(r => r.value === v && r.has_first_visit === n), rate = (v, n) => k(v, n).buyers / k(v, n).users;
  const before = v => k(v, "False").users / (k(v, "False").users + k(v, "True").users);
  $("channel-text").textContent = `The named channels are almost equal, but that does not mean that they work equally well: the labels fail the checks described above. The group with a hidden source is higher mainly because it holds more browsers that were seen before (${pct(before("Unattributable"))} against ${pct(before("Organic search"))} for organic search). Among new browsers it is ${pct(rate("Unattributable", "True"), 2)} against ${pct(rate("Organic search", "True"), 2)}.`;
  const [a, b] = data.test_design, s = data["58_signin_context"].filter(r => r.page_before === "basket"), all = s.reduce((t, r) => t + r.sessions, 0), on = s.reduce((t, r) => t + r.info_later, 0);
  const safe = data.test_safety_rule.find(r => r.case === "cautious" && r.true_effect === "no effect"), full = data.opportunity.find(r => r.leak === "cart to checkout"), value = data.test_expected_value.find(r => r.case === "cautious");
  const first = data["63_signin_to_form_by_visitor"].find(r => r.visitor === "new"), user = k => data.test_candidates.find(r => r.candidate === k && r.period === "full").purchase_rate;
  const same = k => data.test_first_choice.find(r => r.candidate === k && r.case === "cautious" && r.assumption === "7% lift"), limits = data.test_limits.filter(r => r.candidate === "sign-in page" && r.case === "cautious");
  $("guest-signs").textContent = `The data suggests that they may: of ${int(first.sessions)} first visits that came from the cart to the sign-in page, ${int(first.straight_to_form)} went straight on to the name and address form.`;
  $("money").textContent = `If the test succeeds, about ${usd(a.extra_revenue_per_week)} more sales a week with the lower traffic seen after Christmas, or ${usd(b.extra_revenue_per_week)} with the average of 26 November to 18 January. ` +
    `This assumes that 7% more people reach the name and address form (after Christmas ${pct(a.target_rate)} of users instead of ${pct(a.baseline)}) and that the extra people buy half as often as others. 7% is not a forecast. It is the smallest rise that this test can reliably show.`;
  $("cost-limit").textContent = `Spend at most ${usd(value.three_months_80_percent)} times your profit margin. With a margin of 40%, for example, that is ${usd(0.4 * value.three_months_80_percent)}. ${usd(value.three_months_80_percent)} is three months of extra sales after a success, with 1 in 5 users kept on the old page. ` +
    `Even if the 7% is real, only ${pct(value.chance_of_rollout, 0)} of such tests end with the new page in use, so the expected value is about ${usd(value.expected_value)}.`;
  $("safety-short").textContent = `You hope to gain ${usd(a.extra_revenue_per_week)} a week, but a loss of almost ${usd(safe.revenue_per_week_at_limit)} a week could go unseen.`;
  $("length").textContent = `The test takes ${a.weeks + 2} weeks: one week in which both groups see the old page, ${a.weeks} weeks of test and one week of waiting for late purchases. It does not fit in next quarter.`;
  $("safety-people").textContent = `Of 100 people who come from the cart to the sign-in page, about ${Math.round(100 * safe.purchase_rate)} buy within 7 days today. The test only notices a fall to about ${Math.round(100 * (safe.purchase_rate - 0.035))}. That is why 1 in 5 users would stay on the old page for another three months, to compare their purchases.`;
  table($("limits-table"), ["Loss a week you accept", "Fall in buyers per 100 people", "Weeks of test"], limits.filter(r => r.limit_points >= 0.02 && r.limit_points <= 0.035).map(r => [usd(r.loss_per_week_at_limit), String(+(100 * r.limit_points).toFixed(1)), int(r.weeks)]));
  const weeks = k => data.test_limits.find(r => r.candidate === k && r.case === "cautious" && r.limit_points === 0.035).weeks;
  const sign = same("sign-in page"), form = same("information form");
  list($("choice"), [
    `It is a close choice. In ${int(all)} visits people came to the sign-in page straight from the cart, and in ${int(all - on)} of these they did not reach the name and address form. We do not know why. Some may only have wanted to sign in.`,
    `For the form: with the same 7% it brings more money, ${usd(form.gain_per_week)} a week instead of ${usd(sign.gain_per_week)}, and shows it sooner, after ${form.weeks} weeks instead of ${sign.weeks}. More of its visitors buy within 7 days: ${pct(user("information form"))} against ${pct(user("sign-in page"))}.`,
    `For the sign-in page: this step can be removed, but an address form can only be shortened. The form would have to keep ${pct(form.share_of_leavers, 0)} of the people who leave there, the sign-in page ${pct(sign.share_of_leavers, 0)}. With the same safety limit of 3.5 buyers per 100 people, the form also needs longer in total: ${weeks("information form")} weeks instead of ${weeks("sign-in page")}.`,
    "If checkout without an account already exists, a shorter form is the next idea to test."]);
  list($("plan"), [
    `The test compares two groups of ${int(a.per_group)} users. With the average traffic of 26 November to 18 January it would take ${b.weeks_for_planned_sample} weeks instead of ${a.weeks}, plus the same two extra weeks.`,
    "At the end, keep the new page only if clearly more people reach the form, purchases stay above your safety limit, and neither sales nor visits to the payment page clearly fell. Otherwise go back to the old page.",
    `It counts users, not visits. After Christmas ${pct(a.baseline)} of users reached the form. In the full period it is ${pct(on / all, 0)} of visits.`,
    `The ${int(all)} visits to the sign-in page are more than "Began checkout" in the chart above, because the chart counts only visits with a recorded product view. Without that condition, ${int(full.sessions_going_on)} visits went from cart to checkout.`]);
  const v = data["62_product_view_recording"].filter(r => r.view_recorded === "False"), dino = v.find(r => r.dino_page === "True").sessions, w = data["62_product_view_recording"], count = k => w.reduce((t, r) => t + r[k], 0);
  $("missing-views").textContent = `All 61 days: another ${int(v.reduce((t, r) => t + r.sessions, 0))} visits opened a product page, but the view was not recorded. ${int(dino)} of them opened the page of one T-shirt, almost always nothing else. With them, ${pct(count("cart") / count("sessions"))} of product page visits go on to the cart instead of 26%. Use the 26% to compare steps; the true share may be lower.`;
}

const fixed = () => { automated(); cohorts(); channels(); };
texts(); fixed(); filtered();
$("filters").addEventListener("input", filtered);
$("filters").addEventListener("submit", e => e.preventDefault());
let last = innerWidth;
addEventListener("resize", () => { if (innerWidth !== last) { last = innerWidth; fixed(); filtered(); } });
