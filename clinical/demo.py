"""Two small attacks on 60 made-up people, for the website's practice puzzle.

The people are invented, so their counts can be shown. The defences are the real ones.
"""
import numpy as np

from clinical.attack import DEFENCES, play

PEOPLE = 60

# Each question matches the people whose positions are listed.
ATTACKS = [
    {"name": "Subtract two answers",
     "questions": [("Has a lab result above 5.7", range(30)),
                   ("Has a lab result above 5.8", range(27))],
     "working": "30 − 27 = 3 people have a result between the two",
     "target": range(27, 30)},
    # 0-11 have all three, 12-23 A and B, 24-35 A and C, 36-39 A only.
    {"name": "Combine four answers",
     "questions": [("Has condition A", range(40)),
                   ("Has A and takes drug B", range(24)),
                   ("Has A and takes drug C", [*range(12), *range(24, 36)]),
                   ("Has A and takes both B and C", range(12))],
     "working": "40 − 24 − 24 + 12 = 4 people have A but take neither drug",
     "target": range(36, 40)},
]


def as_row(members):
    row = np.zeros(PEOPLE, dtype=bool)
    row[list(members)] = True
    return row


def practice_attacks():
    """Each attack, with the positions of the questions that every defence answers."""
    return {"people": PEOPLE, "attacks": [{
        "name": attack["name"],
        "questions": [{"text": text, "members": list(members)} for text, members in attack["questions"]],
        "working": attack["working"],
        "target": list(attack["target"]),
        "answered": {name: play([as_row(members) for _, members in attack["questions"]], defence)
                     for name, defence in DEFENCES.items()},
    } for attack in ATTACKS]}
