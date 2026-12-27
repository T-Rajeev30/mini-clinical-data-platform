import pytest
from fastapi.testclient import TestClient

from clinical.api import create_app
from clinical.audit import REFUSAL
from clinical.pipeline import run
from tests.helpers import condition, lab, medication, patient, write_folder

COMBINATION = "Glipizide 5 MG / Metformin hydrochloride 500 MG Oral Tablet"


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    """100 patients. Diabetes: 0-49. Metformin: 0-29 (alone) and 60-79 (combination). HbA1c 6.0: 20-59.
    Rare condition: 0-8 (9 patients). Less rare: 0-9 (10 patients). Diabetes plus one person: 0-50."""
    ids = [f"made-up-{i:03d}" for i in range(100)]
    folder = tmp_path_factory.mktemp("api")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("CLINICAL_SECRET", "made-up-secret-used-only-in-tests-0001")
        run(write_folder(
            folder / "data", patients=[patient(i) for i in ids],
            conditions=[condition(i) for i in ids[:50]]
            + [condition(i, code="rare", name="Rare") for i in ids[:9]]
            + [condition(i, code="ten", name="Ten") for i in ids[:10]]
            + [condition(i, code="diabetes-plus-one", name="Wider") for i in ids[:51]],
            medications=[medication(i) for i in ids[:30]] + [medication(i, name=COMBINATION) for i in ids[60:80]],
            observations=[lab(i, "6.0") for i in ids[20:60]]), folder / "out")
    return folder / "out"


@pytest.fixture
def client(out):
    (out / "audit.sqlite").unlink(missing_ok=True)
    return TestClient(create_app(out))


def ask(client, **query):
    response = client.post("/count", json=query)
    return response.json().get("count", response.status_code)


HBA1C = {"code": "4548-4", "operator": ">=", "value": 6.0}


@pytest.mark.parametrize("query, expected", [
    ({"diagnoses": ["44054006"]}, 50),
    ({"drugs": ["Metformin"]}, 50),   # includes the combination product
    ({"labs": [HBA1C]}, 40),
    ({"labs": [HBA1C | {"operator": ">"}]}, 403),   # nobody: 0 is refused too
    ({"diagnoses": ["44054006"], "drugs": ["metformin"]}, 30),
    ({"diagnoses": ["44054006"], "drugs": ["metformin"], "labs": [HBA1C]}, 10),
    ({"diagnoses": ["ten"]}, 10),
    ({"diagnoses": ["rare"]}, 403),
])
def test_counts(client, query, expected):
    assert ask(client, **query) == expected


def test_every_refusal_looks_the_same(client):
    assert ask(client, diagnoses=["44054006"]) == 50
    refusals = [client.post("/count", json={"diagnoses": [code]})
                for code in ("rare", "no-such-code", "diabetes-plus-one")]   # 9, 0, and a differencing attack
    assert {r.status_code for r in refusals} == {403}
    assert [r.json() for r in refusals] == [{"status": "refused", "message": REFUSAL}] * 3


def test_differencing_attack_is_refused_after_a_restart(client, out):
    assert ask(client, diagnoses=["44054006"]) == 50
    assert ask(TestClient(create_app(out)), diagnoses=["diabetes-plus-one"]) == 403


@pytest.mark.parametrize("query", [
    {}, {"diagnoses": []}, {"diagnosis": ["44054006"]}, {"diagnoses": ["x' OR '1'='1"]},
    {"drugs": ["metformin'; DROP TABLE patients"]}, {"diagnoses": ["a"] * 6},
    {"labs": [HBA1C | {"operator": "> 0 OR 1=1 --"}]}, {"labs": [HBA1C | {"value": "high"}]},
])
def test_invalid_input_is_rejected(client, query):
    assert ask(client, **query) == 422


def test_not_a_number_threshold_is_rejected(client):
    response = client.post("/count", content='{"labs": [{"code": "a", "operator": ">", "value": NaN}]}',
                           headers={"content-type": "application/json"})
    assert response.status_code == 422


def test_there_is_no_route_that_returns_records(client):
    paths = set(client.get("/openapi.json").json()["paths"])
    assert paths == {"/count"}
