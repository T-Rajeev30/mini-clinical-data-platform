import duckdb
import pytest

from clinical.ingest import load_all
from clinical.normalize import normalize_all
from tests.helpers import write_folder


@pytest.fixture
def clean(tmp_path):
    """Return a function that loads and normalizes made-up rows and gives back the connection."""
    def build(**rows):
        con = duckdb.connect()
        load_all(con, write_folder(tmp_path / "data", **rows))
        normalize_all(con)
        return con
    return build


@pytest.fixture
def rejected():
    def read(con):
        return con.execute("SELECT file, row_number, rule FROM rejects ORDER BY ALL").fetchall()
    return read


@pytest.fixture(autouse=True)
def test_secret(monkeypatch):
    monkeypatch.setenv("CLINICAL_SECRET", "made-up-secret-used-only-in-tests-0001")
