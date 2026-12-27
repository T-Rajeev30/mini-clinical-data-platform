import { useState } from "react";
import { call } from "../api.js";
import { useData, useTask } from "../data.js";
import { Choices, Table } from "../shared.jsx";

const DEFENCES = ["Refuse counts under 10", "Also compare pairs of answers", "Also combine all past answers (ours)"];

export default function Attacks() {
  return (
    <>
      <Puzzle />
      <RealAttack />
    </>
  );
}

// The server says which questions each defence answers (clinical/demo.py). This only plays them back.
function Puzzle() {
  const { practice } = useData();
  const [game, setGame] = useState({ attack: 0, defence: 0, asked: 0 });
  const attack = practice.attacks[game.attack];
  const answered = Object.values(attack.answered)[game.defence];
  const asked = attack.questions.slice(0, game.asked);
  const finished = asked.length === attack.questions.length;
  const leaked = finished && answered.length === asked.length;
  const last = asked.at(-1);
  const lit = last && !finished ? last.members : [];

  let caption = "Ask a question to see who it counts.";
  if (leaked) caption = `You got them. ${attack.working}. That is few enough to identify.`;
  else if (finished) caption = "Blocked. Without the refused answer, the arithmetic does not work.";
  else if (last) caption = `The answer is ${last.members.length}. A real attacker sees only that number, not who.`;

  return (
    <section className="stage ask">
      <div>
        <h1>Be the attacker</h1>
        <p className="lead">Refusing small counts is not enough. You can ask for big ones and do the arithmetic. Here are {practice.people} made-up
          people: try to single some out.</p>
        <Choices legend="Your attack" name="attack" labels={practice.attacks.map((a) => a.name)} value={game.attack}
          onChange={(i) => setGame({ ...game, attack: i, asked: 0 })} />
        <Choices legend="The defence" name="defence" labels={DEFENCES} value={game.defence}
          onChange={(i) => setGame({ ...game, defence: i, asked: 0 })} />
        {!finished && <button type="button" onClick={() => setGame({ ...game, asked: game.asked + 1 })}>Ask {last ? "the next" : "the first"} question</button>}
        {last && <button type="button" className="quiet" onClick={() => setGame({ ...game, asked: 0 })}>Start over</button>}
      </div>
      <div className="answer">
        <div className="people" role="img" aria-label={`${leaked ? attack.target.length : lit.length} of ${practice.people} people highlighted`}>
          {Array.from({ length: practice.people }, (_, i) => (
            <i key={i} className={leaked && attack.target.includes(i) ? "exposed" : lit.includes(i) ? "on" : ""} />
          ))}
        </div>
        <p className={leaked ? "caption stopped" : "caption"} aria-live="polite">{caption}</p>
        <ol className="lines">
          {asked.map((question, i) => (
            <li key={question.text}>
              <span>{question.text}</span>
              {answered.includes(i) ? <b>{question.members.length}</b> : <b className="stopped">Refused</b>}
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}

function RealAttack() {
  const [results, setResults] = useState(null);
  const [busy, run] = useTask();
  return (
    <section className="band">
      <h2>Now on the hackathon data</h2>
      <p>The same kinds of attack, run by the server on a copy, so they do not use up any of your questions.</p>
      <button type="button" disabled={busy} onClick={() => run(async () => setResults(await call("attacks")))}>
        {busy ? "Running the attacks…" : "Run the attacks"}
      </button>
      <div aria-live="polite">
        {results?.map(({ attack, outcomes }) => (outcomes.length === 0
          ? <p key={attack}>{attack}: no such group found in this dataset.</p>
          : <Table key={attack} caption={attack} headings={["Defence", "Answered", "Result", "Detail"]}
              rows={outcomes.map((o) => [o.defence, `${o.answered} of ${o.asked}`,
                <b className={o.leaked ? "bad" : undefined}>{o.leaked ? "Leaked" : "Blocked"}</b>, o.detail])} />))}
      </div>
    </section>
  );
}
