"""The full pipeline, one step per line."""
from pathlib import Path

import duckdb

from clinical import privacy
from clinical.audit import Auditor
from clinical.ingest import InputError, load_all
from clinical.normalize import normalize_all
from clinical.report import build_report, write_outputs
from clinical.research import research_patients

DATABASE = "clinical.duckdb"


def run(data, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    secret = privacy.load_secret()
    unfinished = out / f"{DATABASE}.new"
    unfinished.unlink(missing_ok=True)
    try:
        with duckdb.connect() as con:   # in memory
            con.execute("SET memory_limit = '4GB'")
            con.execute("SET threads = 4")
            con.execute("SET temp_directory = ''")   # never spill raw rows to disk
            load_all(con, data)
            normalize_all(con)
            privacy.make_keys(con, secret)
            privacy.build_unshifted(con)
            con.execute(f"ATTACH '{str(unfinished).replace(chr(39), chr(39) * 2)}' AS safe")
            privacy.build_safe(con)
            privacy.check_no_identifiers(con)
            check_shift_keeps_answer(con)
            report = build_report(con)
            report["ages_wrong_if_recalculated_after_shifting"] = privacy.count_changed_ages(con)
            write_outputs(con, report, out)
            con.execute("DETACH safe")
        unfinished.replace(out / DATABASE)   # the old database stays until the new one is complete
        register_research_answer(out)
    finally:
        unfinished.unlink(missing_ok=True)
    return report


def check_shift_keeps_answer(con):
    for combinations in (True, False):
        before = research_patients(con, "unshifted", combinations=combinations)
        if before != research_patients(con, "safe", combinations=combinations):
            raise AssertionError("Date shifting changed the research answer")


def open_database(out):
    path = Path(out) / DATABASE
    if not path.is_file():
        raise InputError(f"No {DATABASE} in the output folder. Run the pipeline first.")
    return duckdb.connect(str(path), read_only=True)


def register_research_answer(out):
    """We publish this answer, so the auditor must treat it as known before any other query."""
    with open_database(out) as con:
        Auditor.for_folder(con, out).ask(research_patients(con))
