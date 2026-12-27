"""Answer the research question straight from the raw CSV files.

Deliberately uses plain Python only: no DuckDB and nothing from the clinical package.
Usage: python tests/independent_check.py --data <folder>
"""
import argparse
import csv
from datetime import date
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


def had_18th_birthday(born, when):
    try:
        birthday = born.replace(year=born.year + 18)
    except ValueError:   # born on 29 February
        birthday = date(born.year + 18, 3, 1)
    return when >= birthday


def hba1c_percent(value, unit):
    try:
        number = float(value)
    except ValueError:
        return None
    if unit == "mmol/mol":
        number = number * 0.09148 + 2.152
    elif unit != "%":
        return None
    return number if 2 <= number <= 20 else None


def research_answer(folder):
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
                if r["CODE"] == "44054006" and usable(r["PATIENT"], day(r["START"]))}
    first = {}
    for r in rows(folder, "medications.csv"):
        id, when = r["PATIENT"], day(r["START"])
        if "metformin" in r["DESCRIPTION"].lower() and r["CODE"] and usable(id, when):
            first[id] = min(when, first.get(id, when))
    adults = {id for id in first if id in diabetic and had_18th_birthday(born[id], first[id])}
    found = set()
    for r in rows(folder, "observations.csv"):
        id = r["PATIENT"]
        if r["CODE"] == "4548-4" and id in adults:
            when, value = day(r["DATE"]), hba1c_percent(r["VALUE"], r["UNITS"])
            if value is not None and value > 5.7 and usable(id, when) and when > first[id]:
                found.add(id)
    return len(found)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", required=True)
    count = research_answer(parser.parse_args().data)
    print(count if count >= 10 else "Under 10: not shown")
