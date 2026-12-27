"""The research question, as one SQL query. The defaults are the hackathon's question."""
from dataclasses import dataclass

OPERATORS = (">", ">=", "<", "<=")


@dataclass(frozen=True)
class Question:
    drug: str = "metformin"
    diagnosis: str = "44054006"   # type 2 diabetes
    lab: str = "4548-4"           # HbA1c
    operator: str = ">"
    value: float = 5.7
    min_age: int = 18             # at the first dose
    within_days: int | None = None   # only count lab results this soon after the first dose

    def __str__(self):
        window = f" within {self.within_days} days" if self.within_days else ""
        return (f"Patients {self.min_age}+ at first {self.drug}, with diagnosis {self.diagnosis}, "
                f"and lab {self.lab} {self.operator} {self.value:g} on a later day{window}:")


def research_patients(con, schema="main", question=Question(), combinations=True):
    """The matching patients. Callers must only ever show the count, through the auditor."""
    if question.operator not in OPERATORS:
        raise ValueError("Unknown operator")
    is_drug = "list_contains(string_split(drug, ' / '), $drug)" if combinations else "drug = $drug"
    window = "AND o.event_date <= m.first_date + $within_days::INTEGER" if question.within_days else ""
    parameters = {"drug": question.drug.lower(), "diagnosis": question.diagnosis, "lab": question.lab,
                  "value": question.value, "min_age": question.min_age}
    if question.within_days:
        parameters["within_days"] = question.within_days
    rows = con.execute(f"""
        WITH first_dose AS (
            SELECT patient, min(start_date) AS first_date, arg_min(age, start_date) AS age
            FROM {schema}.medications
            WHERE {is_drug}
            GROUP BY patient
        )
        SELECT m.patient
        FROM first_dose m
        WHERE m.age >= $min_age
          AND EXISTS (SELECT 1 FROM {schema}.conditions c
                      WHERE c.patient = m.patient AND c.code = $diagnosis)
          AND EXISTS (SELECT 1 FROM {schema}.observations o
                      WHERE o.patient = m.patient AND o.code = $lab
                        AND o.value {question.operator} $value
                        AND o.event_date > m.first_date {window})""", parameters).fetchall()
    return {patient for (patient,) in rows}
