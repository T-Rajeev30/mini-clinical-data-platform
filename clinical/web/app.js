// The website for the count API. It only calls the routes in clinical/api.py.
// Text from the server is always added with textContent, never as HTML.
"use strict";

const $ = (selector) => document.querySelector(selector);
const OPERATORS = { ">": "above", ">=": "at or above", "<": "below", "<=": "at or below" };
const ORIGINAL = { min_age: 18, drug: "metformin", diagnosis: "44054006", lab: "4548-4", operator: ">", value: 5.7, within_days: "" };
const KINDS = { diagnoses: "Diagnosis", drugs: "Drug", labs: "Lab result" };
let options;

function make(tag, text = "", className = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (className) element.className = className;
  return element;
}

// ---- Talking to the API ----

async function call(path, body) {
  const request = body && { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) };
  let response;
  try {
    response = await fetch(path, request);
  } catch {
    throw new Error("The server is not responding. Check that it is still running, then try again.");
  }
  if (response.status === 422) {
    const { problems } = await response.json();
    throw new Error(problems.map((p) => `${p.field || "Query"}: ${p.problem}`).join(". "));
  }
  if (!response.ok && response.status !== 403) throw new Error("The server had a problem with this request.");
  return response.json();
}

// Run a task with its button disabled, and show any error at the top of the page.
async function run(button, task) {
  $("#problem").hidden = true;
  if (button) button.disabled = true;
  try {
    await task();
  } catch (error) {
    $("#problem").textContent = error.message;
    $("#problem").hidden = false;
    $("#problem").scrollIntoView({ block: "nearest" });
  } finally {
    if (button) button.disabled = false;
  }
}

// ---- Shared pieces ----

function fill(select, items) {
  select.replaceChildren(...items.map(({ code, name }) => new Option(name, code)));
}

const operatorItems = Object.entries(OPERATORS).map(([code, name]) => ({ code, name }));
const nameOf = (list, code) => options[list].find((o) => o.code === code)?.name ?? code;
const unitOf = (code) => options.labs.find((o) => o.code === code)?.unit ?? "";

function answerBox(result, label) {
  const ok = result.status === "ok";
  const box = make("div", "", ok ? "answer" : "answer refused");
  box.append(make("strong", ok ? result.count.toLocaleString("en") : "Refused"));
  box.append(make("p", ok ? label : `${label}: this count is too small or could help identify someone.`));
  return box;
}

function remember(question, result) {
  const row = make("li");
  row.append(make("span", question));
  row.append(result.status === "ok" ? make("b", result.count.toLocaleString("en")) : make("b", "Refused", "bad"));
  $("#ledger-list").prepend(row);
  showPage();
}

function table(caption, headings, rows) {
  const element = make("table");
  element.append(make("caption", caption));
  const head = element.createTHead().insertRow();
  headings.forEach((h, i) => {
    const cell = make("th", h, typeof rows[0]?.[i] === "number" ? "number" : "");
    cell.scope = "col";
    head.append(cell);
  });
  const body = element.createTBody();
  for (const row of rows) {
    const line = body.insertRow();
    for (const value of row) {
      if (value instanceof Node) line.append(value);
      else if (typeof value === "number") line.append(make("td", value.toLocaleString("en"), "number"));
      else line.append(make("td", value));
    }
  }
  const scroll = make("div", "", "scroll");
  scroll.append(element);
  return scroll;
}

// ---- Research question ----

const researchForm = $("#research-form");

function resetResearch() {
  for (const [name, value] of Object.entries(ORIGINAL)) researchForm.elements[name].value = value;
  $("#research-unit").textContent = unitOf(ORIGINAL.lab);
}

researchForm.elements.lab.addEventListener("change", (e) => { $("#research-unit").textContent = unitOf(e.target.value); });
$("#research-reset").addEventListener("click", resetResearch);

researchForm.addEventListener("submit", (event) => {
  event.preventDefault();
  run(event.submitter, async () => {
    const q = Object.fromEntries(new FormData(researchForm));
    const body = { ...q, min_age: Number(q.min_age), value: Number(q.value), within_days: q.within_days ? Number(q.within_days) : null };
    const result = await call("research", body);
    $("#research-result").replaceChildren(
      answerBox(result.with_combinations, "Patients, counting combination products"),
      answerBox(result.drug_alone, "Patients, that drug alone only"));
    const window = q.within_days ? ` within ${q.within_days} days` : "";
    remember(`Research: ${q.min_age}+ at first ${q.drug}, ${nameOf("diagnoses", q.diagnosis)}, then ` +
      `${nameOf("labs", q.lab)} ${OPERATORS[q.operator]} ${q.value}${window}`, result.with_combinations);
  });
});

// ---- Count patients ----

function addFilter(kind, code) {
  const row = make("div", "", "filter");
  row.dataset.kind = kind;
  row.append(make("span", KINDS[kind], "kind"));
  const pick = make("select", "", "pick");
  pick.ariaLabel = KINDS[kind];
  fill(pick, options[kind]);
  if (options[kind].some((o) => o.code === code)) pick.value = code;
  row.append(pick);
  if (kind === "labs") {
    const operator = make("select", "", "operator");
    operator.ariaLabel = "Comparison";
    fill(operator, operatorItems);
    const value = make("input", "", "value");
    Object.assign(value, { type: "number", step: "any", required: true, ariaLabel: "Lab value" });
    const unit = make("span", unitOf(pick.value));
    pick.addEventListener("change", () => { unit.textContent = unitOf(pick.value); });
    row.append(operator, value, unit);
  }
  const remove = make("button", "Remove", "quiet");
  remove.type = "button";
  remove.addEventListener("click", () => row.remove());
  row.append(remove);
  $("#filters").append(row);
}

document.querySelectorAll("[data-add]").forEach((button) => button.addEventListener("click", () =>
  addFilter(button.dataset.add, { diagnoses: "44054006", drugs: "metformin", labs: "4548-4" }[button.dataset.add])));

$("#count-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(event.submitter, async () => {
    const query = { diagnoses: [], drugs: [], labs: [] };
    const words = [];
    for (const row of $("#filters").children) {
      const kind = row.dataset.kind, code = row.querySelector(".pick").value;
      if (kind === "labs") {
        const operator = row.querySelector(".operator").value, value = Number(row.querySelector(".value").value);
        query.labs.push({ code, operator, value });
        words.push(`${nameOf(kind, code)} ${OPERATORS[operator]} ${value}`);
      } else {
        query[kind].push(code);
        words.push(nameOf(kind, code));
      }
    }
    if (!words.length) throw new Error("Add at least one filter first.");
    const result = await call("count", query);
    $("#count-result").replaceChildren(answerBox(result, "Patients matching every filter"));
    remember(words.join(" and "), result);
  });
});

// ---- Data quality ----

async function loadQuality() {
  const report = await call("report");
  const files = ["patients", "conditions", "medications", "observations"];
  const rules = (file, key) => report[file][key].map((r) => [`${file}`, r.reason, r.rows]);
  const parts = [table("Rows by file", ["File", "Rows in", "Kept", "Rejected"],
    files.map((f) => [f, report[f].rows_in, report[f].rows_kept, report[f].rows_rejected]))];
  for (const [title, key] of [["Rejected rows", "rejected_by_rule"], ["Rows changed or flagged, but kept", "changed_but_kept"]]) {
    const rows = files.flatMap((f) => rules(f, key));
    parts.push(rows.length ? table(title, ["File", "What we found", "Rows"], rows) : make("p", `${title}: none.`));
  }
  parts.push(table("Ages that would be wrong if recalculated from the shifted dates", ["File", "Rows"],
    Object.entries(report.ages_wrong_if_recalculated_after_shifting)));
  $("#quality-result").replaceChildren(...parts);
}

// ---- Attack test ----

$("#attack-button").addEventListener("click", (event) => run(event.target, async () => {
  $("#attack-result").replaceChildren(make("p", "Running the attacks. This takes a few seconds."));
  try {
    const results = await call("attacks");
    $("#attack-result").replaceChildren(...results.map((r) => r.outcomes.length
      ? table(r.attack, ["Defence", "Queries answered", "Result", "Detail"], r.outcomes.map((o) =>
        [o.defence, `${o.answered} of ${o.asked}`, make("td", o.leaked ? "Leaked" : "Blocked", o.leaked ? "bad" : ""), o.detail]))
      : make("p", `${r.attack}: no such group found in this dataset.`)));
  } catch (error) {
    $("#attack-result").replaceChildren();
    throw error;
  }
}));

// ---- Pages ----

function showPage() {
  const pages = [...document.querySelectorAll("main > section")];
  const current = pages.find((p) => `#${p.id}` === location.hash) ?? pages[0];
  for (const page of pages) page.hidden = page !== current;
  for (const link of document.querySelectorAll("nav a")) {
    if (link.hash === `#${current.id}`) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  const asks = current.id === "research" || current.id === "count";
  $("#ledger").hidden = !asks || !$("#ledger-list").children.length;
}

window.addEventListener("hashchange", () => { $("#problem").hidden = true; showPage(); window.scrollTo(0, 0); });
showPage();
run(null, async () => {
  options = await call("options");
  fill(researchForm.elements.drug, options.drugs);
  fill(researchForm.elements.diagnosis, options.diagnoses);
  fill(researchForm.elements.lab, options.labs);
  fill(researchForm.elements.operator, operatorItems);
  resetResearch();
  addFilter("diagnoses", "44054006");
  await loadQuality();
});
