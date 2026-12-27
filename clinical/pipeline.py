"""The full pipeline, one step per line."""
from pathlib import Path

import duckdb

from clinical import privacy
from clinical.ingest import load_all
from clinical.normalize import normalize_all
from clinical.report import build_report, write_outputs
from clinical.research import research_count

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
    finally:
        unfinished.unlink(missing_ok=True)
    return report


def check_shift_keeps_answer(con):
    for combinations in (True, False):
        if research_count(con, "unshifted", combinations) != research_count(con, "safe", combinations):
            raise AssertionError("Date shifting changed the research answer")
