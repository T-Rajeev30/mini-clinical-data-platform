import { useState } from "react";
import Crowd from "../Crowd.jsx";
import { number, useData } from "../data.js";
import { Choices, Table } from "../shared.jsx";

// Numbers come from the pipeline's report. "example" rows are made up.
function pipelineSteps(report) {
  const files = Object.values(report).filter((file) => "rows_in" in file);
  const total = (key) => files.reduce((sum, file) => sum + file[key], 0);
  return [
    { name: "Load", figure: total("rows_in"), unit: "rows read from four files", code: "clinical/ingest.py",
      text: "Patients, conditions, medications and lab results are read as plain text, so nothing is silently guessed or lost. A broken row is logged and the run carries on.",
      example: [["A row with too few columns", "p-17, 2015-03-10", "Logged as malformed"]] },
    { name: "Clean", figure: total("rows_rejected"), unit: "rows rejected, each with a reason", code: "clinical/normalize.py",
      text: "Dates, units and drug names are put into one form. Rows that cannot be right are rejected with a reason, and rows in always equals rows kept plus rows rejected.",
      example: [["Drug", "Metformin hydrochloride 500 MG Oral Tablet", "metformin"], ["Date", "2015-03-10T08:00:00Z", "2015-03-10"], ["HbA1c", "53 mmol/mol", "7.0%"]],
      link: ["#quality", "See every rule and its rows"] },
    { name: "Protect", figure: report.patients.rows_kept, unit: "patients given made-up IDs", code: "clinical/privacy.py",
      text: "Names, addresses and ID numbers are dropped. Each patient gets a made-up ID, and all their dates move by one secret shift of up to a year, so the gaps between events stay true. Ages are worked out before the shift.",
      example: [["Patient ID", "p-17", "9c41e07b…"], ["Name", "Asha Example", "Dropped"], ["First dose", "2015-03-10", "2015-01-22"], ["Lab test, 30 days later", "2015-04-09", "2015-02-21"]] },
    { name: "Count", code: "clinical/research.py",
      text: "The research question is one SQL query. Every part of it can be changed, and only the number of patients ever comes back. A second script that shares no code checks the answer against the raw files.",
      link: ["#research", "Ask the research question"] },
    { name: "Check", figure: 3, unit: "privacy checks before a count is shown", code: "clinical/audit.py",
      text: "Each new count is compared with every count already answered, alone and in combination. If the arithmetic could isolate 1 to 9 people, the count is refused, even after a restart.",
      headings: ["Check", "Someone asks", "What happens"],
      example: [["Too small", "7 people match", "Refused"], ["Two answers", "30 people, then 27 of the same people", "Second one refused"], ["Several answers", "Four safe-looking counts", "Last one refused"]],
      link: ["#attacks", "Try to beat it"] },
  ];
}

export default function Overview() {
  const { report, startTour } = useData();
  const [at, setAt] = useState(0);
  const steps = pipelineSteps(report);
  const step = steps[at];
  return (
    <>
      <section className="stage hero">
        <div className="hero-words">
          <h1>Count patients without pointing at anyone</h1>
          <p>Ask how many of these {number(report.patients.rows_kept)} patients match a medical question. You get a number, or a
            refusal when that number could help identify someone.</p>
          <button type="button" onClick={startTour}>Take the tour</button>
          <a className="button quiet" href="#research">Ask a question</a>
        </div>
        <Crowd total={report.patients.rows_kept} />
      </section>

      <section className="band">
        <h2>Follow the data</h2>
        <Choices className="steps" legend="Step" name="step" labels={steps.map((s) => s.name)} value={at} onChange={setAt} />
        <div className="step" aria-live="polite">
          <div>
            <h3>{step.name}</h3>
            <p>{step.text}</p>
            <p>{step.link && <a href={step.link[0]}>{step.link[1]}</a>}</p>
            <p className="small">Code: {step.code}</p>
          </div>
          <div>
            {step.figure && <p className="figure"><strong>{number(step.figure)}</strong> {step.unit}</p>}
            {step.example && <Table caption="Made-up example" headings={step.headings ?? ["What", "Before", "After"]} rows={step.example} />}
          </div>
        </div>
      </section>
    </>
  );
}
