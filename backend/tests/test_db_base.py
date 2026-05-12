from pathlib import Path

from sqlalchemy import Column, Integer, String, select
from sqlalchemy.orm import Session

from app.db.base import Base, make_engine
from app.vault import Vault


class _Thing(Base):
    __tablename__ = "things"
    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)


def test_engine_writes_through_vault(tmp_path: Path):
    db_path = tmp_path / "test.db"
    vault = Vault(db_path=db_path)
    vault.create(master_password="pw")
    engine = make_engine(vault)
    Base.metadata.create_all(engine, tables=[_Thing.__table__])
    with Session(engine) as session:
        session.add(_Thing(name="hello"))
        session.commit()
        row = session.execute(select(_Thing)).scalar_one()
        assert row.name == "hello"

    # raw bytes on disk must not contain the plaintext
    assert b"hello" not in db_path.read_bytes()
