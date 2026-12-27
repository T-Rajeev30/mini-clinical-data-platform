"""Generate a second, entirely made-up folder: different patients, plus deliberate mistakes."""
import random
from datetime import date, timedelta

from tests.helpers import condition, lab, medication, patient, write_folder


def generate(folder, seed, patients=300):
    pick = random.Random(seed)
    day = lambda first, last: first + timedelta(days=pick.randrange((last - first).days))
    rows = {"patients": [], "conditions": [], "medications": [], "observations": []}
    for i in range(patients):
        id = f"person-{seed}-{i:05d}"
        born = day(date(1940, 1, 1), date(2002, 1, 1))
        rows["patients"].append(patient(id, str(born)))
        if pick.random() < 0.7:
            rows["conditions"].append(condition(id, str(day(born, date(2020, 1, 1)))))
        if pick.random() < 0.7:
            label = pick.choice(["Metformin hydrochloride 500 MG Oral Tablet",
                                 "Glipizide 5 MG / Metformin hydrochloride 500 MG Oral Tablet"])
            start = born + timedelta(days=pick.randrange(16 * 365, 21 * 365))   # around the 18th birthday
            rows["medications"] += [medication(id, f"{start}T08:00:00Z", name=label)] * pick.choice([1, 1, 2])
            for _ in range(pick.randrange(4)):
                when = start + timedelta(days=pick.randrange(-2, 3))   # around the first metformin day
                value, unit = pick.choice([("5.7", "%"), ("5.8", "%"), ("7.1", "%"), ("48", "mmol/mol"),
                                           ("48", "%"), ("6.9", "mg/dL"), ("", "%")])
                rows["observations"].append(lab(id, value, unit, f"{when}T10:00:00Z"))
    rows["patients"].append(patient("person-with-bad-birth", "2001-02-30"))
    rows["conditions"].append(condition("person-with-bad-birth"))
    rows["medications"] += [medication("person-unknown"), medication("person-with-bad-birth", "2020-13-45")]
    rows["observations"].append(lab("person-unknown"))
    for name in rows:
        pick.shuffle(rows[name])
    return write_folder(folder, **rows)
