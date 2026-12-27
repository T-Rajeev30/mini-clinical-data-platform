// What every page shares: the menus, the cleaning report, and ways to report a problem or log a question.
import { createContext, useContext, useState } from "react";

export const Data = createContext(null);
export const useData = () => useContext(Data);

export const OPERATORS = { ">": "above", ">=": "at or above", "<": "below", "<=": "at or below" };
export const KINDS = { diagnoses: "Diagnosis", drugs: "Drug", labs: "Lab result" };

export const findOption = (list, name) => list.find((o) => o.name.toLowerCase() === name.trim().toLowerCase());
export const nameOf = (list, code) => list.find((o) => o.code === code)?.name ?? code;
export const number = (n) => n.toLocaleString("en");
export const withUnit = (value, unit = "") => (unit === "%" ? `${value}%` : `${value} ${unit}`.trim());

export function codeOf(options, kind, name) {
  const choice = findOption(options[kind], name);
  if (!choice) throw new Error(`"${name}" is not in the ${KINDS[kind].toLowerCase()} list. Pick one from the menu.`);
  return choice.code;
}

// Run a task: `busy` disables its button, and an error is shown at the top of the page.
export function useTask() {
  const { setProblem } = useData();
  const [busy, setBusy] = useState(false);
  async function run(task) {
    setProblem("");
    setBusy(true);
    try {
      await task();
    } catch (error) {
      setProblem(error.message);
    } finally {
      setBusy(false);
    }
  }
  return [busy, run];
}
