// A guided walk through the site. It only opens pages: the visitor presses the buttons.
import { useEffect, useState } from "react";

const STOPS = [
  { page: "overview", title: "Follow the data", text: "Click the five steps to see what happens to a patient record on its way in." },
  { page: "research", title: "Ask the hackathon's question", text: "Press “Get the count”. Every match lights up one dot in the crowd." },
  { page: "count", title: "Now ask something sneaky", text: "Try “Metformin and HbA1c above 5.7”, then count. It looks harmless, but the last answer makes it risky." },
  { page: "attacks", title: "Be the attacker", text: "Choose “Combine four answers” and play it against each defence. Only the last one stops you." },
  { page: "quality", title: "Check the cleaning", text: "Every rejected row has a reason. Open a rule to see an example." },
];

export default function Tour({ onClose }) {
  const [at, setAt] = useState(0);
  const stop = STOPS[at], last = at === STOPS.length - 1;
  useEffect(() => { location.hash = stop.page; }, [stop]);
  return (
    <aside className="tour" aria-label="Guided tour">
      <div aria-live="polite"><b>{stop.title}</b><p>{stop.text}</p></div>
      <div className="tour-buttons">
        <span>{at + 1} of {STOPS.length}</span>
        <button type="button" className="quiet" disabled={at === 0} onClick={() => setAt(at - 1)}>Back</button>
        <button type="button" onClick={() => (last ? onClose() : setAt(at + 1))}>{last ? "Finish" : "Next"}</button>
        {!last && <button type="button" className="quiet" onClick={onClose}>End tour</button>}
      </div>
    </aside>
  );
}
