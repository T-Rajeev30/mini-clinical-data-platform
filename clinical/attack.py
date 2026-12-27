"""Attack our own privacy rules with real query patterns, and compare three levels of defence.

This works on copies in memory: it never touches the saved query history and prints no counts.
"""
import random
from collections import defaultdict

import numpy as np

from clinical.audit import MIN_COUNT, is_safe, is_small, isolates_by_pair
from clinical.pipeline import open_database

DEFENCES = {
    "counts under 10 refused": lambda new, known: True,
    "+ pair check": lambda new, known: not isolates_by_pair(new, known),
    "+ combination check": is_safe,
}


def play(queries, defence):
    """Ask the queries in order. Return the ones that get an answer (as positions in the list)."""
    known = np.ones((1, len(queries[0])), dtype=bool)
    answered = []
    for i, new in enumerate(queries):
        if new.sum() >= MIN_COUNT and defence(new, known):
            known = np.vstack([known, new])
            answered.append(i)
    return answered


def threshold_sweep(con, position):
    """Ask 'HbA1c above X' for X in steps of 0.1. Neighbouring answers differ by a handful of people."""
    highest = np.full(len(position), -np.inf)
    for patient, value in con.execute(
            "SELECT patient, max(value) FROM observations WHERE code = '4548-4' GROUP BY patient").fetchall():
        highest[position[patient]] = value
    return [highest > step / 10 for step in range(30, 120)]


def group_queries(con, position):
    """One patient set, stored as the bits of a whole number, per diagnosis and drug."""
    sets = defaultdict(int)
    for name, patient in con.execute("""SELECT DISTINCT 'dx ' || code, patient FROM conditions
                                        UNION SELECT DISTINCT 'rx ' || drug, patient FROM medications""").fetchall():
        sets[name] |= 1 << position[patient]
    return [members for _, members in sorted(sets.items()) if members.bit_count() >= MIN_COUNT]


def find_tracker(sets, size, tries=1_000_000):
    """Find A, B, C where all four counts and all pairs look safe, yet 'A with neither B nor C' is 1 to 9 people."""
    pick = random.Random(0)
    for _ in range(tries if len(sets) >= 3 else 0):
        a, b, c = pick.sample(sets, 3)
        if not is_small((a & ~b & ~c).bit_count()):
            continue
        queries = [np.array([q >> i & 1 for i in range(size)], dtype=bool) for q in (a, a & b, a & c, a & b & c)]
        if len(play(queries, DEFENCES["+ pair check"])) == 4:
            return queries
    return None


def attack_results(out):
    """One entry per attack, with the outcome under each defence. Contains no patient counts."""
    with open_database(out) as con:
        patients = [p for (p,) in con.execute("SELECT patient FROM patients ORDER BY patient").fetchall()]
        position = {p: i for i, p in enumerate(patients)}
        sweep = threshold_sweep(con, position)
        tracker = find_tracker(group_queries(con, position), len(patients))

    results = [{"attack": "Ask 'HbA1c above X' in steps of 0.1 and subtract neighbouring answers", "outcomes": []},
               {"attack": "Combine four harmless-looking counts to find 'has A but neither B nor C'", "outcomes": []}]
    for name, defence in DEFENCES.items():
        answered = play(sweep, defence)
        leaks = sum(int(is_small((sweep[a] & ~sweep[b]).sum())) for a, b in zip(answered, answered[1:]))
        results[0]["outcomes"].append({"defence": name, "asked": len(sweep), "answered": len(answered),
                                       "leaked": leaks > 0, "detail": f"{leaks} pairs isolate 1 to 9 people"})
        if tracker:
            answered = play(tracker, defence)
            leaked = len(answered) == len(tracker)
            results[1]["outcomes"].append({
                "defence": name, "asked": len(tracker), "answered": len(answered), "leaked": leaked,
                "detail": "small group isolated" if leaked else "attack fails without the last count"})
    return results


def run_attacks(out):
    for number, result in enumerate(attack_results(out), 1):
        print(f"Attack {number}: {result['attack']}")
        for o in result["outcomes"]:
            print(f"  {o['defence']:26} {o['answered']:3} of {o['asked']} answered   "
                  f"{'LEAKED ' if o['leaked'] else 'blocked'}  {o['detail']}")
        if not result["outcomes"]:
            print("  no such group found in this dataset")
