"""Build small, made-up CSV folders. Nothing here is copied from data/."""
import csv

import duckdb

HEADERS = {
    "patients": ["Id", "BIRTHDATE", "DEATHDATE", "SSN", "FIRST", "LAST", "ADDRESS"],
    "conditions": ["START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "medications": ["START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "observations": ["DATE", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION", "VALUE", "UNITS", "TYPE"],
}


def patient(id, birth="1960-05-05", death=""):
    return [id, birth, death, f"ssn-{id}", f"first-{id}", f"last-{id}", f"address-{id}"]


def condition(id, start="2010-01-01", stop="", code="44054006", name="Diabetes"):
    return [start, stop, id, f"enc-{id}", code, name]


def medication(id, start="2015-03-10T08:00:00Z", stop="", name="Metformin hydrochloride 500 MG Oral Tablet"):
    return [start, stop, id, f"enc-{id}", "860975", name]


def lab(id, value="6.4", unit="%", date="2016-01-01T09:00:00Z", code="4548-4", name="HbA1c", type="numeric"):
    return [date, id, f"enc-{id}", code, name, value, unit, type]


def write_folder(folder, **rows):
    folder.mkdir(parents=True, exist_ok=True)
    for name, header in HEADERS.items():
        with (folder / f"{name}.csv").open("w", newline="") as f:
            csv.writer(f).writerows([header] + rows.get(name, []))
    return folder


def all_output_text(out):
    """Everything a reader of the output folder could see, with database values decompressed."""
    text = [p.read_bytes().decode("latin-1") for p in out.iterdir()]
    with duckdb.connect(str(out / "clinical.duckdb"), read_only=True) as con:
        for (table,) in con.execute("SHOW TABLES").fetchall():
            text += [str(row) for row in con.execute(f"FROM {table}").fetchall()]
    return "\n".join(text)
