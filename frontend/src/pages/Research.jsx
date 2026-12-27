import { useState } from "react";
import { call } from "../api.js";
import { codeOf, findOption, nameOf, OPERATORS, useData, useTask, withUnit } from "../data.js";
import { Answer, Examples, Picker } from "../shared.jsx";

const ORIGINAL = { min_age: 18, drug: "metformin", diagnosis: "44054006", lab: "4548-4", operator: ">", value: 5.7, within_days: "" };
const EXAMPLES = [
  { title: "The hackathon question", ...ORIGINAL },
  { title: "Statin, then high cholesterol", ...ORIGINAL, drug: "simvastatin", lab: "2093-3", value: 200 },
  { title: "Lisinopril, then high blood pressure", ...ORIGINAL, drug: "lisinopril", diagnosis: "59621000", lab: "8480-6", value: 140 },
];

export default function Research() {
  const { options, remember } = useData();
  // The form holds names, as typed. They become codes when the question is asked.
  const fromExample = ({ title, ...q }) => ({ ...q, drug: nameOf(options.drugs, q.drug),
    diagnosis: nameOf(options.diagnoses, q.diagnosis), lab: nameOf(options.labs, q.lab) });
  const [form, setForm] = useState(() => fromExample(EXAMPLES[0]));
  const [answer, setAnswer] = useState(null);
  const [busy, run] = useTask();

  const change = (next) => { setForm((old) => ({ ...old, ...next })); setAnswer(null); };   // never leave an old answer under a new question
  const field = (name) => ({ value: form[name], onChange: (e) => change({ [name]: e.target.value }) });
  const picker = (name, kind, label) => ({ kind, label, value: form[name], onChange: (value) => change({ [name]: value }) });

  const unit = findOption(options.labs, form.lab)?.unit;
  const labText = `${form.lab} ${OPERATORS[form.operator]} ${withUnit(form.value, unit)}`;

  function ask(event) {
    event.preventDefault();
    run(async () => {
      const result = await call("research", {
        min_age: Number(form.min_age), operator: form.operator, value: Number(form.value),
        within_days: form.within_days ? Number(form.within_days) : null,
        drug: codeOf(options, "drugs", form.drug), diagnosis: codeOf(options, "diagnoses", form.diagnosis),
        lab: codeOf(options, "labs", form.lab),
      });
      setAnswer(result);
      const window = form.within_days ? ` within ${form.within_days} days` : "";
      remember(`${form.min_age}+ at first ${form.drug}, ${form.diagnosis}, then ${labText}${window}`, result.with_combinations);
    });
  }

  return (
    <>
      <section className="stage ask">
        <form onSubmit={ask}>
          <h1>Research question</h1>
          <Examples items={EXAMPLES} onPick={(example) => change(fromExample(example))} />
          <p className="sentence">
            How many patients with <Picker {...picker("diagnosis", "diagnoses", "Diagnosis")} />, aged{" "}
            <input type="number" min="0" max="120" required aria-label="Minimum age" {...field("min_age")} /> or over when they
            started <Picker {...picker("drug", "drugs", "Drug")} />, later had at least
            one <Picker {...picker("lab", "labs", "Lab test")} />{" "}
            <span className="together">
              <select aria-label="Comparison" {...field("operator")}>
                {Object.entries(OPERATORS).map(([sign, words]) => <option key={sign} value={sign}>{words}</option>)}
              </select>{" "}
              <input type="number" step="any" required aria-label="Lab value" {...field("value")} /> {unit}
            </span>{" "}
            within <input type="number" min="1" max="36500" placeholder="any" aria-label="Within how many days, blank for any" {...field("within_days")} /> days?
          </p>
          <button disabled={busy}>Get the count</button>
        </form>
        <Answer result={answer?.with_combinations} note={answer && aboutCombinations(answer)} />
      </section>

      <section className="band">
        <h2>What each patient must have</h2>
        <ol className="timeline">
          <li><b>At any time</b><span>A diagnosis of {form.diagnosis}</span></li>
          <li><b>First dose</b><span>{form.drug}, aged {form.min_age} or over</span></li>
          <li><b>{form.within_days ? `1 to ${form.within_days} days later` : "Any later day"}</b><span>{labText}</span></li>
        </ol>
      </section>
    </>
  );
}

// Some products combine two drugs. We count them, and say what happens without them.
function aboutCombinations({ with_combinations: both, drug_alone: alone }) {
  if (both.status === "refused" && alone.status === "refused") return "Try a broader question.";
  if (alone.status === "refused") return "Leaving out products that combine drugs gives a count we refuse to show.";
  if (alone.count === both.count) return "Leaving out products that combine drugs gives the same count.";
  return `Leaving out products that combine drugs gives ${alone.count}.`;
}
