"""Answer the research question straight from the raw CSV files.

Deliberately uses plain Python only: no DuckDB and nothing from the clinical package.
Usage: python tests/independent_check.py --data <folder>
"""
import argparse
import csv
import operator
from datetime import date, timedelta
from pathlib import Path

csv.field_size_limit(10**9)


def rows(folder, name):
    with open(Path(folder) / name, newline="", encoding="utf-8-sig", errors="replace") as f:
        reader = csv.reader(f)
        header = next(reader)
        for cells in reader:
            if len(cells) == len(header):
                yield {k: v.strip() for k, v in zip(header, cells)}


def day(text):
    try:
        return date(int(text[0:4]), int(text[5:7]), int(text[8:10])) if text[4] == text[7] == "-" else None
    except (ValueError, IndexError):
        return None


def had_birthday(born, years, when):
    try:
        birthday = born.replace(year=born.year + years)
    except ValueError:   # born on 29 February
        birthday = date(born.year + years, 3, 1)
    return when >= birthday


def lab_number(code, value, unit, lab_unit):
    try:
        number = float(value)
    except ValueError:
        return None
    if code != "4548-4":   # other tests: only results already in the unit we were told to expect
        return number if unit == lab_unit else None
    if unit == "mmol/mol":
        number = number * 0.09148 + 2.152
    elif unit != "%":
        return None
    return number if 2 <= number <= 20 else None


COMPARE = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}


def research_answer(folder, drug="metformin", diagnosis="44054006", lab="4548-4", compare=">", value=5.7,
                    min_age=18, within_days=None, lab_unit="%"):
    today = date.today()
    details = {}
    for r in rows(folder, "patients.csv"):
        details.setdefault(r["Id"], set()).add(tuple(r.items()))
    born = {}
    for id, versions in details.items():
        r = dict(next(iter(versions)))
        birth, death = day(r["BIRTHDATE"]), day(r["DEATHDATE"])
        bad_death = r["DEATHDATE"] and (death is None or death > today or (birth and death < birth))
        if id and len(versions) == 1 and birth and birth <= today and not bad_death:
            born[id] = birth

    def usable(id, when):
        return id in born and when is not None and born[id] <= when <= today

    diabetic = {r["PATIENT"] for r in rows(folder, "conditions.csv")
                if r["CODE"] == diagnosis and usable(r["PATIENT"], day(r["START"]))}
    first = {}
    for r in rows(folder, "medications.csv"):
        id, when = r["PATIENT"], day(r["START"])
        if drug in r["DESCRIPTION"].lower() and r["CODE"] and usable(id, when):
            first[id] = min(when, first.get(id, when))
    adults = {id for id in first if id in diabetic and had_birthday(born[id], min_age, first[id])}
    found = set()
    for r in rows(folder, "observations.csv"):
        id = r["PATIENT"]
        if r["CODE"] == lab and id in adults:
            when, number = day(r["DATE"]), lab_number(lab, r["VALUE"], r["UNITS"], lab_unit)
            if number is None or not usable(id, when) or when <= first[id]:
                continue
            if within_days and when > first[id] + timedelta(days=within_days):
                continue
            if COMPARE[compare](number, value):
                found.add(id)
    return len(found)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    parser.add_argument("--drug", default="metformin")
    parser.add_argument("--diagnosis", default="44054006")
    parser.add_argument("--lab", default="4548-4")
    parser.add_argument("--lab-unit", default="%")
    parser.add_argument("--operator", default=">", choices=COMPARE, dest="compare")
    parser.add_argument("--value", default=5.7, type=float)
    parser.add_argument("--min-age", default=18, type=int)
    parser.add_argument("--within-days", type=int)
    args = vars(parser.parse_args())
    count = research_answer(args.pop("data"), **args)
    print(count if count >= 10 else "Under 10: not shown")
