from datetime import date

import duckdb
import pytest

from clinical import privacy
from clinical.ingest import InputError
from clinical.pipeline import run
from clinical.research import research_patients
from tests.helpers import all_output_text, condition, lab, medication, patient, write_folder

SECRET = b"another-made-up-secret-for-tests-0002"


def run_folder(tmp_path, out="out", **rows):
    run(write_folder(tmp_path / "data", **rows), tmp_path / out)
    return duckdb.connect(str(tmp_path / out / "clinical.duckdb"), read_only=True)


def answer(tmp_path, **rows):
    with run_folder(tmp_path, **rows) as con:
        return len(research_patients(con))


def test_pseudonyms_are_stable_and_depend_on_the_secret():
    assert privacy.pseudonym(SECRET, "a") == privacy.pseudonym(SECRET, "a")
    assert privacy.pseudonym(SECRET, "a") != privacy.pseudonym(SECRET, "b")
    assert privacy.pseudonym(SECRET, "a") != privacy.pseudonym(b"x" * 32, "a")


def test_shift_is_never_zero_and_stays_in_range():
    shifts = {privacy.shift_days(SECRET, str(i)) for i in range(20000)}
    assert 0 not in shifts
    assert (min(shifts), max(shifts)) == (-365, 365)


def test_same_pseudonym_and_shift_in_all_files_and_runs(tmp_path):
    rows = dict(patients=[patient("a", "1960-05-05", "2020-01-31")], conditions=[condition("a", "2010-01-01")],
                medications=[medication("a", "2015-03-10", "2015-04-10")], observations=[lab("a")])
    query = """SELECT patient, birth_date, death_date, c.start_date, m.start_date, m.stop_date, event_date
               FROM patients JOIN conditions c USING (patient) JOIN medications m USING (patient)
               JOIN observations USING (patient)"""
    with run_folder(tmp_path, "one", **rows) as one, run_folder(tmp_path, "two", **rows) as two:
        first, second = one.execute(query).fetchone(), two.execute(query).fetchone()
    assert first == second
    real = [date(1960, 5, 5), date(2020, 1, 31), date(2010, 1, 1), date(2015, 3, 10), date(2015, 4, 10),
            date(2016, 1, 1)]
    moves = {(shifted - original).days for shifted, original in zip(first[1:], real)}
    assert len(moves) == 1 and moves != {0}


@pytest.mark.parametrize("birth, event, age", [
    ("2000-06-15", "2018-06-14", 17),
    ("2000-06-15", "2018-06-15", 18),   # 18th birthday
    ("2000-02-29", "2018-02-28", 17),   # born 29 February: 18 on 1 March
    ("2000-02-29", "2018-03-01", 18),
    ("2000-02-29", "2020-02-29", 20),
])
def test_age(birth, event, age):
    sql = f"SELECT {privacy.age_sql('b', 'e')} FROM (SELECT ?::DATE AS b, ?::DATE AS e)"
    assert duckdb.execute(sql, [birth, event]).fetchone() == (age,)


@pytest.mark.parametrize("birth, start, expected", [
    ("2000-06-15", "2018-06-14", 0), ("2000-06-15", "2018-06-15", 1),
    ("2000-02-29", "2018-02-28", 0), ("2000-02-29", "2018-03-01", 1)])
def test_answer_uses_the_age_from_before_shifting(tmp_path, birth, start, expected):
    assert answer(tmp_path, patients=[patient("a", birth)], conditions=[condition("a")],
                  medications=[medication("a", start)], observations=[lab("a", date="2019-01-01")]) == expected


@pytest.mark.parametrize("value, day, expected", [
    ("5.8", "2015-03-11", 1),
    ("5.7", "2015-03-11", 0),              # exactly 5.7 does not count
    ("5.8", "2015-03-10T23:59:00Z", 0),    # same day, later hour, does not count
])
def test_hba1c_boundaries(tmp_path, value, day, expected):
    assert answer(tmp_path, patients=[patient("a")], conditions=[condition("a")],
                  medications=[medication("a", "2015-03-10T08:00:00Z"), medication("a", "2016-05-05")],
                  observations=[lab("a", value, date=day)]) == expected


def test_short_secret_is_refused_without_showing_it(tmp_path, monkeypatch):
    monkeypatch.setenv("CLINICAL_SECRET", "tiny-secret")
    with pytest.raises(InputError) as error:
        run(write_folder(tmp_path / "data"), tmp_path / "out")
    assert "tiny-secret" not in str(error.value)


def test_secret_file_is_created_once_and_private(tmp_path, monkeypatch):
    monkeypatch.delenv("CLINICAL_SECRET")
    monkeypatch.chdir(tmp_path)
    assert privacy.load_secret() == privacy.load_secret()
    assert (tmp_path / ".clinical.secret").stat().st_mode & 0o777 == 0o600


def test_identifier_inside_a_description_stops_the_run(tmp_path):
    folder = write_folder(tmp_path / "data", patients=[patient("patient-0001")],
                          conditions=[condition("patient-0001", name="seen with ssn-patient-0001")])
    with pytest.raises(InputError, match="nothing was saved"):
        run(folder, tmp_path / "out")
    assert not list((tmp_path / "out").glob("*.duckdb*"))


def test_free_text_results_and_encounters_are_not_saved(tmp_path):
    with run_folder(tmp_path, patients=[patient("a")],
                    observations=[lab("a", "Spoke to Jane Example", "", code="note", type="text")]) as con:
        columns = [r[0] for r in con.execute("DESCRIBE observations").fetchall()]
        assert con.execute("SELECT value FROM observations").fetchall() == [(None,)]
    assert columns == ["patient", "event_date", "code", "description", "value", "unit", "after_death", "age"]
    assert "Jane Example" not in all_output_text(tmp_path / "out")
