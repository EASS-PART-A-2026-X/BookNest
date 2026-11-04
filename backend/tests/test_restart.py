from fastapi.testclient import TestClient

from app import db
from app.main import app


def test_data_survives_restart(tmp_path, monkeypatch):
    url = f"sqlite:///{tmp_path / 'booknest.db'}"

    monkeypatch.setattr(db, "engine", db.make_engine(url))  # "process" 1
    with TestClient(app) as client:  # `with` runs lifespan startup + shutdown
        created = client.post("/books", json={"title": "Dune", "author": "F. Herbert"})
        assert created.status_code == 201

    monkeypatch.setattr(db, "engine", db.make_engine(url))  # "process" 2
    with TestClient(app) as client:
        books = client.get("/books").json()

    assert books == [created.json()]
