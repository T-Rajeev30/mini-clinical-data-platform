"""The query auditor: decides whether a count is safe to show, given every count shown before.

A query is a set of patients. Three checks, in order:
1. Size: the count itself must be at least 10.
2. Pairs: it must not differ from an earlier query, or from everyone, by 1 to 9 patients.
3. Combinations: adding and subtracting ANY mix of answers must not leave a result that depends on
   only 1 to 9 patients. Pair checks miss this. Example: |A| - |A and B| - |A and C| + |A and B and C|
   is the number of A patients with neither B nor C, even when all four counts look harmless.
"""
import hashlib
import sqlite3
from contextlib import closing
from pathlib import Path

import numpy as np

MIN_COUNT = 10
REFUSAL = "Refused: this count is too small or could help identify someone."
PRIME = 2_147_483_647   # exact whole-number arithmetic modulo a prime, so there is no rounding error


def is_small(count):
    return (count >= 1) & (count < MIN_COUNT)


def isolates_by_pair(new, known):
    """new: one True/False per patient. known: one such row per earlier query."""
    only_in_new = (new & ~known).sum(axis=1)
    only_in_old = (known & ~new).sum(axis=1)
    return bool((is_small(only_in_new) | is_small(only_in_old)).any())


def isolates_by_combination(new, known):
    """Row-reduce the queries (Gaussian elimination), as an attacker would, and look for small groups."""
    # Patients that appear in exactly the same queries form one column. Largest groups go first,
    # so elimination removes them first and leaves the small groups exposed.
    groups, sizes = np.unique(np.vstack([known, new]), axis=1, return_counts=True)
    order = np.argsort(-sizes, kind="stable")
    rows, sizes = groups[:, order].astype(np.int64), sizes[order]

    done = 0
    for column in range(rows.shape[1]):
        candidates = np.flatnonzero(rows[done:, column])
        if len(candidates) == 0:
            continue
        rows[[done, done + candidates[0]]] = rows[[done + candidates[0], done]]
        rows[done] = rows[done] * pow(int(rows[done, column]), -1, PRIME) % PRIME
        multiples = rows[:, column].copy()
        multiples[done] = 0
        rows = (rows - np.outer(multiples, rows[done]) % PRIME) % PRIME
        done += 1
        if done == len(rows):
            break
    patients_involved = ((rows != 0) * sizes).sum(axis=1)
    return bool(is_small(patients_involved).any())


def is_safe(new, known):
    if (known == new).all(axis=1).any():
        return True   # the same patients as an answered query: nothing new is revealed
    return not isolates_by_pair(new, known) and not isolates_by_combination(new, known)


class Auditor:
    """Remembers answered queries in a small SQLite file, so the history survives restarts."""

    def __init__(self, patients, path):
        self.patients = sorted(patients)
        self.position = {patient: i for i, patient in enumerate(self.patients)}
        self.population = hashlib.sha256("\n".join(self.patients).encode()).hexdigest()
        self.path = str(path)
        with closing(self.connect()) as db:
            db.execute("CREATE TABLE IF NOT EXISTS answered (population TEXT, members BLOB)")

    @classmethod
    def for_folder(cls, con, out):
        patients = [p for (p,) in con.execute("SELECT patient FROM patients").fetchall()]
        return cls(patients, Path(out) / "audit.sqlite")

    def connect(self):
        return sqlite3.connect(self.path, timeout=30, isolation_level=None)

    def ask(self, members):
        """Return the count and remember it, or return None to refuse."""
        new = np.zeros(len(self.patients), dtype=bool)
        new[[self.position[m] for m in members]] = True
        if new.sum() < MIN_COUNT:
            return None
        with closing(self.connect()) as db:
            # Lock before reading: two simultaneous queries must not both miss each other.
            db.execute("BEGIN IMMEDIATE")
            known = self.history(db)
            safe = is_safe(new, known)
            if safe and not (known == new).all(axis=1).any():
                db.execute("INSERT INTO answered VALUES (?, ?)", [self.population, np.packbits(new).tobytes()])
            db.execute("COMMIT")
        return int(new.sum()) if safe else None

    def history(self, db):
        """One row per answered query, plus a first row for the whole population."""
        size = len(self.patients)
        rows = [np.ones(size, dtype=bool)]
        for (blob,) in db.execute("SELECT members FROM answered WHERE population = ?", [self.population]):
            rows.append(np.unpackbits(np.frombuffer(blob, dtype=np.uint8), count=size).astype(bool))
        return np.vstack(rows)
