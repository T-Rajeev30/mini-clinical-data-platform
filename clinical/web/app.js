// The website for the count API. It only calls the routes in clinical/api.py.
// Text from the server is always added with textContent, never as HTML.
"use strict";

const $ = (selector) => document.querySelector(selector);
const OPERATORS = { ">": "above", ">=": "at or above", "<": "below", "<=": "at or below" };
const ORIGINAL = { min_age: 18, drug: "metformin", diagnosis: "44054006", lab: "4548-4", operator: ">", value: 5.7, within_days: "" };
const KINDS = { diagnoses: "Diagnosis", drugs: "Drug", labs: "Lab result" };
let options, report;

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

const percent = (part, whole) => {
  const share = 100 * part / whole;
  return share > 0 && share < 0.1 ? "under 0.1%" : `${share.toFixed(1)}%`;
};

function bar(part, whole) {
  const track = make("div", "", "bar");
  const filled = make("div");
  filled.style.width = `${100 * part / whole}%`;
  track.append(filled);
  return track;
}

// A text box that searches one of the menus as you type. Clicking it clears the box to show the whole menu;
// leaving it blank puts the old choice back.
function setUpPicker(input, kind) {
  input.dataset.kind = kind;
  input.autocomplete = "off";
  let before = "";
  input.addEventListener("focus", () => { before = picked(input)?.name ?? before; input.placeholder = before; input.value = ""; });
  input.addEventListener("blur", () => { if (!input.value.trim()) setPicker(input, before); });
}

function setPicker(input, name) {
  input.value = name;
  input.dispatchEvent(new Event("change", { bubbles: true }));
}

const picked = (input) => options[input.dataset.kind].find((o) => o.name.toLowerCase() === input.value.trim().toLowerCase());

function codeOf(input) {
  if (document.activeElement === input) input.blur();   // puts the old choice back if the box is blank
  const choice = picked(input);
  if (!choice) throw new Error(`"${input.value}" is not in the ${KINDS[input.dataset.kind].toLowerCase()} list. Pick one from the menu.`);
  return choice.code;
}

function answerBox(result, label) {
  const ok = result.status === "ok";
  const box = make("div", "", ok ? "answer" : "answer refused");
  box.append(make("strong", ok ? result.count.toLocaleString("en") : "Refused"));
  if (ok) {
    const everyone = report.patients.rows_kept;
    box.append(make("p", label), bar(result.count, everyone),
      make("p", `${percent(result.count, everyone)} of all ${everyone.toLocaleString("en")} patients`));
    return box;
  }
  const why = make("details");
  why.append(make("summary", "Why would a count be refused?"), make("p", "One of these is true. We don't say which, " +
    "because that would be a clue in itself."));
  const reasons = make("ul");
  for (const reason of ["Fewer than 10 patients match.", "Comparing it with an earlier answer would isolate 1 to 9 people.",
    "Combining it with several earlier answers would, or there were too many combinations to rule it out."])
    reasons.append(make("li", reason));
  const link = make("a", "See how that works on the attack page");
  link.href = "#attacks";
  why.append(reasons, link);
  box.append(make("p", `${label}: this count is too small or could help identify someone. Try a broader question.`), why);
  return box;
}

// Radio buttons, so arrow keys and screen readers work without extra code.
function choices(fieldset, name, labels, onChange) {
  labels.forEach((text, i) => {
    const label = make("label"), radio = make("input");
    Object.assign(radio, { type: "radio", name, value: i, checked: i === 0 });
    radio.addEventListener("change", () => onChange(i));
    label.append(radio, make("span", text));
    fieldset.append(label);
  });
}

function exampleButtons(place, examples, onPick) {
  for (const example of examples) {
    const button = make("button", example.title, "quiet");
    button.type = "button";
    button.addEventListener("click", () => onPick(example));
    $(place).append(button);
  }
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

// ---- What we built ----

// "example" rows are made up: [what it is, before, after].
function pipelineSteps() {
  const files = Object.values(report).filter((f) => "rows_in" in f);
  const total = (key) => files.reduce((sum, f) => sum + f[key], 0);
  return [
    { name: "Load", figure: total("rows_in"), unit: "rows read from four files", code: "clinical/ingest.py",
      text: "Patients, conditions, medications and lab results are read as plain text, so nothing is silently guessed or lost. A broken row is logged and the run carries on.",
      example: [["A row with too few columns", "p-17, 2015-03-10", "Logged as malformed"]] },
    { name: "Clean", figure: total("rows_rejected"), unit: "rows rejected, each with a reason", code: "clinical/normalize.py",
      text: "Dates, units and drug names are put into one form. Rows that cannot be right are rejected with a reason, and rows in always equals rows kept plus rows rejected.",
      example: [["Drug", "Metformin hydrochloride 500 MG Oral Tablet", "metformin"], ["Date", "2015-03-10T08:00:00Z", "2015-03-10"], ["HbA1c", "53 mmol/mol", "7.0 %"]],
      link: ["#quality", "See every rule and its rows"] },
    { name: "Protect", figure: report.patients.rows_kept, unit: "patients given made-up IDs", code: "clinical/privacy.py",
      text: "Names, addresses and ID numbers are dropped. Each patient gets a made-up ID and one secret shift of up to a year for all their dates, so the gaps between events stay true. Ages are worked out before the shift.",
      example: [["Patient ID", "p-17", "9c41e07b…"], ["Name", "Asha Example", "Dropped"], ["First dose", "2015-03-10", "2015-01-22"], ["Lab test, 30 days later", "2015-04-09", "2015-02-21"]] },
    { name: "Count", code: "clinical/research.py",
      text: "The research question is one SQL query. Every part of it can be changed, and only the number of patients ever comes back. A second script that shares no code checks the answer against the raw files.",
      link: ["#research", "Ask the research question"] },
    { name: "Check", figure: 3, unit: "privacy checks before a count is shown", code: "clinical/audit.py",
      text: "Each new count is compared with every count already answered, alone and in combination. If the arithmetic could isolate 1 to 9 people, the count is refused, even after a restart.",
      example: [["Too small", "7 people match", "Refused"], ["Two answers", "30 people, then 27 of the same people", "Second one refused"], ["Several answers", "Four safe-looking counts", "Last one refused"]],
      headings: ["Check", "Someone asks", "What happens"],
      link: ["#attacks", "Try to beat it"] },
  ];
}

function showStep(step) {
  const parts = [make("h3", step.name), make("p", step.text)];
  if (step.figure) {
    const figure = make("p", "", "figure");
    figure.append(make("strong", step.figure.toLocaleString("en")), ` ${step.unit}`);
    parts.splice(1, 0, figure);
  }
  if (step.example) parts.push(table("Made-up example", step.headings ?? ["What", "Before", "After"], step.example));
  const foot = make("p", "", "foot");
  if (step.link) {
    const link = make("a", step.link[1]);
    link.href = step.link[0];
    foot.append(link);
  }
  foot.append(make("span", `Code: ${step.code}`));
  $("#step-detail").replaceChildren(...parts, foot);
}

function setUpOverview() {
  const steps = pipelineSteps();
  $("#total-rows").textContent = `${steps[0].figure.toLocaleString("en")} rows`;
  choices($("#steps"), "step", steps.map((s) => s.name), (i) => showStep(steps[i]));
  showStep(steps[0]);
}

// ---- Research question ----

const researchForm = $("#research-form");

const RESEARCH_EXAMPLES = [
  { title: "The hackathon question", ...ORIGINAL },
  { title: "Statin, then high cholesterol", ...ORIGINAL, drug: "simvastatin", lab: "2093-3", value: 200 },
  { title: "Lisinopril, then high blood pressure", ...ORIGINAL, drug: "lisinopril", diagnosis: "59621000", lab: "8480-6", value: 140 },
];
const PICKERS = { drug: "drugs", diagnosis: "diagnoses", lab: "labs" };

function fillResearch(question) {
  for (const [name, value] of Object.entries(question)) {
    if (name !== "title") researchForm.elements[name].value = name in PICKERS ? nameOf(PICKERS[name], value) : value;
  }
  drawTimeline();
}

// The same question as the sentence, drawn in time order.
function drawTimeline() {
  $("#research-result").replaceChildren();   // an old answer must not sit under a new question
  const { min_age, drug, diagnosis, lab, operator, value, within_days } = researchForm.elements;
  $("#research-unit").textContent = picked(lab)?.unit ?? "";
  const steps = [["At any time", `Diagnosis: ${diagnosis.value}`], ["First dose", `${drug.value}, aged ${min_age.value} or over`],
    [within_days.value ? `1 to ${within_days.value} days later` : "Any later day",
      `${lab.value} ${OPERATORS[operator.value]} ${value.value} ${$("#research-unit").textContent}`.replace(" %", "%")]];
  $("#timeline").replaceChildren(...steps.map(([when, what]) => {
    const item = make("li");
    item.append(make("b", when), make("span", what));
    return item;
  }));
}

researchForm.addEventListener("change", drawTimeline);

researchForm.addEventListener("submit", (event) => {
  event.preventDefault();
  run(event.submitter, async () => {
    const q = Object.fromEntries(new FormData(researchForm));
    for (const name in PICKERS) q[name] = codeOf(researchForm.elements[name]);
    const body = { ...q, min_age: Number(q.min_age), value: Number(q.value), within_days: q.within_days ? Number(q.within_days) : null };
    const result = await call("research", body);
    const { with_combinations: both, drug_alone: alone } = result;
    const same = both.status === alone.status && both.count === alone.count;
    $("#research-result").replaceChildren(...(same
      ? [answerBox(both, both.status === "ok" ? "Patients who match. The count is the same with or without products that combine drugs." : "Patients who match")]
      : [answerBox(both, "Patients, counting products that combine drugs"), answerBox(alone, "Patients, that drug alone only")]));
    const window = q.within_days ? ` within ${q.within_days} days` : "";
    remember(`Research: ${q.min_age}+ at first ${q.drug}, ${nameOf("diagnoses", q.diagnosis)}, then ` +
      `${nameOf("labs", q.lab)} ${OPERATORS[q.operator]} ${q.value}${window}`, result.with_combinations);
  });
});

// ---- Count patients ----

const COUNT_EXAMPLES = [
  { title: "Diabetes", filters: [["diagnoses", "44054006"]] },
  { title: "Hypertension and high blood pressure reading", filters: [["diagnoses", "59621000"], ["labs", "8480-6", ">", 140]] },
  { title: "Metformin and HbA1c above 5.7", filters: [["drugs", "metformin"], ["labs", "4548-4", ">", 5.7]] },
];

function addFilter(kind, code, operator = ">", value = "") {
  const row = make("div", "", "filter");
  row.dataset.kind = kind;
  const pick = make("input", "", "pick");
  Object.assign(pick, { required: true, ariaLabel: KINDS[kind], value: nameOf(kind, code) });
  pick.setAttribute("list", `${kind}-list`);
  setUpPicker(pick, kind);
  row.append(make("span", KINDS[kind], "kind"), pick);
  if (kind === "labs") {
    const compare = make("select", "", "operator");
    compare.ariaLabel = "Comparison";
    fill(compare, operatorItems);
    compare.value = operator;
    const limit = make("input", "", "value");
    Object.assign(limit, { type: "number", step: "any", required: true, ariaLabel: "Lab value", value });
    row.append(compare, limit, make("span", "", "unit"));
  }
  const remove = make("button", "Remove", "quiet");
  remove.type = "button";
  remove.addEventListener("click", () => { row.remove(); readFilters(); });
  row.append(remove);
  $("#filters").append(row);
  readFilters();
}

// Say the filters back as a sentence, so it is clear what will be counted.
function readFilters() {
  $("#count-result").replaceChildren();
  const parts = { diagnoses: [], drugs: [], labs: [] };
  for (const row of $("#filters").children) {
    const pick = row.querySelector(".pick");
    if (row.dataset.kind === "labs") {
      const unit = picked(pick)?.unit ?? "";
      row.querySelector(".unit").textContent = unit;
      parts.labs.push(`${pick.value} ${OPERATORS[row.querySelector(".operator").value]} ${row.querySelector(".value").value || "…"} ${unit}`.replace(" %", "%"));
    } else parts[row.dataset.kind].push(pick.value);
  }
  const clauses = [["diagnosed with", parts.diagnoses], ["prescribed", parts.drugs], ["with at least one result of", parts.labs]]
    .filter(([, names]) => names.length).map(([words, names]) => `${words} ${names.join(" and ")}`);
  $("#count-sentence").textContent = clauses.length
    ? `How many patients were ever ${clauses.join(", ")}?`.replace("were ever with", "are there with")
    : "Add a filter to start.";
}

function useFilters(filters) {
  $("#filters").replaceChildren();
  filters.forEach((filter) => addFilter(...filter));
}

document.querySelectorAll("[data-add]").forEach((button) => button.addEventListener("click", () =>
  addFilter(button.dataset.add, { diagnoses: "44054006", drugs: "metformin", labs: "4548-4" }[button.dataset.add])));

$("#count-form").addEventListener("change", readFilters);

$("#count-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(event.submitter, async () => {
    const query = { diagnoses: [], drugs: [], labs: [] };
    const words = [];
    for (const row of $("#filters").children) {
      const kind = row.dataset.kind, code = codeOf(row.querySelector(".pick"));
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
    $("#count-result").replaceChildren(answerBox(result, "Patients who match every filter"));
    remember(words.join(" and "), result);
  });
});

// ---- Data quality ----

// What each rule means, with a made-up example. A rule without an entry here still shows its reason.
const RULE_EXAMPLES = {
  value_contradicts_unit: "An HbA1c of 45 labelled % cannot be right: nobody has 45%. The unit or the number is wrong, and we cannot tell which, so the row is rejected instead of guessed.",
  exact_duplicate: "The same lab result, with every column identical, appears twice. The first is kept.",
  drug_name_simplified: "\"Metformin hydrochloride 500 MG Oral Tablet\" becomes \"metformin\", so every strength counts as the same drug.",
  time_dropped: "\"2015-03-10T08:00:00Z\" becomes \"2015-03-10\".",
  after_death_flagged: "A result dated a week after the patient died may be a late entry. It is kept, with a flag.",
  stop_before_start_blanked: "A prescription that starts on 10 March and stops on 2 March keeps its start date. The impossible stop date is blanked.",
  unit_relabelled: "Two spellings of the same unit are written one way. The number does not change.",
  hba1c_below_4_flagged: "An HbA1c of 3.6% is unusual but possible, so it is kept and counted here.",
};

function ruleRow(file, { rule, reason, rows }) {
  const line = make("details", "", "rule");
  const summary = make("summary"), whole = report[file].rows_in;
  summary.append(make("span", reason), make("b", rows.toLocaleString("en")), bar(rows, whole),
    make("small", `${percent(rows, whole)} of ${file}`));
  line.append(summary, make("p", RULE_EXAMPLES[rule] ?? "See clinical/normalize.py for the exact condition."));
  return line;
}

function showQuality() {
  const files = ["patients", "conditions", "medications", "observations"];
  const parts = [table("Rows by file", ["File", "Rows in", "Kept", "Rejected"],
    files.map((f) => [f, report[f].rows_in, report[f].rows_kept, report[f].rows_rejected]))];
  for (const [title, key] of [["Rejected rows", "rejected_by_rule"], ["Rows changed or flagged, but kept", "changed_but_kept"]]) {
    const rows = files.flatMap((f) => report[f][key].map((r) => ruleRow(f, r)));
    parts.push(make("h2", title), ...(rows.length ? rows : [make("p", "None.")]));
  }
  parts.push(table("Ages that would be wrong if recalculated from the shifted dates", ["File", "Rows"],
    Object.entries(report.ages_wrong_if_recalculated_after_shifting)));
  $("#quality-result").replaceChildren(...parts);
}

// ---- Attack test ----

// The practice puzzle. The server says which questions each defence answers; this only draws it.
const puzzle = { attack: 0, defence: 0, asked: 0 };
let practice;

function restartPuzzle(change = {}) {
  Object.assign(puzzle, change, { asked: 0 });
  drawPuzzle();
}

function drawPuzzle() {
  const attack = practice.attacks[puzzle.attack];
  const answered = Object.values(attack.answered)[puzzle.defence];
  const asked = attack.questions.slice(0, puzzle.asked);
  const finished = asked.length === attack.questions.length;
  const leaked = finished && answered.length === asked.length;

  $("#puzzle-log").replaceChildren(...asked.map((question, i) => {
    const row = make("li");
    row.append(make("span", question.text), answered.includes(i) ? make("b", question.members.length) : make("b", "Refused", "bad"));
    return row;
  }));
  $("#puzzle-next").hidden = finished;
  $("#puzzle-next").textContent = asked.length ? "Ask the next question" : "Ask the first question";

  const last = asked.at(-1);
  const lit = last && answered.includes(asked.length - 1) ? last.members : [];
  $("#people").replaceChildren(...Array.from({ length: practice.people }, (_, i) =>
    make("i", "", leaked && attack.target.includes(i) ? "exposed" : !finished && lit.includes(i) ? "lit" : "")));

  let caption = `${practice.people} made-up people. Ask a question to see who it counts.`;
  if (leaked) caption = `You got them: ${attack.working}. That group is small enough to identify.`;
  else if (finished) caption = "Blocked. Without the refused answer, the arithmetic does not work.";
  else if (last) caption = `The answer is ${last.members.length}. The attacker sees only the number, not who they are.`;
  $("#puzzle-caption").textContent = caption;
  $("#puzzle-caption").className = leaked ? "caption bad" : "caption";
  $("#people").setAttribute("aria-label", leaked ? `${attack.target.length} of ${practice.people} people exposed`
    : `${finished ? 0 : lit.length} of ${practice.people} people highlighted`);
}

async function setUpPuzzle() {
  practice = await call("practice");
  choices($("#puzzle-attack"), "attack", practice.attacks.map((a) => a.name), (attack) => restartPuzzle({ attack }));
  choices($("#puzzle-defence"), "defence", ["Refuse counts under 10", "Also compare pairs of answers", "Also combine all past answers (ours)"],
    (defence) => restartPuzzle({ defence }));
  $("#puzzle-next").addEventListener("click", () => { puzzle.asked += 1; drawPuzzle(); });
  $("#puzzle-restart").addEventListener("click", () => restartPuzzle());
  drawPuzzle();
}

$("#attack-button").addEventListener("click", (event) => run(event.target, async () => {
  $("#attack-result").replaceChildren(make("p", "Running the attacks…"));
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
  [options, report] = await Promise.all([call("options"), call("report")]);
  for (const kind in KINDS) $(`#${kind}-list`).replaceChildren(...options[kind].map((o) => new Option("", o.name)));
  for (const name in PICKERS) setUpPicker(researchForm.elements[name], PICKERS[name]);
  fill(researchForm.elements.operator, operatorItems);
  exampleButtons("#research-examples", RESEARCH_EXAMPLES, fillResearch);
  exampleButtons("#count-examples", COUNT_EXAMPLES, (example) => useFilters(example.filters));
  fillResearch(ORIGINAL);
  useFilters(COUNT_EXAMPLES[0].filters);
  setUpOverview();
  showQuality();
  await setUpPuzzle();
});
