import csv

import duckdb
import pytest

from clinical.drugs import generic_name
from clinical.ingest import InputError, load_all
from clinical.normalize import normalize_all
from clinical.pipeline import run
from tests.helpers import HEADERS, all_output_text, condition, lab, medication, patient, write_folder


def changes(con, file):
    return dict(con.execute("SELECT rule, row_count FROM changes WHERE file = ? AND row_count > 0",
                            [file]).fetchall())


def test_good_rows_are_all_kept(clean, rejected):
    con = clean(patients=[patient("a")], conditions=[condition("a")],
                medications=[medication("a")], observations=[lab("a")])
    assert rejected(con) == []


def test_exact_duplicate_keeps_the_first_row(clean, rejected):
    con = clean(patients=[patient("a")], observations=[lab("a"), lab("a", "7.0"), lab("a")])
    assert rejected(con) == [("observations", 3, "exact_duplicate")]


def test_unknown_patient(clean, rejected):
    con = clean(patients=[patient("a")], conditions=[condition("ghost")])
    assert rejected(con) == [("conditions", 1, "unknown_patient")]


@pytest.mark.parametrize("date, rule", [
    ("2021-02-29", "invalid_date"),      # not a leap year
    ("2020-13-01", "invalid_date"),
    ("03/04/2020", "invalid_date"),      # ambiguous, so never guessed
    ("", "invalid_date"),
    ("1959-01-01", "before_birth"),
    ("2999-01-01", "future_date"),
])
def test_impossible_dates(clean, rejected, date, rule):
    con = clean(patients=[patient("a")], observations=[lab("a", date=date)])
    assert rejected(con) == [("observations", 1, rule)]


def test_date_is_kept_as_written_whatever_the_time_zone(clean):
    con = clean(patients=[patient("a")], observations=[lab("a", date="2016-01-01T23:59:59Z"),
                                                       lab("a", date="2016-01-02T00:30:00+05:30")])
    dates = con.execute("SELECT event_date::TEXT FROM observations ORDER BY 1").fetchall()
    assert dates == [("2016-01-01",), ("2016-01-02",)]


@pytest.mark.parametrize("value, unit, rule", [
    ("6.4", "mg/dL", "unknown_unit"),
    ("48", "%", "value_contradicts_unit"),       # a mmol/mol number labelled %
    ("6.4", "", "missing_unit"),
    ("", "%", "missing_value"),
    ("high", "%", "not_a_number"),
    ("NaN", "%", "not_a_number"),
    ("inf", "%", "not_a_number"),
])
def test_bad_lab_results(clean, rejected, value, unit, rule):
    con = clean(patients=[patient("a")], observations=[lab("a"), lab("a", value, unit)])
    assert rejected(con) == [("observations", 2, rule)]


def test_known_formula_converts_the_unit(clean):
    con = clean(patients=[patient("a")], observations=[lab("a", "48", "mmol/mol")])
    value, unit = con.execute("SELECT value, unit FROM observations").fetchone()
    assert (round(value, 1), unit) == (6.5, "%")
    assert changes(con, "observations")["unit_converted"] == 1


def test_g_per_l_label_on_a_g_per_dl_number_is_rejected_not_converted(clean, rejected):
    con = clean(patients=[patient("a")], observations=[
        lab("a", "2.7", "g/L", code="10834-0"), lab("a", "27", "g/L", code="10834-0")])
    assert rejected(con) == [("observations", 1, "value_contradicts_unit")]
    assert con.execute("SELECT round(value, 3), unit FROM observations").fetchall() == [(2.7, "g/dL")]


def test_unlisted_test_uses_its_most_common_unit(clean, rejected):
    rows = [lab("a", v, u, code="new-test") for v, u in (("1", "x"), ("2", "x"), ("3", "y"))]
    con = clean(patients=[patient("a")], observations=rows)
    assert rejected(con) == [("observations", 3, "unknown_unit")]


def test_stop_before_start_keeps_the_row_without_stop(clean, rejected):
    con = clean(patients=[patient("a")], medications=[medication("a", "2015-03-10", "2015-03-01")])
    assert rejected(con) == []
    assert con.execute("SELECT stop_date FROM medications").fetchone() == (None,)
    assert changes(con, "medications")["stop_before_start_blanked"] == 1


def test_rows_after_death_are_kept_and_flagged(clean, rejected):
    con = clean(patients=[patient("a", death="2015-12-31")], observations=[lab("a")])
    assert rejected(con) == []
    assert con.execute("SELECT after_death FROM observations").fetchone() == (True,)


def test_bad_patients_are_rejected_and_so_are_their_records(clean, rejected):
    con = clean(patients=[patient("a", birth="1990-02-30"), patient("b", death="1950-01-01"),
                          patient("c"), patient("c", birth="1970-01-01"), patient("")],
                conditions=[condition("a")])
    assert rejected(con) == [
        ("conditions", 1, "unknown_patient"),
        ("patients", 1, "invalid_birth_date"), ("patients", 2, "death_before_birth"),
        ("patients", 3, "conflicting_patient_id"), ("patients", 4, "conflicting_patient_id"),
        ("patients", 5, "missing_patient_id")]


def test_malformed_rows_are_logged_and_row_numbers_stay_correct(clean, rejected):
    con = clean(patients=[patient("a")], conditions=[
        condition("a"), ["too", "short"], condition("a", "2011-01-01"),
        condition("a") + ["extra", "cells"], condition("ghost")])
    assert rejected(con) == [("conditions", 2, "malformed_row"), ("conditions", 4, "malformed_row"),
                             ("conditions", 5, "unknown_patient")]


def test_commas_inside_quotes_are_not_malformed(clean, rejected):
    con = clean(patients=[patient("a")], conditions=[condition("a", name="Diabetes, type 2")])
    assert rejected(con) == []


def test_missing_file_and_missing_column_give_clear_errors(tmp_path):
    folder = write_folder(tmp_path / "data")
    (folder / "conditions.csv").write_text("START,STOP\n")
    with pytest.raises(InputError, match="conditions.csv is missing columns: PATIENT"):
        run(folder, tmp_path / "out")
    (folder / "patients.csv").unlink()
    with pytest.raises(InputError, match="Missing file: patients.csv"):
        run(folder, tmp_path / "out")


def test_outputs_contain_no_raw_values(tmp_path):
    folder = write_folder(tmp_path / "data", patients=[patient("raw-id-1"), patient("raw-id-2", "bad-date")],
                          conditions=[condition("raw-id-1"), condition("raw-id-9")],
                          observations=[lab("raw-id-1", "secret-value")])
    report = run(folder, tmp_path / "out")
    for name in HEADERS:
        r = report[name]
        assert r["rows_in"] == r["rows_kept"] + r["rows_rejected"]
    text = all_output_text(tmp_path / "out")
    assert "metformin" not in text and "Diabetes" in text   # proves the scan reads the database
    for raw in ("raw-id", "bad-date", "secret-value", "ssn-", "first-", "address-", "enc-"):
        assert raw not in text
    with (tmp_path / "out" / "rejects.csv").open() as f:
        assert next(csv.reader(f)) == ["file", "row_number", "rule", "reason"]


@pytest.mark.parametrize("label, expected", [
    ("24 HR Metformin hydrochloride 500 MG Extended Release Oral Tablet", "metformin"),
    ("Glipizide 5 MG / Metformin hydrochloride 500 MG Oral Tablet", "glipizide / metformin"),
    ("Sodium Chloride 9 MG/ML Injectable Solution", "sodium chloride"),
    ("Acetaminophen/Hydrocodone", "acetaminophen / hydrocodone"),
    ("Mirena 52 MG Intrauterine System", "levonorgestrel"),
    ("amLODIPine 2.5 MG Oral Tablet", "amlodipine"),
])
def test_generic_names(label, expected):
    assert generic_name(label) == expected


def test_broken_text_encoding_is_logged_not_fatal(clean, rejected, tmp_path):
    folder = write_folder(tmp_path / "raw", patients=[patient("a")], conditions=[condition("a")])
    with (folder / "conditions.csv").open("ab") as f:
        f.write(b"2010-01-01,,a,enc-a,1,\xff\xfe\r\n2011-01-01,,ghost,enc-a,1,ok\r\n")
    con = duckdb.connect()
    load_all(con, folder)
    normalize_all(con)
    assert rejected(con) == [("conditions", 2, "malformed_row"), ("conditions", 3, "unknown_patient")]
