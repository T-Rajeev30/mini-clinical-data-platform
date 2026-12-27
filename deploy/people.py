"""Invent patients for the public demo. Nothing here comes from the hackathon data."""
import random
from datetime import date, timedelta

from tests.helpers import condition, lab, medication, patient, write_folder

ILLNESSES = [("44054006", "Diabetes", 0.30), ("59621000", "Hypertension", 0.35), ("55822004", "Hyperlipidemia", 0.30),
             ("195967001", "Asthma", 0.12), ("271737000", "Anemia (disorder)", 0.15), ("444814009", "Viral sinusitis (disorder)", 0.08)]
# drug label, and how likely it is with and without the illness it treats
DRUGS = [("Metformin hydrochloride 500 MG Oral Tablet", "44054006", 0.70, 0.02),
         ("Lisinopril 10 MG Oral Tablet", "59621000", 0.60, 0.03),
         ("Simvastatin 20 MG Oral Tablet", "55822004", 0.60, 0.04),
         ("Amlodipine 5 MG Oral Tablet", "59621000", 0.30, 0.02),
         # Most people with sinusitis take one of these two, so "neither" is a tiny group for the attack test to find.
         ("Amoxicillin 250 MG Oral Capsule", "444814009", 0.80, 0.05),
         ("Ibuprofen 200 MG Oral Tablet", "444814009", 0.75, 0.08),
         ("Acetaminophen 325 MG Oral Tablet", None, 0.40, 0.40)]
# code, name, unit, illness that raises it, usual range, raised range
LABS = [("4548-4", "Hemoglobin A1c/Hemoglobin.total in Blood", "%", "44054006", (4.8, 5.8), (5.5, 9.5)),
        ("2093-3", "Total Cholesterol", "mg/dL", "55822004", (140, 200), (180, 280)),
        ("8480-6", "Systolic Blood Pressure", "mm[Hg]", "59621000", (100, 135), (125, 175))]


def invent(folder, patients=1500, seed=2026):
    pick = random.Random(seed)
    rows = {"patients": [], "conditions": [], "medications": [], "observations": []}
    for i in range(patients):
        id = f"made-up-{i:05d}"
        rows["patients"].append(patient(id, str(date(1935, 1, 1) + timedelta(days=pick.randrange(25000)))))
        ill = {code for code, _, chance in ILLNESSES if pick.random() < chance}
        rows["conditions"] += [condition(id, "2011-04-02", code=code, name=name) for code, name, _ in ILLNESSES if code in ill]
        for label, treats, chance, otherwise in DRUGS:
            if pick.random() < (chance if treats in ill else otherwise):
                start = date(2012, 1, 1) + timedelta(days=pick.randrange(1500))
                rows["medications"].append(medication(id, f"{start}T08:00:00Z", name=label))
        for code, name, unit, raised_by, usual, raised in LABS:
            for _ in range(pick.randrange(1, 4)):
                value = round(pick.uniform(*(raised if raised_by in ill else usual)), 1)
                day = date(2012, 6, 1) + timedelta(days=pick.randrange(2500))
                # A few deliberate mistakes, so the Data quality page has something to show.
                value, unit_used = pick.choices([(value, unit), ("", unit), (value, "???"), (value, "")], [96, 1, 2, 1])[0]
                rows["observations"].append(lab(id, str(value), unit_used, f"{day}T09:00:00Z", code=code, name=name))
    rows["conditions"].append(condition("nobody"))
    rows["medications"].append(medication("made-up-00001", "2020-13-45"))
    rows["observations"] += rows["observations"][:12]   # exact duplicates
    return write_folder(folder, **rows)
