from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.crud import build_crud_router
from app.db.base import Base, make_engine
from app.db.models.model import Model
from app.db.session import make_session_factory
from app.schemas.model import ModelIn, ModelOut
from app.vault import Vault


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "t.db"
    v = Vault(db_path=db_path); v.create("pw")
    engine = make_engine(v); Base.metadata.create_all(engine)
    sessions = make_session_factory(engine)
    app = FastAPI()
    app.include_router(build_crud_router(
        prefix="/api/models", tag="models",
        model=Model, schema_in=ModelIn, schema_out=ModelOut,
        session_factory=sessions,
    ))
    return TestClient(app)


def test_create_and_list_model(client: TestClient):
    payload = {
        "name": "Claude Sonnet 4.6",
        "provider": "anthropic",
        "model_id": "claude-sonnet-4-6",
        "supports": {"text": True, "vision": True, "tools": True},
    }
    assert client.post("/api/models", json=payload).status_code == 201
    listed = client.get("/api/models").json()
    assert len(listed) == 1 and listed[0]["name"] == "Claude Sonnet 4.6"
