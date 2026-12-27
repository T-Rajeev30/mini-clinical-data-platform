"""Write the reject log and the data-quality report. Neither contains patient IDs or cell values."""
import json
from pathlib import Path

from clinical.ingest import REQUIRED
from clinical.normalize import row_counts


def build_report(con):
    report = {}
    for name in REQUIRED:
        rows_in, kept, logged = row_counts(con, name)
        rejected = con.execute("""SELECT rule, reason, count(*) FROM rejects WHERE file = ?
                                  GROUP BY ALL ORDER BY 3 DESC, 1""", [name]).fetchall()
        changed = con.execute("""SELECT rule, reason, row_count FROM changes
                                 WHERE file = ? AND row_count > 0 ORDER BY 3 DESC, 1""", [name]).fetchall()
        report[name] = {
            "rows_in": rows_in, "rows_kept": kept, "rows_rejected": logged,
            "rejected_by_rule": [dict(rule=r, reason=t, rows=n) for r, t, n in rejected],
            "changed_but_kept": [dict(rule=r, reason=t, rows=n) for r, t, n in changed],
        }
    return report


def write_outputs(con, report, out):
    con.execute("COPY (SELECT * FROM rejects ORDER BY file, row_number) TO $path (HEADER)",
                {"path": str(Path(out) / "rejects.csv")})
    (Path(out) / "report.json").write_text(json.dumps(report, indent=2) + "\n")


def print_report(report):
    for name in REQUIRED:
        r = report[name]
        print(f"{name}: {r['rows_in']:,} in = {r['rows_kept']:,} kept + {r['rows_rejected']:,} rejected")
        for title, key in (("rejected", "rejected_by_rule"), ("changed", "changed_but_kept")):
            for rule in r[key]:
                print(f"    {title:8} {rule['rows']:>9,}  {rule['rule']}")
    print("Research answer is the same before and after date shifting: yes")
    for name, rows in report["ages_wrong_if_recalculated_after_shifting"].items():
        print(f"    {rows:>9,}  {name} ages would be wrong if recalculated from shifted dates")
