import { useRef, useState } from "react";
import { call } from "../api.js";
import { codeOf, findOption, KINDS, nameOf, OPERATORS, useData, useTask, withUnit } from "../data.js";
import { Answer, Examples, Picker } from "../shared.jsx";

const DIABETES = { kind: "diagnoses", code: "44054006" };
const EXAMPLES = [
  { title: "Diabetes", filters: [DIABETES] },
  { title: "Hypertension and a high reading", filters: [{ kind: "diagnoses", code: "59621000" }, { kind: "labs", code: "8480-6", value: 140 }] },
  { title: "Metformin and HbA1c above 5.7", filters: [{ kind: "drugs", code: "metformin" }, { kind: "labs", code: "4548-4", value: 5.7 }] },
];
const NEW = { diagnoses: DIABETES, drugs: { kind: "drugs", code: "metformin" }, labs: { kind: "labs", code: "4548-4", value: "" } };

export default function Count() {
  const { options, remember } = useData();
  const nextId = useRef(0);
  const build = ({ kind, code, value }) => ({ id: nextId.current++, kind, name: nameOf(options[kind], code), operator: ">", value });
  const [filters, setFilters] = useState(() => EXAMPLES[0].filters.map(build));
  const [result, setResult] = useState(null);
  const [busy, run] = useTask();

  const update = (next) => { setFilters(next); setResult(null); };
  const edit = (id, change) => update((list) => list.map((f) => (f.id === id ? { ...f, ...change } : f)));
  const words = (f) => (f.kind === "labs"
    ? `${f.name} ${OPERATORS[f.operator]} ${withUnit(f.value || "…", findOption(options.labs, f.name)?.unit)}` : f.name);

  function ask(event) {
    event.preventDefault();
    run(async () => {
      if (!filters.length) throw new Error("Add at least one filter first.");
      const query = { diagnoses: [], drugs: [], labs: [] };
      for (const f of filters) {
        const code = codeOf(options, f.kind, f.name);
        query[f.kind].push(f.kind === "labs" ? { code, operator: f.operator, value: Number(f.value) } : code);
      }
      const answer = await call("count", query);
      setResult(answer);
      remember(filters.map(words).join(" and "), answer);
    });
  }

  return (
    <section className="stage ask">
      <form onSubmit={ask}>
        <h1>Count patients</h1>
        <Examples items={EXAMPLES} onPick={(example) => update(example.filters.map(build))} />
        <p className="lead">{sentence(filters, words)}</p>
        {filters.map((f) => (
          <div className="filter" key={f.id}>
            <Picker kind={f.kind} label={KINDS[f.kind]} value={f.name} onChange={(name) => edit(f.id, { name })} />
            {f.kind === "labs" && (
              <span className="together">
                <select aria-label="Comparison" value={f.operator} onChange={(e) => edit(f.id, { operator: e.target.value })}>
                  {Object.entries(OPERATORS).map(([sign, text]) => <option key={sign} value={sign}>{text}</option>)}
                </select>
                <input type="number" step="any" required aria-label="Lab value" value={f.value} onChange={(e) => edit(f.id, { value: e.target.value })} />
                {findOption(options.labs, f.name)?.unit}
              </span>
            )}
            <button type="button" className="text" aria-label={`Remove ${f.name}`} onClick={() => update(filters.filter((x) => x.id !== f.id))}>Remove</button>
          </div>
        ))}
        <p className="adders">
          <span>Add</span>
          {Object.entries(KINDS).map(([kind, name]) => (
            <button type="button" className="text" key={kind} onClick={() => update([...filters, build(NEW[kind])])}>{name.toLowerCase()}</button>
          ))}
        </p>
        <button disabled={busy}>Count patients</button>
      </form>
      <Answer result={result} note={result?.status === "refused" ? "Try a broader question." : ""} />
    </section>
  );
}

// Say the filters back in words, so it is clear what will be counted.
function sentence(filters, words) {
  const names = (kind) => filters.filter((f) => f.kind === kind).map(words).join(" and ");
  const parts = [["were ever diagnosed with", "diagnoses"], ["were ever prescribed", "drugs"], ["ever had a result of", "labs"]]
    .filter(([, kind]) => names(kind)).map(([verb, kind]) => `${verb} ${names(kind)}`);
  return parts.length ? `How many patients ${parts.join(", and ")}?` : "Add a filter to start.";
}
