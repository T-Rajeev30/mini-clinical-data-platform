"""The count API. It returns counts, never patients."""
from typing import Annotated, Literal

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, model_validator

from clinical.audit import REFUSAL, Auditor
from clinical.pipeline import open_database

Code = Annotated[str, Field(pattern=r"^[A-Za-z0-9.\-]{1,32}$")]
Drug = Annotated[str, Field(pattern=r"^[A-Za-z0-9 /\-]{1,80}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")   # a misspelled filter is an error, not ignored


class LabFilter(Strict):
    code: Code
    operator: Literal[">", ">=", "<", "<="]
    value: Annotated[float, Field(allow_inf_nan=False)]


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


def create_app(out):
    con = open_database(out)
    auditor = Auditor.for_folder(con, out)
    app = FastAPI(title="Mini Clinical Data Platform")

    @app.exception_handler(RequestValidationError)
    def invalid_request(request, error):
        problems = [{"field": ".".join(map(str, e["loc"][1:])), "problem": e["msg"]} for e in error.errors()]
        return JSONResponse({"status": "invalid", "problems": problems}, status_code=422)

    @app.post("/count")
    def count(query: CountQuery):
        # cursor(): each request thread needs its own DuckDB handle.
        result = auditor.ask(matching_patients(con.cursor(), query))
        if result is None:
            return JSONResponse({"status": "refused", "message": REFUSAL}, status_code=403)
        return {"status": "ok", "count": result}

    return app
