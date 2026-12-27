"""Command line: python -m clinical run | answer | serve | attack"""
import argparse
import sys
from dataclasses import fields

import duckdb
import uvicorn

from clinical.api import create_app
from clinical.attack import run_attacks
from clinical.audit import REFUSAL, Auditor
from clinical.ingest import InputError
from clinical.pipeline import open_database, run
from clinical.report import print_report
from clinical.research import OPERATORS, Question, research_patients


def answer(out, question):
    print(question)
    with open_database(out) as con:
        auditor = Auditor.for_folder(con, out)
        for label, combinations in (("counting combination products", True), ("that drug alone only", False)):
            count = auditor.ask(research_patients(con, question=question, combinations=combinations))
            print(f"  {REFUSAL if count is None else count}  ({label})")


def add_question_options(command):
    """Change any part of the research question. Without options it is the hackathon's question."""
    default = Question()
    command.add_argument("--drug", default=default.drug, help="generic name")
    command.add_argument("--diagnosis", default=default.diagnosis, help="SNOMED code")
    command.add_argument("--lab", default=default.lab, help="LOINC code")
    command.add_argument("--operator", default=default.operator, choices=OPERATORS)
    command.add_argument("--value", default=default.value, type=float)
    command.add_argument("--min-age", default=default.min_age, type=int, help="age at first dose")
    command.add_argument("--within-days", type=int, help="only labs this soon after the first dose")


def main():
    parser = argparse.ArgumentParser(prog="clinical")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in (("run", "clean a folder of CSV files"), ("answer", "answer the research question"),
                            ("serve", "start the website and count API"), ("attack", "try to break the privacy rules")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--out", required=True)
        if name == "run":
            command.add_argument("--data", required=True)
        if name == "serve":
            command.add_argument("--port", type=int, default=8000)
        if name == "answer":
            add_question_options(command)
    args = parser.parse_args()
    try:
        if args.command == "run":
            print_report(run(args.data, args.out))
        elif args.command == "answer":
            options = {f.name: getattr(args, f.name) for f in fields(Question)}
            answer(args.out, Question(**options))
        elif args.command == "attack":
            run_attacks(args.out)
        else:
            print(f"Open http://127.0.0.1:{args.port} in a browser. Press Ctrl+C to stop.")
            uvicorn.run(create_app(args.out), host="127.0.0.1", port=args.port)
    except InputError as error:
        sys.exit(f"Input error: {error}")
    except duckdb.Error as error:
        # DuckDB messages can quote cell values, so show only the kind of error.
        sys.exit(f"Database error: {type(error).__name__} (details hidden because they may quote patient data)")


if __name__ == "__main__":
    main()
