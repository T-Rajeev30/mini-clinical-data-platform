import pytest
from fastapi.testclient import TestClient

from clinical.api import create_app
from clinical.audit import REFUSAL
from clinical.pipeline import open_database, run
from deploy.people import invent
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


def test_no_route_returns_a_patient(client, out):
    paths = set(client.get("/openapi.json").json()["paths"])
    assert paths == {"/count", "/research", "/options", "/report", "/attacks", "/practice"}
    with open_database(out) as con:
        patients = [p for (p,) in con.execute("SELECT patient FROM patients").fetchall()]
    text = client.post("/research", json={}).text + client.post("/count", json={"diagnoses": ["44054006"]}).text
    text += "".join(client.get(p).text for p in ("/options", "/report", "/attacks", "/practice", "/"))
    assert "made-up-" not in text and not any(p in text for p in patients)


def test_research_route_uses_the_auditor(client):
    # Patients 20-29 have all three: diabetes, metformin and a high HbA1c.
    ok = {"status": "ok", "count": 10}
    assert client.post("/research", json={}).json() == {"with_combinations": ok, "drug_alone": ok}
    refused = {"status": "refused", "message": REFUSAL}
    assert client.post("/research", json={"min_age": 99}).json() == {"with_combinations": refused, "drug_alone": refused}
    assert client.post("/research", json={"min_age": -1}).status_code == 422
    assert client.post("/research", json={"operator": "; DROP"}).status_code == 422


def test_menus_leave_out_anything_rare(client):
    codes = {d["code"] for d in client.get("/options").json()["diagnoses"]}
    assert "ten" in codes and "rare" not in codes


def test_website_loads_and_only_answers_on_this_computer(client):
    for path in ("/", "/app.js", "/index.css"):
        assert client.get(path).status_code == 200
    assert client.get("/options", headers={"host": "evil.example"}).status_code == 400


def test_practice_puzzle_shows_what_each_defence_stops(client):
    subtract, combine = client.get("/practice").json()["attacks"]
    assert [len(a) for a in subtract["answered"].values()] == [2, 1, 1]
    assert [len(a) for a in combine["answered"].values()] == [4, 4, 3]


def test_public_demo_uses_only_invented_patients(tmp_path):
    """The copy on Vercel must run the whole pipeline without the hackathon data."""
    out = tmp_path / "out"
    run(invent(tmp_path / "data"), out)
    demo = TestClient(create_app(out, hosts=["*"]), base_url="https://demo.example")
    assert demo.post("/research", json={}).json()["with_combinations"]["status"] == "ok"
    outcomes = [[o["leaked"] for o in attack["outcomes"]] for attack in demo.get("/attacks").json()]
    assert outcomes == [[True, False, False], [True, True, False]]


def test_other_addresses_are_refused_by_default(tmp_path):
    out = tmp_path / "out"
    run(invent(tmp_path / "data", patients=50), out)
    assert TestClient(create_app(out), base_url="https://demo.example").get("/report").status_code == 400
