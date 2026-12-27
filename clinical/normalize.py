"""Apply the cleaning rules.

For each file: parse -> pick the first rule each row breaks -> log those rows -> keep the rest.
Rules are (name, reason, SQL condition). To add a rule, add a line to a list.
Reasons are fixed text: they never quote the row, so the reject log cannot leak patient data.
"""
from pathlib import Path

from clinical.drugs import generic_name

REFERENCE = Path(__file__).parent / "reference"

# YYYY-MM-DD, optionally followed by a time. We keep the calendar date as written.
DATE_SHAPE = r"^\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$"


def as_date(column):
    return f"CASE WHEN regexp_matches(trim({column}), '{DATE_SHAPE}') " \
           f"THEN try_cast(left(trim({column}), 10) AS DATE) END"


def as_text(column):
    return f"nullif(trim({column}), '')"


DUPLICATE = ("exact_duplicate", "Every column repeats an earlier row", "is_duplicate")

PATIENT_REJECTS = [
    DUPLICATE,
    ("missing_patient_id", "Patient ID is blank", "patient_id IS NULL"),
    ("conflicting_patient_id", "Patient ID appears on rows with different details; cannot tell which is right",
     "copies > 1"),
    ("invalid_birth_date", "Birth date is blank or not a real date", "birth_date IS NULL"),
    ("future_birth_date", "Birth date is in the future", "birth_date > current_date"),
    ("invalid_death_date", "Death date is not a real date", "death_text IS NOT NULL AND death_date IS NULL"),
    ("future_death_date", "Death date is in the future", "death_date > current_date"),
    ("death_before_birth", "Death date is before birth date", "death_date < birth_date"),
]


def event_rejects(date):
    """Rules shared by conditions, medications and observations."""
    return [
        DUPLICATE,
        ("missing_patient_id", "Patient ID is blank", "patient_id IS NULL"),
        ("unknown_patient", "Patient is not in the cleaned patients file", "birth_date IS NULL"),
        ("missing_code", "Code is blank", "code IS NULL"),
        ("invalid_date", "Event date is blank or not a real date", f"{date} IS NULL"),
        ("before_birth", "Event date is before the patient's birth", f"{date} < birth_date"),
        ("future_date", "Event date is in the future", f"{date} > current_date"),
    ]


OBSERVATION_REJECTS = event_rejects("event_date") + [
    ("missing_value", "Result is blank", "value_text IS NULL"),
    ("not_a_number", "Numeric result is not a number", "is_numeric AND raw_value IS NULL"),
    ("missing_unit", "Numeric result has no unit", "is_numeric AND unit IS NULL"),
    ("unknown_unit", "Unit differs from this test's standard and we have no formula to convert it",
     "is_numeric AND value IS NULL"),
    ("value_contradicts_unit", "Result is impossible in the unit it is labelled with",
     "is_numeric AND (value < low OR value > high)"),
]

# Rows we keep but alter or flag.
STOP_CHANGES = [
    ("stop_unreadable_blanked", "STOP is not a real date, so it was blanked",
     "stop_text IS NOT NULL AND parsed_stop IS NULL"),
    ("stop_before_start_blanked", "STOP is before START, so STOP was blanked", "stop_is_early"),
]
AFTER_DEATH = ("after_death_flagged", "Dated after the patient's death; kept and flagged", "after_death")
TIME_DROPPED = ("time_dropped", "Timestamp reduced to its calendar date as written", "had_time")

CONDITION_CHANGES = STOP_CHANGES + [TIME_DROPPED, AFTER_DEATH]
MEDICATION_CHANGES = CONDITION_CHANGES + [
    ("drug_name_simplified", "Label replaced by the generic drug name", "drug <> description"),
]
OBSERVATION_CHANGES = [
    TIME_DROPPED,
    AFTER_DEATH,
    ("unit_relabelled", "Unit rewritten in its standard form; number unchanged",
     "is_numeric AND unit <> standard_unit AND value = raw_value OR is_numeric AND unit_text <> unit"),
    ("unit_converted", "Number converted to the test's standard unit", "is_numeric AND value <> raw_value"),
    ("hba1c_below_4_flagged", "HbA1c under 4% is rarely seen in people; kept and reported",
     "code = '4548-4' AND value < 4"),
]


def normalize_all(con):
    con.execute("CREATE TABLE changes (file TEXT, rule TEXT, reason TEXT, row_count BIGINT)")
    normalize_patients(con)
    normalize_periods(con, "conditions", "NULL", CONDITION_CHANGES)
    build_drug_names(con)
    normalize_periods(con, "medications", "(SELECT generic FROM drug_names d WHERE d.label = r.DESCRIPTION)",
                      MEDICATION_CHANGES)
    normalize_observations(con)


def mark_duplicates(con, name):
    """The first of a set of identical rows is kept; the later ones are duplicates."""
    con.execute(f"""
        CREATE TABLE firsts AS
        SELECT min(row_number) AS row_number FROM raw_{name}
        GROUP BY {', '.join(f'"{c}"' for c in raw_columns(con, name))}""")


def raw_columns(con, name):
    return [row[0] for row in con.execute(f"DESCRIBE raw_{name}").fetchall() if row[0] != "row_number"]


def split_rows(con, name, rejects, changes, keep_columns):
    """Send each staged row to either the reject log or the clean table, never both, never neither."""
    con.execute("DROP TABLE firsts")
    cases = " ".join(f"WHEN {condition} THEN '{rule}'" for rule, _, condition in rejects)
    con.execute(f"CREATE TABLE judged AS SELECT *, CASE {cases} END AS broken_rule FROM staged")
    con.execute("DROP TABLE staged")
    for rule, reason, _ in rejects:
        con.execute("INSERT INTO rejects SELECT ?, row_number, ?, ? FROM judged WHERE broken_rule = ?",
                    [name, rule, reason, rule])
    for rule, reason, condition in changes:
        con.execute(f"""INSERT INTO changes SELECT ?, ?, ?, count(*) FROM judged
                        WHERE broken_rule IS NULL AND ({condition})""", [name, rule, reason])
    con.execute(f"CREATE TABLE {name} AS SELECT {keep_columns} FROM judged WHERE broken_rule IS NULL")
    con.execute("DROP TABLE judged")
    check_row_counts(con, name)


def check_row_counts(con, name):
    rows_in, kept, logged = row_counts(con, name)
    if rows_in != kept + logged:
        raise AssertionError(f"{name}: {rows_in} rows in, but {kept} kept + {logged} logged")


def row_counts(con, name):
    loaded = con.execute(f"SELECT count(*) FROM raw_{name}").fetchone()[0]
    malformed, logged = con.execute("""
        SELECT count(*) FILTER (rule = 'malformed_row'), count(*) FROM rejects WHERE file = ?""",
                                    [name]).fetchone()
    kept = con.execute(f"SELECT count(*) FROM {name}").fetchone()[0]
    return loaded + malformed, kept, logged


def normalize_patients(con):
    mark_duplicates(con, "patients")
    con.execute(f"""
        CREATE TABLE staged AS
        WITH parsed AS (
            SELECT row_number, {as_text('Id')} AS patient_id,
                   {as_date('BIRTHDATE')} AS birth_date,
                   {as_text('DEATHDATE')} AS death_text, {as_date('DEATHDATE')} AS death_date,
                   row_number NOT IN (SELECT row_number FROM firsts) AS is_duplicate
            FROM raw_patients)
        SELECT *, count(*) FILTER (NOT is_duplicate) OVER (PARTITION BY patient_id) AS copies FROM parsed""")
    split_rows(con, "patients", PATIENT_REJECTS, [], "patient_id, birth_date, death_date")


def normalize_periods(con, name, drug, changes):
    """Conditions and medications: records with a START and a STOP."""
    mark_duplicates(con, name)
    con.execute(f"""
        CREATE TABLE staged AS
        WITH parsed AS (
            SELECT row_number, {as_text('PATIENT')} AS patient_id, {as_text('ENCOUNTER')} AS encounter_id,
                   {as_text('CODE')} AS code, {as_text('DESCRIPTION')} AS description, {drug} AS drug,
                   {as_date('START')} AS start_date, length(trim(START)) > 10 AS had_time,
                   {as_text('STOP')} AS stop_text, {as_date('STOP')} AS parsed_stop,
                   row_number NOT IN (SELECT row_number FROM firsts) AS is_duplicate
            FROM raw_{name} r)
        SELECT parsed.*, birth_date,
               coalesce(parsed_stop < start_date, false) AS stop_is_early,
               CASE WHEN parsed_stop >= start_date THEN parsed_stop END AS stop_date,
               coalesce(start_date > death_date, false) AS after_death
        FROM parsed LEFT JOIN patients USING (patient_id)""")
    extra = ", drug" if name == "medications" else ""
    split_rows(con, name, event_rejects("start_date"), changes,
               f"patient_id, encounter_id, code, description{extra}, start_date, stop_date, after_death")


def build_drug_names(con):
    con.execute("CREATE TABLE drug_names (label TEXT, generic TEXT)")
    labels = con.execute("""SELECT DISTINCT DESCRIPTION FROM raw_medications
                            WHERE trim(DESCRIPTION) <> ''""").fetchall()
    if labels:
        con.executemany("INSERT INTO drug_names VALUES (?, ?)", [(x, generic_name(x)) for (x,) in labels])


def load_reference(con, name):
    con.execute(f"CREATE TABLE {name} AS SELECT * FROM read_csv(?, header = true)",
                [str(REFERENCE / f"{name}.csv")])


def normalize_observations(con):
    for name in ("unit_aliases", "lab_units", "unit_conversions"):
        load_reference(con, name)
    mark_duplicates(con, "observations")
    con.execute(f"""
        CREATE TABLE parsed AS
        SELECT o.* EXCLUDE (number), CASE WHEN isfinite(number) THEN number END AS raw_value,
               coalesce(a.standard, unit_text) AS unit
        FROM (SELECT row_number, {as_text('PATIENT')} AS patient_id, {as_text('ENCOUNTER')} AS encounter_id,
                     {as_text('CODE')} AS code, {as_text('DESCRIPTION')} AS description,
                     {as_date('DATE')} AS event_date, length(trim(DATE)) > 10 AS had_time,
                     {as_text('VALUE')} AS value_text, try_cast(trim(VALUE) AS DOUBLE) AS number,
                     {as_text('UNITS')} AS unit_text,
                     coalesce(lower(trim(TYPE)), '') <> 'text' AS is_numeric,
                     row_number NOT IN (SELECT row_number FROM firsts) AS is_duplicate
              FROM raw_observations) o
        LEFT JOIN unit_aliases a ON a.written = o.unit_text""")

    # Standard unit: ours if we list the test, otherwise the unit this folder uses most for it.
    con.execute("""
        CREATE TABLE standard_units AS
        SELECT code, coalesce(any_value(l.standard_unit), arg_max(unit, (n, unit))) AS standard_unit,
               any_value(low) AS low, any_value(high) AS high
        FROM (SELECT code, unit, count(*) AS n FROM parsed
              WHERE is_numeric AND unit IS NOT NULL GROUP BY code, unit)
        LEFT JOIN lab_units l USING (code) GROUP BY code""")
    con.execute("""
        CREATE TABLE staged AS
        SELECT p.*, birth_date, standard_unit, low, high,
               CASE WHEN p.unit = s.standard_unit THEN raw_value
                    ELSE raw_value * c.factor + c.shift END AS value,
               coalesce(event_date > death_date, false) AS after_death
        FROM parsed p
        LEFT JOIN patients USING (patient_id)
        LEFT JOIN standard_units s ON s.code = p.code
        LEFT JOIN unit_conversions c ON c.code = p.code AND c.from_unit = p.unit""")
    con.execute("DROP TABLE parsed")
    split_rows(con, "observations", OBSERVATION_REJECTS, OBSERVATION_CHANGES, """
        patient_id, encounter_id, code, description, event_date,
        CASE WHEN is_numeric THEN value END AS value,
        CASE WHEN is_numeric THEN standard_unit END AS unit,
        CASE WHEN NOT is_numeric THEN value_text END AS text_value, after_death""")
