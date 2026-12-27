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


def test_small_group_hidden_in_two_partial_results(auditor):
    """Nine harmless-looking queries. Two results can be worked out from them, each involving 10 people:
    "left + cover" and "right - cover". Added together, the cover cancels and 8 people are isolated."""
    b = [range(i * 20, i * 20 + 20) for i in range(8)]
    left, right, cover = range(160, 164), range(164, 168), range(168, 174)
    split = group(range(0, 10), range(120, 130), range(168, 171))   # cuts the cover in two
    queries = [split,
               group(b[4], b[5], left, cover), group(b[4], b[6]), group(b[7], b[5]), group(b[7], b[6]),
               group(b[0], b[1], right), group(b[0], b[2]), group(b[3], b[1], cover), group(b[3], b[2])]
    assert [auditor.ask(q) for q in queries] == [23, 50, 40, 40, 40, 44, 40, 46, None]


def test_too_many_combinations_to_check_means_refuse(monkeypatch):
    harmless = np.array([[1, 2]]), np.array([5, 20]), np.array([5])   # rows, group sizes, pivot sizes
    assert not audit.merges_into_small_group(*harmless)
    monkeypatch.setattr(audit, "MAX_SUMS", 0)
    assert audit.merges_into_small_group(*harmless)


def test_no_mix_of_answers_ever_isolates_a_small_group(tmp_path, monkeypatch):
    """Brute force on a tiny population where 1 to 3 people is "small": try every possible small group.
    A group is exposed if its own row can be made by adding and subtracting answered rows."""
    monkeypatch.setattr(audit, "MIN_COUNT", 4)
    rng = np.random.default_rng(0)
    small_groups = [list(g) for size in (1, 2, 3) for g in combinations(range(14), size)]
    refused = exposed = 0
    for trial in range(80):
        auditor = Auditor(PEOPLE[:14], tmp_path / f"{trial}.sqlite")
        answered = [np.ones(14)]
        for _ in range(20):
            members = rng.random(14) < 0.5
            if auditor.ask({PEOPLE[i] for i in np.flatnonzero(members)}) is None:
                refused += 1
            else:
                answered.append(members.astype(float))
        rows = np.array(answered)
        # What is left of each group after removing everything the answered rows can explain.
        explained = np.linalg.pinv(rows) @ rows
        for people in small_groups:
            row = np.zeros(14)
            row[people] = 1
            exposed += np.abs(row - row @ explained).max() < 1e-9
    assert refused > 0
    assert exposed == 0
