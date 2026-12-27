"""Command line: python -m clinical run | answer | serve | attack"""
import argparse
import sys

import duckdb
import uvicorn

from clinical.api import create_app
from clinical.attack import run_attacks
from clinical.audit import REFUSAL, Auditor
from clinical.ingest import InputError
from clinical.pipeline import open_database, run
from clinical.report import print_report
from clinical.research import research_patients


def answer(out):
    print("Patients 18+ at first metformin, with type 2 diabetes, and HbA1c > 5.7% on a later day:")
    with open_database(out) as con:
        auditor = Auditor.for_folder(con, out)
        for label, combinations in (("counting combination products", True), ("metformin alone only", False)):
            count = auditor.ask(research_patients(con, combinations=combinations))
            print(f"  {REFUSAL if count is None else count}  ({label})")


def main():
    parser = argparse.ArgumentParser(prog="clinical")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("run", "clean a folder of CSV files"), ("answer", "answer the research question"),
                            ("serve", "start the count API"), ("attack", "try to break the privacy rules")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--out", required=True)
        if name == "run":
            command.add_argument("--data", required=True)
        if name == "serve":
            command.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    try:
        if args.command == "run":
            print_report(run(args.data, args.out))
        elif args.command == "answer":
            answer(args.out)
        elif args.command == "attack":
            run_attacks(args.out)
        else:
            uvicorn.run(create_app(args.out), host="127.0.0.1", port=args.port)
    except InputError as error:
        sys.exit(f"Input error: {error}")
    except duckdb.Error as error:
        # DuckDB messages can quote cell values, so show only the kind of error.
        sys.exit(f"Database error: {type(error).__name__} (details hidden because they may quote patient data)")


if __name__ == "__main__":
    main()
