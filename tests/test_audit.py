from itertools import combinations

import numpy as np
import pytest

from clinical import audit
from clinical.audit import Auditor

PEOPLE = [f"p{i:03d}" for i in range(200)]


def group(*ranges):
    return {PEOPLE[i] for r in ranges for i in r}


@pytest.fixture
def auditor(tmp_path):
    return Auditor(PEOPLE, tmp_path / "audit.sqlite")


@pytest.mark.parametrize("size, expected", [(0, None), (1, None), (9, None), (10, 10), (11, 11)])
def test_counts_under_10_are_refused(auditor, size, expected):
    assert auditor.ask(group(range(size))) == expected


@pytest.mark.parametrize("extra, expected", [(1, None), (9, None), (10, 60)])
def test_difference_from_an_earlier_query(auditor, extra, expected):
    assert auditor.ask(group(range(50))) == 50
    assert auditor.ask(group(range(50 + extra))) == expected


@pytest.mark.parametrize("missing, expected", [(1, None), (9, None), (10, 190), (0, 200)])
def test_difference_from_everyone(auditor, missing, expected):
    assert auditor.ask(group(range(200 - missing))) == expected


def test_repeating_an_answered_query_is_fine(auditor):
    assert auditor.ask(group(range(50))) == auditor.ask(group(range(50))) == 50


def test_history_survives_a_restart(tmp_path):
    path = tmp_path / "audit.sqlite"
    assert Auditor(PEOPLE, path).ask(group(range(50))) == 50
    assert Auditor(PEOPLE, path).ask(group(range(51))) is None


def test_four_queries_that_pass_every_pair_check(auditor):
    # A = 0-99. B covers 0-59, C covers 35-94, so 95-99 have A but neither B nor C.
    a, a_and_b, a_and_c = group(range(100)), group(range(60)), group(range(35, 95))
    queries = [a, a_and_b, a_and_c, a_and_b & a_and_c]
    for one, two in combinations(queries, 2):
        assert not 1 <= len(one - two) <= 9 and not 1 <= len(two - one) <= 9
    assert [auditor.ask(q) for q in queries] == [100, 60, 60, None]


def test_no_mix_of_answers_ever_reveals_one_person(tmp_path, monkeypatch):
    """Random queries on a tiny population. A person is revealed if their own row is a mix of answered rows."""
    monkeypatch.setattr(audit, "MIN_COUNT", 2)
    rng = np.random.default_rng(0)
    refused = 0
    for trial in range(60):
        auditor = Auditor(PEOPLE[:12], tmp_path / f"{trial}.sqlite")
        answered = [np.ones(12)]
        for _ in range(15):
            members = rng.random(12) < 0.5
            if auditor.ask({PEOPLE[i] for i in np.flatnonzero(members)}) is None:
                refused += 1
            else:
                answered.append(members.astype(float))
        rank = np.linalg.matrix_rank(np.array(answered))
        for person in np.eye(12):
            assert np.linalg.matrix_rank(np.array(answered + [person])) == rank + 1
    assert refused > 0
