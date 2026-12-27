"""The full pipeline, one step per line."""
import tempfile
from pathlib import Path

import duckdb

from clinical.ingest import load_all
from clinical.normalize import normalize_all
from clinical.report import build_report, write_outputs


def run(data, out):
    Path(out).mkdir(parents=True, exist_ok=True)
    # Raw rows live in memory. If DuckDB spills to disk, the spill folder is deleted on exit.
    with tempfile.TemporaryDirectory(prefix="clinical-") as spill, duckdb.connect() as con:
        con.execute("SET memory_limit = '4GB'")
        con.execute("SET threads = 4")
        con.execute("SET temp_directory = $path", {"path": spill})
        load_all(con, data)
        normalize_all(con)
        report = build_report(con)
        write_outputs(con, report, out)
    return report
