from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("AURONEXUS_DATA_DIR", str(tmp_path))
    return TestClient(create_app())


def test_initialize_then_unlock(client: TestClient):
    assert client.get("/api/auth/status").json()["initialized"] is False
    assert client.post("/api/auth/initialize", json={"password": "pw"}).status_code == 200
    assert client.get("/api/auth/status").json() == {"initialized": True, "unlocked": True}


def test_locked_endpoints_require_unlock(client: TestClient):
    # Without initializing, /api/models should fail with 423
    assert client.get("/api/models").status_code == 423
