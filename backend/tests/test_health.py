import pytest
from fastapi.testclient import TestClient

from app.core import db
from app.main import app


@pytest.mark.parametrize("up,code,state", [(True, 200, "ok"), (False, 503, "down")])
def test_health(monkeypatch, up, code, state):
    monkeypatch.setattr(db, "database_is_up", lambda: up)
    response = TestClient(app).get("/api/health")
    assert response.status_code == code
    assert response.json() == {"api": "ok", "database": state}
