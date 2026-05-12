from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String

from app.api.crud import build_crud_router
from app.db.base import Base, make_engine
from app.db.session import make_session_factory
from app.vault import Vault


class _Widget(Base):
    __tablename__ = "widgets"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)


class _WidgetIn(BaseModel):
    name: str


class _WidgetOut(BaseModel):
    id: int
    name: str

    class Config:
        from_attributes = True


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    db_path = tmp_path / "t.db"
    vault = Vault(db_path=db_path)
    vault.create("pw")
    engine = make_engine(vault)
    Base.metadata.create_all(engine, tables=[_Widget.__table__])
    sessions = make_session_factory(engine)

    app = FastAPI()
    app.include_router(
        build_crud_router(
            prefix="/widgets",
            tag="widgets",
            model=_Widget,
            schema_in=_WidgetIn,
            schema_out=_WidgetOut,
            session_factory=sessions,
        )
    )
    return TestClient(app)


def test_full_crud_lifecycle(client: TestClient):
    # list empty
    assert client.get("/widgets").json() == []

    # create
    created = client.post("/widgets", json={"name": "foo"}).json()
    assert created["name"] == "foo"
    widget_id = created["id"]

    # read
    assert client.get(f"/widgets/{widget_id}").json()["name"] == "foo"

    # update
    updated = client.put(f"/widgets/{widget_id}", json={"name": "bar"}).json()
    assert updated["name"] == "bar"

    # list
    listed = client.get("/widgets").json()
    assert len(listed) == 1 and listed[0]["name"] == "bar"

    # delete
    assert client.delete(f"/widgets/{widget_id}").status_code == 204
    assert client.get("/widgets").json() == []

    # 404 after delete
    assert client.get(f"/widgets/{widget_id}").status_code == 404
