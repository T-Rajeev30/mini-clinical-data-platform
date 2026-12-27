import { useEffect, useState } from "react";
import { call } from "./api.js";
import { Data, KINDS, number } from "./data.js";
import Attacks from "./pages/Attacks.jsx";
import Count from "./pages/Count.jsx";
import Overview from "./pages/Overview.jsx";
import Quality from "./pages/Quality.jsx";
import Research from "./pages/Research.jsx";
import Tour from "./Tour.jsx";

const PAGES = [
  { id: "overview", name: "What we built", Page: Overview },
  { id: "research", name: "Research question", Page: Research },
  { id: "count", name: "Count patients", Page: Count },
  { id: "quality", name: "Data quality", Page: Quality },
  { id: "attacks", name: "Attack test", Page: Attacks },
];

// The real data is only ever served on this computer (clinical/api.py), so any other address is the public demo.
const PUBLIC_DEMO = !["127.0.0.1", "localhost"].includes(location.hostname);

// The page is the part of the address after #, so the back button and links just work.
function usePage() {
  const read = () => PAGES.find((p) => `#${p.id}` === location.hash)?.id ?? PAGES[0].id;
  const [page, setPage] = useState(read);
  useEffect(() => {
    const change = () => { setPage(read()); window.scrollTo(0, 0); };
    window.addEventListener("hashchange", change);
    return () => window.removeEventListener("hashchange", change);
  }, []);
  return page;
}

export default function App() {
  const page = usePage();
  const [loaded, setLoaded] = useState(null);
  const [problem, setProblem] = useState("");
  const [asked, setAsked] = useState([]);
  const [touring, setTouring] = useState(false);

  useEffect(() => {
    Promise.all([call("options"), call("report"), call("practice")])
      .then(([options, report, practice]) => setLoaded({ options, report, practice }))
      .catch((error) => setProblem(error.message));
  }, []);
  useEffect(() => setProblem(""), [page]);

  const remember = (question, result) => setAsked((list) => [{ question, result }, ...list]);

  return (
    <>
      <header>
        <a className="brand" href="#overview">Mini Clinical Data Platform</a>
        <nav aria-label="Pages">
          {PAGES.map((p) => <a key={p.id} href={`#${p.id}`} aria-current={p.id === page ? "page" : undefined}>{p.name}</a>)}
        </nav>
      </header>
      {PUBLIC_DEMO && (
        <p className="notice">Public demo with 1,500 made-up patients, so answers differ from the hackathon data, which is not
          uploaded. Visitors share one question history, and it resets from time to time.</p>
      )}
      {problem && <p className="problem" role="alert">{problem}</p>}
      {!loaded && !problem && <p className="loading">Loading the clean data…</p>}
      {loaded && (
        <Data.Provider value={{ ...loaded, setProblem, remember, startTour: () => setTouring(true) }}>
          <main>
            {/* Every page stays mounted, so answers are still there when you come back. */}
            {PAGES.map(({ id, Page }) => <div key={id} id={id} hidden={id !== page}><Page /></div>)}
            {["research", "count"].includes(page) && asked.length > 0 && <Asked list={asked} />}
          </main>
          {Object.keys(KINDS).map((kind) => (
            <datalist key={kind} id={`${kind}-list`}>
              {loaded.options[kind].map((o) => <option key={o.code} value={o.name} />)}
            </datalist>
          ))}
          {touring && <Tour onClose={() => setTouring(false)} />}
        </Data.Provider>
      )}
    </>
  );
}

function Asked({ list }) {
  return (
    <section className="band">
      <h2>Asked in this tab</h2>
      <p>Each new question is checked against every one answered before, including earlier visits.</p>
      <ol className="lines">
        {list.map(({ question, result }, i) => (
          <li key={list.length - i}>
            <span>{question}</span>
            {result.status === "ok" ? <b>{number(result.count)}</b> : <b className="bad">Refused</b>}
          </li>
        ))}
      </ol>
    </section>
  );
}
