"""The count API and the website on top of it. They return counts, never patients."""
import json
from functools import cache
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, model_validator

from clinical.attack import attack_results
from clinical.audit import MIN_COUNT, REFUSAL, Auditor
from clinical.demo import practice_attacks
from clinical.pipeline import open_database
from clinical.research import Question, research_patients

WEBSITE = Path(__file__).parent / "web"
LOCAL_ONLY = ["127.0.0.1", "localhost", "testserver"]

Operator = Literal[">", ">=", "<", "<="]
Number = Annotated[float, Field(allow_inf_nan=False)]
Code = Annotated[str, Field(pattern=r"^[A-Za-z0-9.\-]{1,32}$")]
Drug = Annotated[str, Field(pattern=r"^[A-Za-z0-9 /\-]{1,80}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")   # a misspelled filter is an error, not ignored


class LabFilter(Strict):
    code: Code
    operator: Operator
    value: Number


class CountQuery(Strict):
    """Patients must match every filter. A lab filter means "at least one result like this"."""
    diagnoses: Annotated[list[Code], Field(max_length=5)] = []
    drugs: Annotated[list[Drug], Field(max_length=5)] = []
    labs: Annotated[list[LabFilter], Field(max_length=5)] = []

    @model_validator(mode="after")
    def needs_a_filter(self):
        if not (self.diagnoses or self.drugs or self.labs):
            raise ValueError("give at least one diagnosis, drug or lab filter")
        return self


class ResearchQuery(Strict):
    """The research question. Any part left out keeps the hackathon's value."""
    drug: Drug = Question.drug
    diagnosis: Code = Question.diagnosis
    lab: Code = Question.lab
    operator: Operator = Question.operator
    value: Number = Question.value
    min_age: Annotated[int, Field(ge=0, le=120)] = Question.min_age
    within_days: Annotated[int, Field(ge=1, le=36500)] | None = None


def matching_patients(con, query):
    conditions, values = [], []
    for code in query.diagnoses:
        conditions.append("patient IN (SELECT patient FROM conditions WHERE code = ?)")
        values.append(code)
    for drug in query.drugs:
        # A combination product counts for each of its ingredients.
        conditions.append("""patient IN (SELECT patient FROM medications
                             WHERE drug = ? OR list_contains(string_split(drug, ' / '), ?))""")
        values += [drug.lower(), drug.lower()]
    for lab in query.labs:
        # The operator is one of four fixed strings, checked above; everything else is a parameter.
        conditions.append(f"""patient IN (SELECT patient FROM observations
                              WHERE code = ? AND value {lab.operator} ?)""")
        values += [lab.code, lab.value]
    sql = f"SELECT patient FROM patients WHERE {' AND '.join(conditions)}"
    return {patient for (patient,) in con.execute(sql, values).fetchall()}


def list_options(con):
    """Names for the website's menus. Anything with fewer than 10 patients is left out."""
    def rows(columns, table, condition="true"):
        cursor = con.execute(f"""SELECT {columns} FROM {table} WHERE {condition}
                                 GROUP BY 1 HAVING count(DISTINCT patient) >= {MIN_COUNT} ORDER BY 2, 1""")
        names = [d[0] for d in cursor.description]
        return [dict(zip(names, row)) for row in cursor.fetchall()]
    return {"diagnoses": rows("code, mode(description) AS name", "conditions"),
            "drugs": rows("drug AS code, min(drug) AS name", "medications", "drug IS NOT NULL"),
            "labs": rows("code, mode(description) AS name, mode(unit) AS unit", "observations", "value IS NOT NULL")}


def create_app(out, hosts=LOCAL_ONLY):
    con = open_database(out)
    auditor = Auditor.for_folder(con, out)
    app = FastAPI(title="Mini Clinical Data Platform")
    # Unless told otherwise, only answer requests addressed to this computer, so other websites cannot reach the API.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    def audited(patients):
        count = auditor.ask(patients)
        if count is None:
            return {"status": "refused", "message": REFUSAL}
        return {"status": "ok", "count": count}

    @app.exception_handler(RequestValidationError)
    def invalid_request(request, error):
        problems = [{"field": ".".join(map(str, e["loc"][1:])), "problem": e["msg"]} for e in error.errors()]
        return JSONResponse({"status": "invalid", "problems": problems}, status_code=422)

    # cursor(): each request thread needs its own DuckDB handle.
    @app.post("/count")
    def count(query: CountQuery):
        result = audited(matching_patients(con.cursor(), query))
        return JSONResponse(result, status_code=200 if result["status"] == "ok" else 403)

    @app.post("/research")
    def research(query: ResearchQuery):
        question = Question(**query.model_dump())
        return {name: audited(research_patients(con.cursor(), question=question, combinations=combinations))
                for name, combinations in (("with_combinations", True), ("drug_alone", False))}

    @app.get("/options")
    @cache
    def options():
        return list_options(con.cursor())

    @app.get("/report")
    def report():
        """Rows affected by each cleaning rule."""
        return json.loads((Path(out) / "report.json").read_text())

    @app.get("/attacks")
    @cache
    def attacks():
        return attack_results(out)

    @app.get("/practice")
    def practice():
        """The practice puzzle: made-up people only."""
        return practice_attacks()

    app.mount("/", StaticFiles(directory=WEBSITE, html=True))   # last, so it cannot hide a route above
    return app
