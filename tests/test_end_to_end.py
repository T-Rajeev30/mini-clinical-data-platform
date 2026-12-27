import csv
import subprocess
import sys

import pytest

from clinical.pipeline import open_database, run
from clinical.research import Question, research_patients
from tests.generate import generate
from tests.helpers import HEADERS, all_output_text
from tests.independent_check import research_answer


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_other_patients_and_the_independent_check_agrees(tmp_path, seed):
    data = generate(tmp_path / "data", seed)
    report = run(data, tmp_path / "out")
    with open_database(tmp_path / "out") as con:
        count = len(research_patients(con))
    assert count == research_answer(data)
    assert count >= 10   # otherwise this would not test much
    for name in HEADERS:
        assert report[name]["rows_in"] == report[name]["rows_kept"] + report[name]["rows_rejected"]
    assert report["observations"]["rows_rejected"] > 0


def test_no_identifier_from_the_input_reaches_files_console_or_errors(tmp_path):
    data, out = generate(tmp_path / "data", seed=4), tmp_path / "out"
    console = ""
    for command in (["run", "--data", data, "--out", out], ["answer", "--out", out], ["attack", "--out", out],
                    ["answer", "--out", tmp_path / "missing"]):
        done = subprocess.run([sys.executable, "-m", "clinical", *map(str, command)], capture_output=True, text=True)
        console += done.stdout + done.stderr
    assert "Research answer is the same before and after date shifting: yes" in console
    assert "Run the pipeline first" in console
    seen = console + all_output_text(out)
    with (data / "patients.csv").open() as f:
        for row in csv.DictReader(f):
            for column in ("Id", "SSN", "FIRST", "LAST", "ADDRESS"):
                assert row[column] not in seen
    assert "enc-person" not in seen and "person-unknown" not in seen


@pytest.mark.parametrize("change", [
    {"drug": "glipizide"}, {"min_age": 20}, {"value": 7.0}, {"operator": "<=", "value": 5.7}, {"within_days": 1}])
def test_a_changed_question_still_matches_the_independent_check(tmp_path, change):
    data = generate(tmp_path / "data", seed=5)
    run(data, tmp_path / "out")
    with open_database(tmp_path / "out") as con:
        count = len(research_patients(con, question=Question(**change)))
        usual = len(research_patients(con))
    independent = {"compare" if k == "operator" else k: v for k, v in change.items()}
    assert count == research_answer(data, **independent)
    assert count > 0 and count != usual   # the option really changed something
