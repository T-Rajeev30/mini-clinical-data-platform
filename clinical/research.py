"""The research question, as one SQL query."""

RESEARCH_SQL = """
WITH first_metformin AS (
    SELECT patient, min(start_date) AS first_date, arg_min(age, start_date) AS age
    FROM {schema}.medications
    WHERE {is_metformin}
    GROUP BY patient
)
SELECT m.patient
FROM first_metformin m
WHERE m.age >= 18
  AND EXISTS (SELECT 1 FROM {schema}.conditions c
              WHERE c.patient = m.patient AND c.code = '44054006')
  AND EXISTS (SELECT 1 FROM {schema}.observations o
              WHERE o.patient = m.patient AND o.code = '4548-4'
                AND o.value > 5.7 AND o.event_date > m.first_date)
"""


def research_patients(con, schema="main", combinations=True):
    """The matching patients. Callers must only ever show the count, through the auditor."""
    is_metformin = ("list_contains(string_split(drug, ' / '), 'metformin')" if combinations
                    else "drug = 'metformin'")
    rows = con.execute(RESEARCH_SQL.format(schema=schema, is_metformin=is_metformin)).fetchall()
    return {patient for (patient,) in rows}
