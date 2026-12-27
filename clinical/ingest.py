"""Load the four CSV files as text, so bad values reach our rules instead of crashing the loader."""
import csv
from pathlib import Path

REQUIRED = {
    "patients": ["Id", "BIRTHDATE", "DEATHDATE"],
    "conditions": ["START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "medications": ["START", "STOP", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION"],
    "observations": ["DATE", "PATIENT", "ENCOUNTER", "CODE", "DESCRIPTION", "VALUE", "UNITS", "TYPE"],
}


class InputError(Exception):
    """A problem with the input folder. Messages never contain cell values."""


def load_all(con, folder):
    con.execute("CREATE TABLE rejects (file TEXT, row_number BIGINT, rule TEXT, reason TEXT)")
    for name in REQUIRED:
        load_file(con, name, Path(folder) / f"{name}.csv")


def load_file(con, name, path):
    """Create raw_<name>: every column as text plus row_number (1 = first row under the header)."""
    columns = read_header(path, REQUIRED[name])
    con.execute(f"""
        CREATE TABLE loaded AS
        SELECT row_number() OVER () AS n, * FROM read_csv(
            $path, columns = $columns, header = true, auto_detect = false, delim = ',',
            quote = '"', escape = '"', null_padding = false, max_line_size = 10000000,
            store_rejects = true, rejects_table = 'bad_lines', rejects_scan = 'bad_scans',
            rejects_limit = 0)""", {"path": str(path), "columns": {c: "VARCHAR" for c in columns}})

    # Lines DuckDB could not split into the right columns. Line 1 is the header.
    con.execute("""
        CREATE TABLE malformed AS
        SELECT line - 1 AS row_number, row_number() OVER (ORDER BY line) AS i
        FROM (SELECT DISTINCT line FROM bad_lines)""")
    con.execute("""
        INSERT INTO rejects
        SELECT ?, row_number, 'malformed_row', 'Row does not have the same columns as the header'
        FROM malformed""", [name])

    # The loader numbers only the rows it could read, so add back the malformed ones before each.
    con.execute(f"""
        CREATE TABLE raw_{name} AS
        SELECT n + (SELECT count(*) FROM malformed m WHERE m.row_number - m.i < n) AS row_number,
               loaded.* EXCLUDE (n)
        FROM loaded""")
    for table in ("loaded", "malformed", "bad_lines", "bad_scans"):
        con.execute(f"DROP TABLE {table}")


def read_header(path, required):
    if not path.is_file():
        raise InputError(f"Missing file: {path.name}")
    with path.open(newline="", encoding="utf-8-sig", errors="replace") as f:
        columns = next(csv.reader(f), [])
    missing = [c for c in required if c not in columns]
    if missing:
        raise InputError(f"{path.name} is missing columns: {', '.join(missing)}")
    return columns
