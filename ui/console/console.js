// The Orbit console: the script of the page (part of the FRONT END), from 'The Orbit console'.
//
// JavaScript is the language browsers run. This script makes the page react:
//   1. the three tab buttons show one panel and hide the others;
//   2. the status line asks the back end which parts are ready (GET /api/status);
//   3. each form, when sent, asks the back end with a JSON request (fetch), shows a waiting
//      line with a clock while the answer is on its way, and then draws the answer, or the
//      error message the back end sent;
//   4. the late-delivery tab can load real orders and fill the form with one of them;
//   5. the tab Numbers shows the key numbers of the semantic layer (GET /api/numbers), each
//      with its definition and the SQL that computed it ('Define a number once: the
//      semantic layer').
//
// Words used below:
//   DOM          the page as the browser keeps it in memory: a tree of elements that a
//                script can read and change
//   fetch        the browser's function that sends an HTTP request and waits for the answer
//   async/await  as in Python: `await fetch(...)` pauses this function until the answer is
//                there, while the page stays usable
//   textContent  sets the TEXT of an element. Everything that comes from the server goes in
//                this way, never as HTML (innerHTML): a model's answer that contains
//                "<script>" is then shown as those characters, never run as code.
"use strict";

// ------------------------------------------------------------------------ small helpers

// el("p", {class: "note"}, "text", child, ...): a new element with attributes and children.
// Strings become text (textContent), so nothing from the server is ever read as HTML.
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
  for (const child of children.flat()) {
    if (child === null || child === undefined || child === "") continue;
    node.append(typeof child === "string" || typeof child === "number" ? String(child) : child);
  }
  return node;
}

// Ask the back end. body = null sends GET, an object sends POST with JSON.
// Returns {ok, status, data, ms, timing}: data is the JSON answer (or an error made here),
// ms the time the browser waited, timing the Server-Timing header (the late-delivery tab).
async function callApi(path, body = null) {
  const started = performance.now();
  const options = body === null ? {} : {
    method: "POST",
    headers: {"Content-Type": "application/json"},
    body: JSON.stringify(body),
  };
  let response;
  try {
    response = await fetch(path, options);
  } catch (error) {  // no answer at all: the console itself is down, or the network
    return {ok: false, status: 0, data: {error: `the console does not answer (${error})`},
            ms: performance.now() - started, timing: null};
  }
  let data;
  try {
    data = await response.json();
  } catch {
    data = {error: `the server answered ${response.status} without JSON`};
  }
  return {ok: response.ok, status: response.status, data,
          ms: performance.now() - started, timing: response.headers.get("server-timing")};
}

// The error of a failed answer, in words. 422 (the request broke the form) comes from
// FastAPI as a list under "detail"; our own errors come as {"error": ..., "part": ...}.
function errorText(result) {
  const data = result.data || {};
  if (Array.isArray(data.detail)) {
    return data.detail.map((d) => `${(d.loc || []).slice(1).join(".")}: ${d.msg}`).join("; ");
  }
  return data.error || data.detail || `status ${result.status}`;
}

function showError(out, result) {
  out.replaceChildren(el("p", {class: "error", role: "alert"},
    `Error (status ${result.status}): ${errorText(result)}`));
}

// The waiting state: the button is disabled, the answer area says what is happening and
// counts the seconds. Returns the function that ends it.
function startWaiting(out, button, what) {
  const line = el("p", {class: "waiting"}, `${what}... 0 s`);
  const started = Date.now();
  const timer = setInterval(() => {
    line.textContent = `${what}... ${Math.round((Date.now() - started) / 1000)} s`;
  }, 1000);
  button.disabled = true;
  out.setAttribute("aria-busy", "true");
  out.replaceChildren(line);
  return () => {
    clearInterval(timer);
    button.disabled = false;
    out.removeAttribute("aria-busy");
  };
}

const seconds = (ms) => `${(ms / 1000).toFixed(1)} s`;

// ----------------------------------------------------------------------------- the tabs

const TABS = ["handbook", "data", "delivery", "numbers"];

function showTab(name) {
  for (const tab of TABS) {
    const open = tab === name;
    const button = document.getElementById(`tab-${tab}`);
    button.setAttribute("aria-selected", String(open));
    button.tabIndex = open ? 0 : -1;  // Tab key reaches only the open tab; arrows move
    document.getElementById(`panel-${tab}`).hidden = !open;
  }
  history.replaceState(null, "", `#${name}`);  // the address remembers the tab
}

for (const tab of TABS) {
  const button = document.getElementById(`tab-${tab}`);
  button.addEventListener("click", () => showTab(tab));
  button.addEventListener("keydown", (event) => {  // left and right arrows switch tabs
    const step = {ArrowRight: 1, ArrowLeft: -1}[event.key];
    if (!step) return;
    const next = TABS[(TABS.indexOf(tab) + step + TABS.length) % TABS.length];
    showTab(next);
    document.getElementById(`tab-${next}`).focus();
  });
}

// "Try:" buttons put their question into the input.
for (const button of document.querySelectorAll("button.example")) {
  button.addEventListener("click", () => {
    const input = document.getElementById(button.dataset.for);
    input.value = button.textContent;
    input.focus();
  });
}

// ---------------------------------------------------------------------- the status line

const PART_NAMES = {handbook: "Handbook", data: "Data", delivery: "Late deliveries"};

async function loadStatus() {
  const box = document.getElementById("status");
  const result = await callApi("/api/status");
  if (!result.ok) {
    box.replaceChildren(el("span", {class: "bad"}, `Status unknown: ${errorText(result)}`));
    return;
  }
  const s = result.data;
  const items = Object.entries(s.parts).map(([part, record]) => el("li", {},
    el("span", {class: record.state === "ready" ? "good" : "bad"},
      `${PART_NAMES[part] || part}: ${record.state}`),
    record.detail ? ` (${record.detail})` : ""));
  items.push(el("li", {}, el("span", {class: s.llm_server.answers ? "good" : "bad"},
    `Language model: ${s.llm_server.answers ? "answers" : "does not answer"}`),
    ` (${s.llm_server.address}: ${s.llm_server.detail})`));
  items.push(el("li", {}, el("span", {class: s.database.answers ? "good" : "bad"},
    `Database: ${s.database.answers ? "answers" : "does not answer"}`),
    ` (${s.database.detail})`));
  box.replaceChildren(el("details", {},
    el("summary", {}, items.map((li) => li.firstChild.textContent).join(" · ")),
    el("ul", {}, items),
    el("p", {}, `Console started ${s.started_at || "?"} in ${s.start_seconds ?? "?"} s.`)));
}

// ------------------------------------------------------------------- tab 1: the handbook

function drawHandbook(out, reply, ms) {
  const parts = [el("p", {class: "answer"}, reply.answer)];
  if (reply.abstained) {
    parts.push(el("p", {class: "note"}, "The assistant did not find the answer in the handbook."));
  }
  if (reply.invented.length) {
    parts.push(el("p", {class: "warn"},
      `It cites ${reply.invented.join(", ")}, which it was NOT given: do not trust that part.`));
  }
  for (const sentence of reply.uncited) {
    parts.push(el("p", {class: "warn"}, `No source for: "${sentence}"`));
  }
  // Every piece of the handbook the model read, the cited ones marked; open one to check it.
  const sources = reply.sources.map((s) => el("details", {},
    el("summary", {}, `${s.cited ? "cited " : ""}[${s.label}] ${s.page} · ${s.section}`,
      el("span", {class: "small"}, ` (search rank ${s.rank}, cosine ${s.score})`)),
    el("pre", {}, s.text)));
  parts.push(el("h3", {}, `What it read (${reply.sources.length} pieces of the handbook)`),
    ...sources);
  const model = reply.seconds.generate ?? 0;
  parts.push(el("p", {class: "small"},
    `Answered in ${seconds(ms)} (the model ${model.toFixed(1)} s, search ` +
    `${((reply.seconds.search ?? 0) * 1000).toFixed(1)} ms); prompt ${reply.prompt_tokens} tokens.`));
  out.replaceChildren(...parts);
}

// ----------------------------------------------------------------------- tab 2: the data

// The chart, drawn from the chart specification and its points (both chosen by code on
// the server). Bars for up to 25 points; a single number; else the text drawing.
function drawChart(reply) {
  const spec = reply.chart;
  if (!spec || spec.type === "table") return null;
  const box = el("figure", {class: "chart"});
  box.append(el("figcaption", {}, spec.title || ""));
  const points = reply.chart_points;
  if (spec.type === "number" && points.length) {
    box.append(el("p", {class: "big"}, `${spec.y}: ${points[0].y.toLocaleString("en-US")}`));
  } else if (points.length && points.length <= 25) {
    const top = Math.max(...points.map((p) => Math.abs(p.y))) || 1;
    for (const p of points) {
      const label = p.series === null ? p.x : `${p.x} / ${p.series}`;
      const bar = el("span", {class: p.y < 0 ? "bar negative" : "bar"});
      bar.style.width = `${(Math.abs(p.y) / top) * 100}%`;
      box.append(el("div", {class: "row"}, el("span", {class: "label"}, label),
        el("span", {class: "track"}, bar), el("span", {class: "value"},
          p.y.toLocaleString("en-US"))));
    }
  } else if (reply.chart_text) {
    box.append(el("pre", {}, reply.chart_text));
  }
  box.append(el("p", {class: "small"}, `Chart specification (chosen by code): ${JSON.stringify(spec)}`));
  return box;
}

function drawTable(reply) {
  const head = el("tr", {}, reply.columns.map((c) => el("th", {scope: "col"}, c)));
  const rows = reply.rows.map((row) => el("tr", {}, row.map((v) => el("td", {}, v))));
  const shown = reply.rows.length < reply.row_count ? `, the first ${reply.rows.length} shown` : "";
  const cut = reply.truncated ? ", cut at the row limit (there are more)" : "";
  return el("table", {},
    el("caption", {}, `${reply.row_count} rows${shown}${cut}`),
    el("thead", {}, head), el("tbody", {}, rows));
}

function drawData(out, reply, ms) {
  const parts = [];
  for (const reading of reply.clarification.assumptions) {
    parts.push(el("p", {class: "note"}, `Read as: ${reading}`));
  }
  if (reply.status === "asked back") {  // nothing ran: the assistant asks first
    const c = reply.clarification;
    parts.push(el("p", {class: "answer"}, `Before I answer: ${c.question}`),
      el("ul", {}, c.options.map((o) => el("li", {}, o))),
      el("p", {class: "small"}, `Found by the ${c.source} (${c.kind}). Ask again with more detail.`));
    out.replaceChildren(...parts);
    return;
  }
  if (reply.status === "no answer") {
    parts.push(el("p", {class: "error"}, "No query ran. What was tried:"), el("pre", {}, reply.text));
    out.replaceChildren(...parts);
    return;
  }
  const stops = reply.checks.filter((c) => c.level === "stop");
  if (stops.length) {
    parts.push(el("p", {class: "error"}, "CHECK FIRST: do not use these numbers before a person has looked:"),
      el("ul", {}, stops.map((c) => el("li", {}, c.text))));
  } else if (reply.explanation) {
    parts.push(el("p", {class: "answer"}, reply.explanation));
  }
  if (reply.removed.length) {
    parts.push(el("p", {class: "small"},
      `${reply.removed.length} sentence(s) removed: their numbers were not in the table or the facts.`));
  }
  const chart = drawChart(reply);
  if (chart) parts.push(chart);
  parts.push(drawTable(reply));
  if (reply.facts.length) {
    parts.push(el("h3", {}, "Computed by code"), el("ul", {}, reply.facts.map((f) =>
      el("li", {}, `${f.label}: ${f.text}`, f.how ? el("span", {class: "small"}, ` (${f.how})`) : ""))));
  }
  const warns = reply.checks.filter((c) => c.level === "warn");
  if (warns.length) {
    parts.push(el("h3", {}, "Read with care"), el("ul", {}, warns.map((c) => el("li", {class: "warn"}, c.text))));
  }
  const p = reply.provenance;
  const period = p.first || p.end ? `${p.first || "the start"} to before ${p.end || "the end"}` : "no date filter: all the data";
  parts.push(el("h3", {}, "Where the numbers come from"), el("pre", {}, reply.sql), el("ul", {},
    el("li", {}, `tables: ${p.tables.join(", ") || "-"}`),
    el("li", {}, `period: ${period}`),
    el("li", {}, `filters: ${p.filters.join("; ") || "none"}`),
    p.definitions.map((d) => el("li", {}, `definition used: ${d}`)),
    el("li", {}, `query written in ${reply.tries} ${reply.tries === 1 ? "try" : "tries"}` +
      (reply.cached ? " (model replies from the cache: asked before)" : "")),
    reply.examples.length ? el("li", {}, `solved examples shown to the model: ${reply.examples.join(" | ")}`) : ""));
  const model = Object.entries(reply.seconds).map(([step, s]) => `${step} ${s} s`).join(", ");
  parts.push(el("p", {class: "small"}, `Answered in ${seconds(ms)}; the model: ${model || "not asked"}.`),
    el("details", {}, el("summary", {}, "The whole answer as text"), el("pre", {}, reply.text)));
  out.replaceChildren(...parts);
}

// The two assistants' forms work the same way: send the question, wait, draw.
function askForm(formId, outId, what, draw) {
  const form = document.getElementById(formId);
  const out = document.getElementById(outId);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();  // stay on the page: no old-style form submission
    const question = form.querySelector("input").value;
    const stop = startWaiting(out, form.querySelector("button"), what);
    const result = await callApi(form.dataset.api, {question});
    stop();
    if (result.ok) draw(out, result.data, result.ms);
    else showError(out, result);
    loadStatus();  // a part may have changed state (a first question builds the data part)
  });
}

askForm("form-handbook", "out-handbook", "The assistant is reading the handbook", drawHandbook);
askForm("form-data", "out-data", "The assistant is writing and checking a query", drawData);

// ---------------------------------------------------------- tab 3: the late-delivery model

let realOrders = {};  // order id -> what really happened, for the orders loaded below

// Fill the form with one order (the request body /predict takes).
function fillOrder(request) {
  document.getElementById("d-order-id").value = request.order_id || "";
  document.getElementById("d-customer").value = request.customer_zip;
  document.getElementById("d-time").value = request.purchase_time.slice(0, 19);
  document.getElementById("d-promised").value = request.promised_date;
  document.getElementById("d-items").value = request.items
    .map((i) => `${i.seller_zip} ${i.weight_g === null ? "?" : i.weight_g}`).join("\n");
}

document.getElementById("load-orders").addEventListener("click", async (event) => {
  const list = document.getElementById("orders");
  const stop = startWaiting(list, event.target, "Reading real orders from the database");
  const result = await callApi("/api/real-orders");
  stop();
  if (!result.ok) return showError(list, result);
  realOrders = {};
  const buttons = result.data.orders.map((o) => {
    realOrders[o.order_id] = {...o.really, seenInTraining: o.seen_in_training};
    const button = el("button", {type: "button", class: "order"},
      `${o.order_id.slice(0, 8)}... bought ${o.request.purchase_time.replace("T", " ")}, ` +
      `${o.request.items.length} item(s)`);
    button.addEventListener("click", () => fillOrder(o.request));
    return el("li", {}, button);
  });
  list.replaceChildren(el("p", {class: "small"},
    "Click one to put it into the form; what really happened appears with the answer."),
    el("ul", {class: "orders"}, buttons));
});

// The items text, one line per item: "01310 2500" or "01310 ?". A weight that is not a
// number is sent as written, so that the service refuses it with 422 and says why, instead
// of the page guessing.
function parseItems(text) {
  return text.split("\n").map((line) => line.trim()).filter(Boolean).map((line) => {
    const [zip, weight = "?"] = line.split(/\s+/);
    const grams = weight === "?" ? null : Number(weight);
    return {seller_zip: zip, weight_g: Number.isFinite(grams) || grams === null ? grams : weight};
  });
}

function drawPrediction(out, reply, result) {
  const percent = (reply.late_probability * 100).toFixed(1);
  const meter = el("span", {class: "bar"});
  meter.style.width = `${percent}%`;
  const inputs = reply.inputs;
  const show = (v, unit) => (v === null ? "unknown" : `${v.toLocaleString("en-US", {maximumFractionDigits: 1})} ${unit}`);
  const parts = [
    el("p", {class: "big"}, `${percent}% chance of arriving late`),
    el("div", {class: "row"}, el("span", {class: "track"}, meter)),
    el("ul", {},
      el("li", {}, `distance from the farthest seller: ${show(inputs.distance_km, "km")}`),
      el("li", {}, `weight of the parcel: ${show(inputs.weight_kg, "kg")}`),
      el("li", {}, `promised days: ${show(inputs.promised_days, "days")}`)),
    reply.notes.map((n) => el("p", {class: "note"}, n)),
  ];
  const really = realOrders[reply.order_id];
  if (really) {
    const when = really.days_after_promise > 0
      ? `late by ${really.days_after_promise} day(s)`
      : `on time (${-really.days_after_promise} day(s) before the promised day)`;
    parts.push(el("p", {class: really.late ? "warn" : "good"},
      `What really happened: delivered ${really.delivered}, promised ${really.promised}: ${when}.`));
    // Bought before the cut date of the split: the model learned from this very order, so
    // its answer here is not a fair test of the model.
    parts.push(el("p", {class: "small"}, really.seenInTraining
      ? "The model learned from this order (bought before 1 June 2018): not a fair test."
      : "The model never saw this order (bought after 1 June 2018, the exam period)."));
  }
  const m = reply.model;
  parts.push(el("p", {class: "small"},
    `Model ${m.model}, version ${m.version}, run ${m.run_id}. ` +
    `Answered in ${result.ms.toFixed(0)} ms (inside the service: ${result.timing || "?"}). ` +
    "The model gives a chance, not a verdict: where to draw the line is a business decision."));
  out.replaceChildren(...parts);
}

document.getElementById("form-delivery").addEventListener("submit", async (event) => {
  event.preventDefault();
  const out = document.getElementById("out-delivery");
  const body = {
    customer_zip: document.getElementById("d-customer").value.trim(),
    purchase_time: document.getElementById("d-time").value,
    promised_date: document.getElementById("d-promised").value,
    items: parseItems(document.getElementById("d-items").value),
  };
  const orderId = document.getElementById("d-order-id").value;
  if (orderId) body.order_id = orderId;
  const stop = startWaiting(out, event.target.querySelector("button[type=submit]"), "The model is judging the order");
  const result = await callApi("/api/delivery/predict", body);
  stop();
  if (result.ok) drawPrediction(out, result.data, result);
  else showError(out, result);
});

// Typing in the form makes it a new order: forget which real order it was.
for (const id of ["d-customer", "d-time", "d-promised", "d-items"]) {
  document.getElementById(id).addEventListener("input", () => {
    document.getElementById("d-order-id").value = "";
  });
}

// ------------------------------------------------------------------------------- start

showTab(TABS.includes(location.hash.slice(1)) ? location.hash.slice(1) : "handbook");
loadStatus();
setInterval(loadStatus, 30000);  // every 30 seconds: a part may have come back, or gone

// ------------------------------------------------------------- tab 4: the key numbers

// One row per number: its name, this month, the month before, the change; a <details> under
// the name holds the definition in words and the SQL, so anybody can check where it came from.
function drawNumbers(out, card, ms) {
  const head = el("tr", {}, ["Number", "This month", "Month before", "Change"].map(
    (name) => el("th", {scope: "col"}, name)));
  const rows = card.numbers.map((n) => el("tr", {},
    el("td", {}, el("details", {},
      el("summary", {}, n.label),
      el("p", {}, n.description),
      el("pre", {}, el("code", {}, n.sql)))),
    el("td", {class: "num"}, n.shown),
    el("td", {class: "num"}, n.previous_shown),
    el("td", {class: "num"}, n.change)));
  out.replaceChildren(
    el("p", {}, `This month: ${card.month[0]} to ${card.month[1]} (the end day not included);` +
      ` the month before: ${card.previous[0]} to ${card.previous[1]}. Today is ${card.today}` +
      ` on the shop's clock. Active customers: the 90 days up to each month's last day.`),
    el("table", {}, el("thead", {}, head), el("tbody", {}, rows)),
    el("p", {class: "small"}, `Definitions: ${card.source} · ${seconds(ms)}`));
}

async function loadNumbers() {
  const button = document.getElementById("load-numbers");
  const out = document.getElementById("out-numbers");
  const stop = startWaiting(out, button, "Computing the key numbers");
  const result = await callApi("/api/numbers");
  stop();
  if (!result.ok) {
    showError(out, result);
    return;
  }
  drawNumbers(out, result.data, result.ms);
}

document.getElementById("load-numbers").addEventListener("click", loadNumbers);
