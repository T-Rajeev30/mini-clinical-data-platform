"""Replace patient IDs, compute ages, shift dates, and write only the safe columns to disk.

    clean tables (raw IDs, real dates)  ->  unshifted.* (pseudonyms, ages, real dates)  ->  safe.* (shifted)

The first two exist only in memory. Encounter IDs, free-text results and every column of
patients.csv except birth and death dates are never copied.
"""
import hashlib
import hmac
import os
import secrets
from pathlib import Path

from clinical.ingest import InputError

SECRET_VARIABLE = "CLINICAL_SECRET"
SECRET_FILE = Path(".clinical.secret")   # git-ignored
MIN_SECRET_LENGTH = 32
MAX_SHIFT_DAYS = 365


def load_secret():
    """Use the environment variable, else the local file, creating it on first use."""
    if SECRET_VARIABLE in os.environ:
        secret, source = os.environ[SECRET_VARIABLE], SECRET_VARIABLE
    else:
        if not SECRET_FILE.exists():
            # 0o600: only the current user can read it.
            with open(os.open(SECRET_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
                f.write(secrets.token_hex(32))
        secret, source = SECRET_FILE.read_text().strip(), str(SECRET_FILE)
    if len(secret) < MIN_SECRET_LENGTH:
        raise InputError(f"The secret in {source} must have at least {MIN_SECRET_LENGTH} characters")
    return secret.encode()


def keyed_hash(secret, purpose, patient_id):
    # The purpose keeps the two uses independent: a pseudonym says nothing about the date shift.
    return hmac.new(secret, f"{purpose}:{patient_id}".encode(), hashlib.sha256)


def pseudonym(secret, patient_id):
    return keyed_hash(secret, "patient", patient_id).hexdigest()[:32]


def shift_days(secret, patient_id):
    """A whole number of days from -365 to 365, never 0."""
    number = int.from_bytes(keyed_hash(secret, "shift", patient_id).digest()[:8], "big") % (2 * MAX_SHIFT_DAYS)
    return number - MAX_SHIFT_DAYS if number < MAX_SHIFT_DAYS else number - MAX_SHIFT_DAYS + 1


def age_sql(birth, event):
    """Completed years. Someone born on 29 February has their birthday on 1 March in other years."""
    return f"""(year({event}) - year({birth})
        - CASE WHEN month({event}) * 100 + day({event}) < month({birth}) * 100 + day({birth})
               THEN 1 ELSE 0 END)"""


# table: (event date column, its other dates, its remaining safe columns)
EVENT_TABLES = {
    "conditions": ("start_date", ["stop_date"], ["code", "description", "after_death"]),
    "medications": ("start_date", ["stop_date"], ["code", "description", "drug", "after_death"]),
    "observations": ("event_date", [], ["code", "description", "value", "unit", "after_death"]),
}


def make_keys(con, secret):
    ids = [row[0] for row in con.execute("SELECT patient_id FROM patients").fetchall()]
    con.execute("CREATE TABLE keys (patient_id TEXT, patient TEXT, shift INTEGER)")
    con.execute("INSERT INTO keys SELECT unnest($ids), unnest($names), unnest($shifts)::INTEGER", {
        "ids": ids,
        "names": [pseudonym(secret, i) for i in ids],
        "shifts": [shift_days(secret, i) for i in ids]})


def build_unshifted(con):
    con.execute("CREATE SCHEMA unshifted")
    con.execute("""CREATE TABLE unshifted.patients AS
                   SELECT patient, birth_date, death_date FROM patients JOIN keys USING (patient_id)""")
    for name, (event, dates, others) in EVENT_TABLES.items():
        con.execute(f"""
            CREATE TABLE unshifted.{name} AS
            SELECT patient, {', '.join([event] + dates + others)}, {age_sql('birth_date', event)} AS age
            FROM {name} JOIN keys USING (patient_id) JOIN patients USING (patient_id)""")


def build_safe(con):
    """Every date moves by its patient's shift. Sorting by pseudonym hides the order of the input files."""
    con.execute("""CREATE TABLE safe.patients AS
                   SELECT patient, birth_date + shift AS birth_date, death_date + shift AS death_date
                   FROM unshifted.patients JOIN keys USING (patient) ORDER BY patient""")
    for name, (event, dates, others) in EVENT_TABLES.items():
        shifted = ", ".join(f"{d} + shift AS {d}" for d in [event] + dates)
        con.execute(f"""
            CREATE TABLE safe.{name} AS
            SELECT patient, {shifted}, {', '.join(others)}, age
            FROM unshifted.{name} JOIN keys USING (patient) ORDER BY patient, {event}, code""")


def count_changed_ages(con):
    """Rows whose age would be wrong if we recalculated it from the shifted dates."""
    return {name: con.execute(f"""
                SELECT count(*) FROM safe.{name} JOIN safe.patients USING (patient)
                WHERE age <> {age_sql('birth_date', event)}""").fetchone()[0]
            for name, (event, _, _) in EVENT_TABLES.items()}


def check_no_identifiers(con):
    """Stop before saving if a label in the clean data quotes an ID number or address from patients.csv."""
    present = [r[0] for r in con.execute("DESCRIBE raw_patients").fetchall()]
    columns = [c for c in ("Id", "SSN", "DRIVERS", "PASSPORT", "ADDRESS") if c in present]
    identifiers = " UNION ".join(f'SELECT trim("{c}") AS secret_text FROM raw_patients' for c in columns)
    labels = """SELECT code AS label FROM safe.conditions UNION SELECT description FROM safe.conditions
                UNION SELECT code FROM safe.medications UNION SELECT description FROM safe.medications
                UNION SELECT drug FROM safe.medications
                UNION SELECT code FROM safe.observations UNION SELECT description FROM safe.observations
                UNION SELECT unit FROM safe.observations"""
    found = con.execute(f"""SELECT count(*) FROM ({labels}) JOIN ({identifiers})
                            ON length(secret_text) >= 8 AND contains(lower(label), lower(secret_text))
                         """).fetchone()[0]
    if found:
        raise InputError("A code or description contains a patient identifier; nothing was saved")
