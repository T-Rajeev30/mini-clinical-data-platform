"""Command line: python -m clinical run --data <folder> --out <folder>"""
import argparse
import sys

import duckdb

from clinical.ingest import InputError
from clinical.pipeline import run
from clinical.report import print_report


def main():
    parser = argparse.ArgumentParser(prog="clinical")
    commands = parser.add_subparsers(dest="command", required=True)
    run_parser = commands.add_parser("run", help="clean a folder of CSV files")
    run_parser.add_argument("--data", required=True)
    run_parser.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        print_report(run(args.data, args.out))
    except InputError as error:
        sys.exit(f"Input error: {error}")
    except duckdb.Error as error:
        # DuckDB messages can quote cell values, so show only the kind of error.
        sys.exit(f"Database error: {type(error).__name__} (details hidden because they may quote patient data)")


if __name__ == "__main__":
    main()
