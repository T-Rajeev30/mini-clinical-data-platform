// Small pieces used on more than one page.
import { useRef } from "react";
import Crowd from "./Crowd.jsx";
import { findOption, number, useData } from "./data.js";

// A text box that searches a menu as you type. Clicking it clears the box to show the whole menu;
// leaving it blank puts the old choice back.
export function Picker({ kind, value, onChange, label }) {
  const { options } = useData();
  const before = useRef(value);
  return (
    <input className="picker" list={`${kind}-list`} aria-label={label} autoComplete="off" required
      value={value} placeholder={before.current}
      onFocus={() => { if (findOption(options[kind], value)) before.current = value; onChange(""); }}
      onChange={(e) => onChange(e.target.value)}
      onBlur={() => { if (!value.trim()) onChange(before.current); }} />
  );
}

export function Examples({ items, onPick }) {
  return (
    <p className="examples">
      <span>Try</span>
      {items.map((item) => <button type="button" key={item.title} onClick={() => onPick(item)}>{item.title}</button>)}
    </p>
  );
}

// Radio buttons, so arrow keys and screen readers work without extra code.
export function Choices({ legend, name, labels, value, onChange, className = "choices" }) {
  return (
    <fieldset className={className}>
      <legend>{legend}</legend>
      {labels.map((label, i) => (
        <label key={label}>
          <input type="radio" name={name} checked={i === value} onChange={() => onChange(i)} />
          <span>{label}</span>
        </label>
      ))}
    </fieldset>
  );
}

export function Table({ caption, headings, rows }) {
  const numeric = (i) => (typeof rows[0]?.[i] === "number" ? "number" : undefined);
  return (
    <div className="scroll">
      <table>
        <caption>{caption}</caption>
        <thead><tr>{headings.map((h, i) => <th key={h} scope="col" className={numeric(i)}>{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((row, r) => (
            <tr key={r}>{row.map((cell, i) => <td key={i} className={numeric(i)}>{typeof cell === "number" ? number(cell) : cell}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function percent(part, whole) {
  const share = 100 * part / whole;
  return share > 0 && share < 0.1 ? "under 0.1%" : `${share.toFixed(1)}%`;
}

// The crowd with the answer above it. `result` is null until something is asked.
export function Answer({ result, note }) {
  const everyone = useData().report.patients.rows_kept;
  const refused = result?.status === "refused";
  return (
    <div className="answer">
      <div aria-live="polite" className="answer-words">
        {!result && <><strong>{number(everyone)}</strong><p>patients, one dot each. Ask to see how many match.</p></>}
        {result && !refused && <>
          <strong className="lit">{number(result.count)}</strong>
          <p>patients match, {percent(result.count, everyone)} of everyone. {note}</p>
        </>}
        {refused && <><strong className="stopped">Refused</strong><p>This count is too small or could help identify someone. {note}</p></>}
      </div>
      <Crowd total={everyone} lit={result?.count} refused={refused} />
      {result && !refused && <p className="small">The lit dots are placed at random. This page is told the number, never who.</p>}
      {refused && <WhyRefused />}
    </div>
  );
}

function WhyRefused() {
  return (
    <details>
      <summary>Why would a count be refused?</summary>
      <p>One of these is true. We don't say which, because that would be a clue in itself.</p>
      <ul>
        <li>Fewer than 10 patients match.</li>
        <li>Comparing it with an earlier answer would isolate 1 to 9 people.</li>
        <li>Combining it with several earlier answers would, or there were too many combinations to rule it out.</li>
      </ul>
      <a href="#attacks">See how that works</a>
    </details>
  );
}
