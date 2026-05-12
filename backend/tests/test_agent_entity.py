from pathlib import Path
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.routers.agents import build_agents_router
from app.db.base import Base, make_engine
from app.db.models.ability import Ability
from app.db.models.model import Model
from app.db.session import make_session_factory
from app.vault import Vault


@pytest.fixture
def client_with_seeds(tmp_path: Path):
    db_path = tmp_path / "t.db"
    v = Vault(db_path=db_path); v.create("pw")
    engine = make_engine(v); Base.metadata.create_all(engine)
    sessions = make_session_factory(engine)
    with sessions() as s:
        m = Model(name="GPT-4o", provider="openai", model_id="gpt-4o",
                  supports={"text": True, "vision": True, "tools": True})
        a = Ability(name="Writing", kind="writing")
        s.add_all([m, a]); s.commit()
        mid, aid = m.id, a.id
    app = FastAPI()
    app.include_router(build_agents_router(sessions))
    return TestClient(app), mid, aid


def test_create_agent_with_ability(client_with_seeds):
    client, mid, aid = client_with_seeds
    body = {"name": "SEO Agent", "role": "SEO specialist", "goal": "Improve search ranking",
            "primary_model_id": mid,
            "abilities": [{"ability_id": aid, "model_override_id": None}]}
    res = client.post("/api/agents", json=body)
    assert res.status_code == 201
    fetched = client.get(f"/api/agents/{res.json()['id']}").json()
    assert fetched["name"] == "SEO Agent"
    assert fetched["abilities"][0]["ability_id"] == aid
