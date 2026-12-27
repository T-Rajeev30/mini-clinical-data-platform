import { number, useData } from "../data.js";
import { percent, Table } from "../shared.jsx";

const FILES = ["patients", "conditions", "medications", "observations"];

// What each rule means, with made-up examples. A rule without an entry still shows its reason.
const RULES = {
  value_contradicts_unit: "An HbA1c of 45 labelled % cannot be right: nobody has 45%. The unit or the number is wrong, and we cannot tell which, so the row is rejected instead of guessed.",
  exact_duplicate: "The same lab result, with every column identical, appears twice. The first is kept.",
  drug_name_simplified: "“Metformin hydrochloride 500 MG Oral Tablet” becomes “metformin”, so every strength counts as the same drug.",
  time_dropped: "“2015-03-10T08:00:00Z” becomes “2015-03-10”.",
  after_death_flagged: "A result dated a week after the patient died may be a late entry. It is kept, with a flag.",
  stop_before_start_blanked: "A prescription that starts on 10 March and stops on 2 March keeps its start date. The impossible stop date is blanked.",
  unit_relabelled: "Two spellings of the same unit are written one way. The number does not change.",
  hba1c_below_4_flagged: "An HbA1c of 3.6% is unusual but possible, so it is kept and counted here.",
};

export default function Quality() {
  const { report } = useData();
  return (
    <section className="band">
      <h1>Data quality</h1>
      <p className="lead">Every row read was either kept or logged with a reason. These are rows, not patients.</p>
      <Table caption="Rows by file" headings={["File", "Rows in", "Kept", "Rejected"]}
        rows={FILES.map((f) => [f, report[f].rows_in, report[f].rows_kept, report[f].rows_rejected])} />
      <Rules title="Rejected rows" list="rejected_by_rule" />
      <Rules title="Changed or flagged, but kept" list="changed_but_kept" />
      <h2>Why ages are worked out before dates move</h2>
      <p>Working them out from the shifted dates would give the wrong age on these rows.</p>
      <Table caption="Ages that would be wrong" headings={["File", "Rows"]} rows={Object.entries(report.ages_wrong_if_recalculated_after_shifting)} />
    </section>
  );
}

function Rules({ title, list }) {
  const { report } = useData();
  const rules = FILES.flatMap((file) => report[file][list].map((rule) => ({ ...rule, file, share: rule.rows / report[file].rows_in })));
  return (
    <>
      <h2>{title}</h2>
      {rules.length === 0 && <p>None.</p>}
      {rules.map(({ file, rule, reason, rows, share }) => (
        <details className="rule" key={file + rule}>
          <summary>
            <span>{reason}</span>
            <b>{number(rows)}</b>
            <span className="bar"><span style={{ width: `${100 * share}%` }} /></span>
            <small>{percent(share, 1)} of {file}</small>
          </summary>
          <p>{RULES[rule] ?? "See clinical/normalize.py for the exact condition."}</p>
        </details>
      ))}
    </>
  );
}
