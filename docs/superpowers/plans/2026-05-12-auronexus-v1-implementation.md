# Auronexus v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the v1 of Auronexus — a single-user, local visual orchestration system over CrewAI — exactly as specified in `docs/superpowers/specs/2026-05-12-auronexus-design.md`.

**Architecture:** One Python process (FastAPI + Uvicorn) hosts the catalog API, scheduler, WebSocket bus, vault, and in-process CrewAI runtime. SQLCipher-encrypted SQLite stores everything under a master password. A Vite + React + TypeScript SPA, built into `backend/static/`, is served from the same process. Each ability is realized as a tool the agent calls, each tool bound to its own model.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, SQLAlchemy 2, Alembic, SQLCipher (`sqlcipher3-binary`), Argon2-cffi, APScheduler, CrewAI + crewai-tools + crewai[a2a], uv. Vite, React, TypeScript, Tailwind, TanStack Query, Zustand, pnpm.

**Plan length:** 7 phases, 43 tasks. Phase boundaries are natural commit-and-pause points.

---

## Phase index

1. Foundation (Tasks 1–6)
2. Catalog data model (Tasks 7–15)
3. Frontend scaffold + first catalog page (Tasks 16–20)
4. Remaining catalog pages (Tasks 21–26)
5. Runtime (Tasks 27–33)
6. Scheduler · Monitor · Oversight · Chat (Tasks 34–39)
7. Polish + ship (Tasks 40–43)

---

# Phase 1 — Foundation

## Task 1: Repository scaffold

**Files:**
- Create: `.gitignore`
- Create: `README.md` (one-line placeholder; expanded in Task 43)
- Create: `backend/.python-version`
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py` (empty)
- Create: `backend/tests/__init__.py` (empty)
- Create: `frontend/package.json`
- Create: `frontend/.gitignore`
- Create: `scripts/.gitkeep` (empty)

- [ ] **Step 1: Write `.gitignore` at repo root**

```gitignore
# Python
__pycache__/
*.py[cod]
*.egg-info/
.pytest_cache/
.venv/
.env
.env.local

# Node
node_modules/
dist/
.vite/

# Auronexus data
backend/data/
*.db
*.db-journal
*.db-wal
*.db-shm

# IDE
.idea/
.vscode/
*.swp

# OS
.DS_Store
Thumbs.db
```

- [ ] **Step 2: Write minimal `README.md`**

```markdown
# Auronexus

Single-user, local visual orchestration system over CrewAI. See `docs/superpowers/specs/2026-05-12-auronexus-design.md`.
```

- [ ] **Step 3: Write `backend/.python-version`**

```
3.12
```

- [ ] **Step 4: Write `backend/pyproject.toml`**

```toml
[project]
name = "auronexus-backend"
version = "0.1.0"
description = "Auronexus v1 backend"
requires-python = ">=3.12,<3.13"
dependencies = [
    "fastapi==0.115.0",
    "uvicorn[standard]==0.32.0",
    "pydantic==2.9.2",
    "pydantic-settings==2.5.2",
    "sqlalchemy==2.0.36",
    "alembic==1.13.3",
    "sqlcipher3-binary==0.5.4",
    "argon2-cffi==23.1.0",
    "cryptography==43.0.3",
    "apscheduler==3.10.4",
    "croniter==3.0.3",
    "crewai==0.95.0",
    "crewai-tools==0.32.1",
    "websockets==13.1",
    "python-multipart==0.0.12",
    "litellm==1.52.0",
    "beautifulsoup4==4.12.3",
]

[project.optional-dependencies]
dev = [
    "pytest==8.3.3",
    "pytest-asyncio==0.24.0",
    "httpx==0.27.2",
    "ruff==0.7.1",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"
```

- [ ] **Step 5: Write `frontend/package.json`**

```json
{
  "name": "auronexus-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview",
    "lint": "eslint ."
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1",
    "react-router-dom": "^6.27.0",
    "@tanstack/react-query": "^5.59.16",
    "zustand": "^5.0.0",
    "clsx": "^2.1.1"
  },
  "devDependencies": {
    "@types/react": "^18.3.12",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.3.3",
    "autoprefixer": "^10.4.20",
    "openapi-typescript": "^7.4.2",
    "postcss": "^8.4.47",
    "tailwindcss": "^3.4.14",
    "typescript": "^5.6.3",
    "vite": "^5.4.10"
  }
}
```

- [ ] **Step 6: Write `frontend/.gitignore`**

```gitignore
node_modules/
dist/
.vite/
*.local
```

- [ ] **Step 7: Touch `backend/app/__init__.py`, `backend/tests/__init__.py`, `scripts/.gitkeep`**

```powershell
New-Item -ItemType File backend/app/__init__.py
New-Item -ItemType File backend/tests/__init__.py
New-Item -ItemType File scripts/.gitkeep
```

- [ ] **Step 8: Commit**

```bash
git add .
git commit -m "chore: scaffold backend + frontend skeletons"
```

---

## Task 2: Backend minimal app + config

**Files:**
- Create: `backend/app/config.py`
- Create: `backend/app/main.py`
- Create: `backend/tests/test_health.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_health.py`**

```python
from fastapi.testclient import TestClient

from app.main import create_app


def test_health_endpoint_returns_ok():
    app = create_app()
    client = TestClient(app)
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd backend && uv run pytest tests/test_health.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.main'`.

- [ ] **Step 3: Write `backend/app/config.py`**

```python
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="AURONEXUS_", env_file=".env", extra="ignore")

    host: str = "127.0.0.1"
    port: int = 8765
    data_dir: Path = Field(default=Path("data"))
    db_filename: str = "auronexus.db"
    log_level: str = "info"

    @property
    def db_path(self) -> Path:
        return self.data_dir / self.db_filename


def get_settings() -> Settings:
    return Settings()
```

- [ ] **Step 4: Write `backend/app/main.py`**

```python
from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(title="Auronexus", version="0.1.0")

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `cd backend && uv run pytest tests/test_health.py -v`
Expected: PASS.

- [ ] **Step 6: Smoke-run the server**

Run: `cd backend && uv run uvicorn app.main:app --port 8765`
Expected: Output `Uvicorn running on http://127.0.0.1:8765`. In another terminal: `curl http://127.0.0.1:8765/api/health` returns `{"status":"ok"}`. Ctrl+C to stop.

- [ ] **Step 7: Commit**

```bash
git add backend/
git commit -m "feat(backend): minimal FastAPI app with health endpoint"
```

---

## Task 3: Vault — SQLCipher key derivation

**Files:**
- Create: `backend/app/vault.py`
- Create: `backend/tests/test_vault.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_vault.py`**

```python
from pathlib import Path

import pytest

from app.vault import Vault, VaultError


def test_create_vault_initializes_encrypted_db(tmp_path: Path):
    db_path = tmp_path / "test.db"
    vault = Vault(db_path=db_path)
    vault.create(master_password="correct horse battery staple")
    assert db_path.exists()
    assert vault.is_unlocked()


def test_reopen_with_correct_password_succeeds(tmp_path: Path):
    db_path = tmp_path / "test.db"
    Vault(db_path=db_path).create(master_password="hunter2hunter2")
    vault = Vault(db_path=db_path)
    vault.unlock(master_password="hunter2hunter2")
    assert vault.is_unlocked()


def test_reopen_with_wrong_password_raises(tmp_path: Path):
    db_path = tmp_path / "test.db"
    Vault(db_path=db_path).create(master_password="hunter2hunter2")
    vault = Vault(db_path=db_path)
    with pytest.raises(VaultError):
        vault.unlock(master_password="wrong")


def test_create_twice_raises(tmp_path: Path):
    db_path = tmp_path / "test.db"
    Vault(db_path=db_path).create(master_password="hunter2hunter2")
    with pytest.raises(VaultError):
        Vault(db_path=db_path).create(master_password="anything")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd backend && uv run pytest tests/test_vault.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'app.vault'`.

- [ ] **Step 3: Write `backend/app/vault.py`**

```python
from __future__ import annotations

import secrets
from pathlib import Path

import sqlcipher3
from argon2.low_level import Type, hash_secret_raw


class VaultError(Exception):
    pass


_ARGON2_TIME_COST = 3
_ARGON2_MEMORY_COST = 65536  # 64 MiB
_ARGON2_PARALLELISM = 1
_KEY_BYTES = 32
_SALT_BYTES = 16


def _derive_key(password: str, salt: bytes) -> bytes:
    return hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        time_cost=_ARGON2_TIME_COST,
        memory_cost=_ARGON2_MEMORY_COST,
        parallelism=_ARGON2_PARALLELISM,
        hash_len=_KEY_BYTES,
        type=Type.ID,
    )


class Vault:
    """Encrypted-at-rest SQLite database guarded by a master password.

    Salt is stored in a sidecar file (db_path + '.salt') so we can re-derive
    the key on subsequent opens. The key itself never touches disk.
    """

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.salt_path = self.db_path.with_suffix(self.db_path.suffix + ".salt")
        self._key: bytes | None = None
        self._connection: sqlcipher3.dbapi2.Connection | None = None

    def is_unlocked(self) -> bool:
        return self._key is not None and self._connection is not None

    def key(self) -> bytes:
        if self._key is None:
            raise VaultError("Vault is locked")
        return self._key

    def create(self, master_password: str) -> None:
        if self.db_path.exists():
            raise VaultError(f"Vault already exists at {self.db_path}")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        salt = secrets.token_bytes(_SALT_BYTES)
        key = _derive_key(master_password, salt)
        self._open(key)
        self.salt_path.write_bytes(salt)
        self._key = key

    def unlock(self, master_password: str) -> None:
        if not self.db_path.exists() or not self.salt_path.exists():
            raise VaultError("Vault not initialized")
        salt = self.salt_path.read_bytes()
        key = _derive_key(master_password, salt)
        self._open(key)
        try:
            self._connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
        except sqlcipher3.dbapi2.DatabaseError as exc:
            self._connection.close()
            self._connection = None
            raise VaultError("Wrong master password") from exc
        self._key = key

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
        self._key = None

    def _open(self, key: bytes) -> None:
        conn = sqlcipher3.dbapi2.connect(str(self.db_path))
        hex_key = key.hex()
        conn.execute(f"PRAGMA key = \"x'{hex_key}'\"")
        conn.execute("PRAGMA cipher_page_size = 4096")
        conn.execute("PRAGMA kdf_iter = 64000")
        self._connection = conn
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `cd backend && uv run pytest tests/test_vault.py -v`
Expected: All 4 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/vault.py backend/tests/test_vault.py
git commit -m "feat(backend): SQLCipher vault with Argon2id key derivation"
```

---

## Task 4: Secret encryption layer (AES-GCM under master key)

**Files:**
- Create: `backend/app/secrets_box.py`
- Create: `backend/tests/test_secrets_box.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_secrets_box.py`**

```python
import pytest

from app.secrets_box import SecretsBox, SecretBoxError


def test_roundtrip():
    key = b"\x01" * 32
    box = SecretsBox(key)
    blob = box.encrypt("sk-abc123")
    assert blob != b"sk-abc123"
    assert box.decrypt(blob) == "sk-abc123"


def test_decrypt_with_wrong_key_raises():
    blob = SecretsBox(b"\x01" * 32).encrypt("hello")
    with pytest.raises(SecretBoxError):
        SecretsBox(b"\x02" * 32).decrypt(blob)


def test_each_encryption_uses_unique_nonce():
    box = SecretsBox(b"\x01" * 32)
    assert box.encrypt("same") != box.encrypt("same")
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd backend && uv run pytest tests/test_secrets_box.py -v`
Expected: FAIL with `ModuleNotFoundError`.

- [ ] **Step 3: Write `backend/app/secrets_box.py`**

```python
from __future__ import annotations

import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


class SecretBoxError(Exception):
    pass


class SecretsBox:
    """Application-layer envelope encryption for individual secret values.

    Defense in depth: even with the SQLCipher master key, secret rows are
    AES-GCM encrypted with the same key so they aren't readable as plaintext
    from process memory or core dumps.

    Wire format: 12-byte nonce || ciphertext+tag.
    """

    _NONCE_BYTES = 12

    def __init__(self, key: bytes):
        if len(key) != 32:
            raise SecretBoxError("Key must be 32 bytes")
        self._aead = AESGCM(key)

    def encrypt(self, plaintext: str) -> bytes:
        nonce = os.urandom(self._NONCE_BYTES)
        ct = self._aead.encrypt(nonce, plaintext.encode("utf-8"), associated_data=None)
        return nonce + ct

    def decrypt(self, blob: bytes) -> str:
        if len(blob) < self._NONCE_BYTES + 16:
            raise SecretBoxError("Ciphertext too short")
        nonce, ct = blob[: self._NONCE_BYTES], blob[self._NONCE_BYTES :]
        try:
            return self._aead.decrypt(nonce, ct, associated_data=None).decode("utf-8")
        except InvalidTag as exc:
            raise SecretBoxError("Decryption failed (wrong key or tampered data)") from exc
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `cd backend && uv run pytest tests/test_secrets_box.py -v`
Expected: All 3 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add backend/app/secrets_box.py backend/tests/test_secrets_box.py
git commit -m "feat(backend): AES-GCM secrets envelope encryption"
```

---

## Task 5: SQLAlchemy base + engine bound to vault

**Files:**
- Create: `backend/app/db/__init__.py` (empty)
- Create: `backend/app/db/base.py`
- Create: `backend/app/db/session.py`
- Create: `backend/tests/test_db_base.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_db_base.py`**

```python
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
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd backend && uv run pytest tests/test_db_base.py -v`
Expected: FAIL — `ModuleNotFoundError`.

- [ ] **Step 3: Write `backend/app/db/__init__.py`** (empty file)

- [ ] **Step 4: Write `backend/app/db/base.py`**

```python
from __future__ import annotations

import sqlcipher3
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase

from app.vault import Vault


class Base(DeclarativeBase):
    pass


def make_engine(vault: Vault) -> Engine:
    """Create a SQLAlchemy engine that uses the vault's SQLCipher key."""

    if not vault.is_unlocked():
        raise RuntimeError("Vault must be unlocked before creating engine")

    db_path = vault.db_path
    hex_key = vault.key().hex()

    def _connect() -> sqlcipher3.dbapi2.Connection:
        conn = sqlcipher3.dbapi2.connect(str(db_path))
        conn.execute(f"PRAGMA key = \"x'{hex_key}'\"")
        conn.execute("PRAGMA cipher_page_size = 4096")
        conn.execute("PRAGMA kdf_iter = 64000")
        return conn

    # NOTE: use plain "sqlite://" not "sqlite+pysqlcipher://" — the pysqlcipher
    # dialect registers its own on_connect hook that calls `PRAGMA key=""` with
    # an empty URL-parsed passphrase, fighting our manually-keyed creator. With
    # "sqlite://" + creator= the connection is already keyed before SQLAlchemy
    # touches it.
    engine = create_engine(
        "sqlite://",
        creator=_connect,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_foreign_keys(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")

    return engine
```

- [ ] **Step 5: Write `backend/app/db/session.py`**

```python
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker


def make_session_factory(engine: Engine) -> sessionmaker[Session]:
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def session_scope(factory: sessionmaker[Session]) -> Iterator[Session]:
    session = factory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
```

- [ ] **Step 6: Run the test to verify it passes**

Run: `cd backend && uv run pytest tests/test_db_base.py -v`
Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add backend/app/db/ backend/tests/test_db_base.py
git commit -m "feat(backend): SQLAlchemy engine bound to vault-derived SQLCipher key"
```

---

## Task 6: Generic CRUD router factory

**Files:**
- Create: `backend/app/api/__init__.py` (empty)
- Create: `backend/app/api/crud.py`
- Create: `backend/tests/test_crud_factory.py`

- [ ] **Step 1: Write the failing test `backend/tests/test_crud_factory.py`**

```python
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
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `cd backend && uv run pytest tests/test_crud_factory.py -v`
Expected: FAIL — `ModuleNotFoundError: app.api.crud`.

- [ ] **Step 3: Write `backend/app/api/__init__.py`** (empty file)

- [ ] **Step 4: Write `backend/app/api/crud.py`**

```python
from __future__ import annotations

from typing import Any, Type, TypeVar

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.base import Base

TModel = TypeVar("TModel", bound=Base)
TIn = TypeVar("TIn", bound=BaseModel)
TOut = TypeVar("TOut", bound=BaseModel)


def build_crud_router(
    *,
    prefix: str,
    tag: str,
    model: Type[TModel],
    schema_in: Type[TIn],
    schema_out: Type[TOut],
    session_factory: sessionmaker,
    pk_attr: str = "id",
) -> APIRouter:
    """Generate a REST router that exposes list/create/read/update/delete.

    The caller supplies the SQLAlchemy model, a Pydantic input schema (the
    POST/PUT body), an output schema, and the request-scoped session factory.
    """

    router = APIRouter(prefix=prefix, tags=[tag])

    def _get_or_404(session, pk: Any) -> TModel:
        instance = session.get(model, pk)
        if instance is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        return instance

    @router.get("", response_model=list[schema_out])
    def list_items() -> list[TModel]:
        with session_factory() as session:
            return list(session.execute(select(model)).scalars())

    @router.post("", response_model=schema_out, status_code=status.HTTP_201_CREATED)
    def create_item(payload: schema_in) -> TModel:
        with session_factory() as session:
            instance = model(**payload.model_dump())
            session.add(instance)
            session.commit()
            session.refresh(instance)
            return instance

    @router.get("/{item_id}", response_model=schema_out)
    def read_item(item_id: str) -> TModel:
        with session_factory() as session:
            return _get_or_404(session, item_id)

    @router.put("/{item_id}", response_model=schema_out)
    def update_item(item_id: str, payload: schema_in) -> TModel:
        with session_factory() as session:
            instance = _get_or_404(session, item_id)
            for k, v in payload.model_dump().items():
                setattr(instance, k, v)
            session.commit()
            session.refresh(instance)
            return instance

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_item(item_id: str) -> None:
        with session_factory() as session:
            instance = _get_or_404(session, item_id)
            session.delete(instance)
            session.commit()

    return router
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `cd backend && uv run pytest tests/test_crud_factory.py -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add backend/app/api/ backend/tests/test_crud_factory.py
git commit -m "feat(backend): generic CRUD router factory"
```

---

**End of Phase 1.** Foundation in place: vault, secrets envelope, encrypted DB engine, CRUD factory. The next phase defines every catalog entity by leveraging this scaffolding.

---

# Phase 2 — Catalog data model

Each entity task uses the same pattern: SQLAlchemy model + Pydantic schemas + register the CRUD router (or a custom join-aware router for entities with relationships). Tasks 7–14 do the catalog entities; Task 15 adds the runtime tables and the join-aware Task/Crew routers, plus the first Alembic migration.

## Task 7: ID type + Alembic init

**Files:**
- Create: `backend/app/db/types.py`
- Run: `alembic init alembic`
- Modify: `backend/alembic.ini`, `backend/alembic/env.py`

- [ ] **Step 1: Write `backend/app/db/types.py`**

```python
from __future__ import annotations

import uuid

from sqlalchemy import String
from sqlalchemy.orm import mapped_column


def new_id() -> str:
    return uuid.uuid4().hex


def pk_column():
    return mapped_column(String(32), primary_key=True, default=new_id)
```

- [ ] **Step 2: Initialize Alembic**

Run: `cd backend && uv run alembic init alembic`
Expected: creates `alembic/` and `alembic.ini`.

- [ ] **Step 3: Replace `backend/alembic/env.py` content**

```python
from __future__ import annotations

import os
from logging.config import fileConfig
from pathlib import Path

from alembic import context

from app.db.base import Base, make_engine
from app.db import models  # noqa: F401  imports all entity modules
from app.vault import Vault

config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def run_migrations_online() -> None:
    password = os.environ.get("AURONEXUS_MIGRATE_PASSWORD")
    if not password:
        raise SystemExit("Set AURONEXUS_MIGRATE_PASSWORD env var")
    db_path = Path(os.environ.get("AURONEXUS_DB_PATH", "data/auronexus.db"))
    vault = Vault(db_path=db_path)
    if db_path.exists():
        vault.unlock(password)
    else:
        vault.create(password)
    engine = make_engine(vault)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    raise SystemExit("Offline migrations not supported")
run_migrations_online()
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/db/types.py backend/alembic*
git commit -m "feat(backend): id helper + Alembic configured against vault"
```

---

## Task 8: Secret + Model entities

**Files:**
- Create: `backend/app/db/models/__init__.py`, `backend/app/db/models/secret.py`, `backend/app/db/models/model.py`
- Create: `backend/app/schemas/__init__.py` (empty), `backend/app/schemas/model.py`
- Create: `backend/tests/test_model_entity.py`

- [ ] **Step 1: Write `backend/app/db/models/__init__.py`**

```python
from app.db.models import secret, model  # noqa: F401
```

- [ ] **Step 2: Write `backend/app/db/models/secret.py`**

```python
from sqlalchemy import LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class Secret(Base):
    __tablename__ = "secrets"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    encrypted_value: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
```

- [ ] **Step 3: Write `backend/app/db/models/model.py`**

```python
from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class Model(Base):
    __tablename__ = "models"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    model_id: Mapped[str] = mapped_column(String(120), nullable=False)
    base_url: Mapped[str | None] = mapped_column(String(255))
    api_key_ref: Mapped[str | None] = mapped_column(ForeignKey("secrets.id"))
    supports: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    pricing_hint: Mapped[dict | None] = mapped_column(JSON)
```

- [ ] **Step 4: Write `backend/app/schemas/model.py`**

```python
from pydantic import BaseModel, ConfigDict, Field


class ModelSupports(BaseModel):
    text: bool = True
    vision: bool = False
    audio_in: bool = False
    audio_out: bool = False
    tools: bool = True


class PricingHint(BaseModel):
    in_per_million: float
    out_per_million: float


class ModelIn(BaseModel):
    name: str
    provider: str = Field(pattern=r"^(openai|anthropic|google|ollama|groq|local|custom)$")
    model_id: str
    base_url: str | None = None
    api_key_ref: str | None = None
    supports: ModelSupports = Field(default_factory=ModelSupports)
    pricing_hint: PricingHint | None = None


class ModelOut(ModelIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
```

- [ ] **Step 5: Write `backend/tests/test_model_entity.py`**

```python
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
```

- [ ] **Step 6: Run the test, commit**

```bash
cd backend && uv run pytest tests/test_model_entity.py -v
# Expected: PASS
git add backend/app/db/models/ backend/app/schemas/ backend/tests/test_model_entity.py
git commit -m "feat(backend): Secret and Model entities + Model CRUD test"
```

---

## Task 9: Ability entity

**Files:** `backend/app/db/models/ability.py`, `backend/app/schemas/ability.py`, modify `backend/app/db/models/__init__.py`.

- [ ] **Step 1: Write `backend/app/db/models/ability.py`**

```python
from sqlalchemy import JSON, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

ABILITY_KINDS = ("writing", "thinking", "vision", "listening",
                 "speaking", "memorising", "access", "custom")


class Ability(Base):
    __tablename__ = "abilities"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    kind: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    default_model_id: Mapped[str | None] = mapped_column(ForeignKey("models.id"))
    required_supports: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
```

- [ ] **Step 2: Write `backend/app/schemas/ability.py`**

```python
from pydantic import BaseModel, ConfigDict, Field
from app.db.models.ability import ABILITY_KINDS


class AbilityIn(BaseModel):
    name: str
    kind: str = Field(pattern=r"^(" + "|".join(ABILITY_KINDS) + r")$")
    description: str = ""
    default_model_id: str | None = None
    required_supports: dict[str, bool] = Field(default_factory=dict)


class AbilityOut(AbilityIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
```

- [ ] **Step 3: Update `backend/app/db/models/__init__.py`**

```python
from app.db.models import secret, model, ability  # noqa: F401
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/db/models/ability.py backend/app/db/models/__init__.py backend/app/schemas/ability.py
git commit -m "feat(backend): Ability entity"
```

---

## Task 10: MCPServer entity

**Files:** `backend/app/db/models/mcp_server.py`, `backend/app/schemas/mcp_server.py`, modify `__init__.py`.

- [ ] **Step 1: Write `backend/app/db/models/mcp_server.py`**

```python
from datetime import datetime
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

MCP_TRANSPORTS = ("stdio", "sse", "streamable_http")


class MCPServer(Base):
    __tablename__ = "mcp_servers"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    transport: Mapped[str] = mapped_column(String(20), nullable=False)
    command: Mapped[str | None] = mapped_column(String(255))
    args: Mapped[list | None] = mapped_column(JSON)
    env: Mapped[dict | None] = mapped_column(JSON)
    url: Mapped[str | None] = mapped_column(String(255))
    headers: Mapped[dict | None] = mapped_column(JSON)
    auth_ref: Mapped[str | None] = mapped_column(ForeignKey("secrets.id"))
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_health_check: Mapped[datetime | None] = mapped_column(DateTime)
    available_tools: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
```

- [ ] **Step 2: Write `backend/app/schemas/mcp_server.py`**

```python
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.db.models.mcp_server import MCP_TRANSPORTS


class MCPServerIn(BaseModel):
    name: str
    transport: str = Field(pattern=r"^(" + "|".join(MCP_TRANSPORTS) + r")$")
    command: str | None = None
    args: list[str] | None = None
    env: dict[str, str] | None = None
    url: str | None = None
    headers: dict[str, str] | None = None
    auth_ref: str | None = None
    enabled: bool = True

    @model_validator(mode="after")
    def _check(self):
        if self.transport == "stdio" and not self.command:
            raise ValueError("stdio requires command")
        if self.transport != "stdio" and not self.url:
            raise ValueError(f"{self.transport} requires url")
        return self


class MCPServerOut(MCPServerIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
    last_health_check: datetime | None = None
    available_tools: list[str] = Field(default_factory=list)
```

- [ ] **Step 3: Append `mcp_server` to `__init__.py` and commit**

```bash
git add backend/app/db/models/mcp_server.py backend/app/db/models/__init__.py backend/app/schemas/mcp_server.py
git commit -m "feat(backend): MCPServer entity"
```

---

## Task 11: A2AEndpoint entity

**Files:** `backend/app/db/models/a2a_endpoint.py`, `backend/app/schemas/a2a_endpoint.py`, modify `__init__.py`.

- [ ] **Step 1: Write `backend/app/db/models/a2a_endpoint.py`**

```python
from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

A2A_DIRECTIONS = ("client", "server")


class A2AEndpoint(Base):
    __tablename__ = "a2a_endpoints"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)
    agent_card_url: Mapped[str | None] = mapped_column(String(500))
    public_url: Mapped[str | None] = mapped_column(String(500))
    timeout_sec: Mapped[int] = mapped_column(Integer, default=120, nullable=False)
    max_turns: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    auth_ref: Mapped[str | None] = mapped_column(ForeignKey("secrets.id"))
```

- [ ] **Step 2: Write `backend/app/schemas/a2a_endpoint.py`**

```python
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.db.models.a2a_endpoint import A2A_DIRECTIONS


class A2AEndpointIn(BaseModel):
    name: str
    direction: str = Field(pattern=r"^(" + "|".join(A2A_DIRECTIONS) + r")$")
    agent_card_url: str | None = None
    public_url: str | None = None
    timeout_sec: int = 120
    max_turns: int = 10
    auth_ref: str | None = None

    @model_validator(mode="after")
    def _check(self):
        if self.direction == "client" and not self.agent_card_url:
            raise ValueError("client requires agent_card_url")
        if self.direction == "server" and not self.public_url:
            raise ValueError("server requires public_url")
        return self


class A2AEndpointOut(A2AEndpointIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
```

- [ ] **Step 3: Append to `__init__.py` and commit**

```bash
git add backend/app/db/models/a2a_endpoint.py backend/app/db/models/__init__.py backend/app/schemas/a2a_endpoint.py
git commit -m "feat(backend): A2AEndpoint entity"
```

---

## Task 12: Tool entity

**Files:** `backend/app/db/models/tool.py`, `backend/app/schemas/tool.py`, modify `__init__.py`.

- [ ] **Step 1: Write `backend/app/db/models/tool.py`**

```python
from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column

TOOL_KINDS = ("builtin_crewai", "python_callable", "mcp_tool_ref")


class Tool(Base):
    __tablename__ = "tools"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    mcp_server_id: Mapped[str | None] = mapped_column(ForeignKey("mcp_servers.id"))
    mcp_tool_name: Mapped[str | None] = mapped_column(String(120))
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
```

- [ ] **Step 2: Write `backend/app/schemas/tool.py`**

```python
from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.db.models.tool import TOOL_KINDS


class ToolIn(BaseModel):
    name: str
    kind: str = Field(pattern=r"^(" + "|".join(TOOL_KINDS) + r")$")
    mcp_server_id: str | None = None
    mcp_tool_name: str | None = None
    config: dict = Field(default_factory=dict)

    @model_validator(mode="after")
    def _check(self):
        if self.kind == "mcp_tool_ref" and not (self.mcp_server_id and self.mcp_tool_name):
            raise ValueError("mcp_tool_ref requires mcp_server_id and mcp_tool_name")
        return self


class ToolOut(ToolIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
```

- [ ] **Step 3: Append to `__init__.py` and commit**

```bash
git add backend/app/db/models/tool.py backend/app/db/models/__init__.py backend/app/schemas/tool.py
git commit -m "feat(backend): Tool entity"
```

---

## Task 13: Agent entity with join tables and custom router

**Files:** `backend/app/db/models/agent.py`, `backend/app/schemas/agent.py`, `backend/app/api/routers/__init__.py`, `backend/app/api/routers/agents.py`, `backend/tests/test_agent_entity.py`.

- [ ] **Step 1: Write `backend/app/db/models/agent.py`**

```python
from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.types import pk_column


class AgentAbility(Base):
    __tablename__ = "agent_abilities"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    ability_id: Mapped[str] = mapped_column(ForeignKey("abilities.id"), primary_key=True)
    model_override_id: Mapped[str | None] = mapped_column(ForeignKey("models.id"))


class AgentTool(Base):
    __tablename__ = "agent_tools"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    tool_id: Mapped[str] = mapped_column(ForeignKey("tools.id"), primary_key=True)


class AgentMCP(Base):
    __tablename__ = "agent_mcps"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    mcp_server_id: Mapped[str] = mapped_column(ForeignKey("mcp_servers.id"), primary_key=True)


class AgentA2A(Base):
    __tablename__ = "agent_a2as"
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True)
    a2a_endpoint_id: Mapped[str] = mapped_column(ForeignKey("a2a_endpoints.id"), primary_key=True)


class Agent(Base):
    __tablename__ = "agents"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    role: Mapped[str] = mapped_column(String(255), nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    backstory: Mapped[str] = mapped_column(Text, default="", nullable=False)
    primary_model_id: Mapped[str] = mapped_column(ForeignKey("models.id"), nullable=False)
    allow_delegation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    memory_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    abilities: Mapped[list[AgentAbility]] = relationship(AgentAbility, cascade="all, delete-orphan")
    tools: Mapped[list[AgentTool]] = relationship(AgentTool, cascade="all, delete-orphan")
    mcps: Mapped[list[AgentMCP]] = relationship(AgentMCP, cascade="all, delete-orphan")
    a2as: Mapped[list[AgentA2A]] = relationship(AgentA2A, cascade="all, delete-orphan")
```

- [ ] **Step 2: Write `backend/app/schemas/agent.py`**

```python
from pydantic import BaseModel, ConfigDict, Field


class AgentAbilityRef(BaseModel):
    ability_id: str
    model_override_id: str | None = None


class AgentIn(BaseModel):
    name: str
    role: str
    goal: str
    backstory: str = ""
    primary_model_id: str
    allow_delegation: bool = False
    memory_enabled: bool = True
    abilities: list[AgentAbilityRef] = Field(default_factory=list)
    tool_ids: list[str] = Field(default_factory=list)
    mcp_server_ids: list[str] = Field(default_factory=list)
    a2a_endpoint_ids: list[str] = Field(default_factory=list)


class AgentOut(AgentIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
```

- [ ] **Step 3: Write `backend/app/api/routers/__init__.py`** (empty)

- [ ] **Step 4: Write `backend/app/api/routers/agents.py`**

```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.agent import Agent, AgentA2A, AgentAbility, AgentMCP, AgentTool
from app.schemas.agent import AgentIn, AgentOut


def build_agents_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/agents", tags=["agents"])

    def _to_out(a: Agent) -> AgentOut:
        return AgentOut(
            id=a.id, name=a.name, role=a.role, goal=a.goal,
            backstory=a.backstory, primary_model_id=a.primary_model_id,
            allow_delegation=a.allow_delegation, memory_enabled=a.memory_enabled,
            abilities=[{"ability_id": ab.ability_id,
                        "model_override_id": ab.model_override_id} for ab in a.abilities],
            tool_ids=[t.tool_id for t in a.tools],
            mcp_server_ids=[m.mcp_server_id for m in a.mcps],
            a2a_endpoint_ids=[e.a2a_endpoint_id for e in a.a2as],
        )

    def _apply(a: Agent, p: AgentIn) -> None:
        a.name = p.name; a.role = p.role; a.goal = p.goal; a.backstory = p.backstory
        a.primary_model_id = p.primary_model_id
        a.allow_delegation = p.allow_delegation
        a.memory_enabled = p.memory_enabled
        a.abilities = [AgentAbility(agent_id=a.id, ability_id=x.ability_id,
                                    model_override_id=x.model_override_id) for x in p.abilities]
        a.tools = [AgentTool(agent_id=a.id, tool_id=t) for t in p.tool_ids]
        a.mcps = [AgentMCP(agent_id=a.id, mcp_server_id=m) for m in p.mcp_server_ids]
        a.a2as = [AgentA2A(agent_id=a.id, a2a_endpoint_id=e) for e in p.a2a_endpoint_ids]

    @router.get("", response_model=list[AgentOut])
    def list_agents():
        with session_factory() as s:
            return [_to_out(a) for a in s.execute(select(Agent)).scalars()]

    @router.post("", response_model=AgentOut, status_code=status.HTTP_201_CREATED)
    def create_agent(payload: AgentIn):
        with session_factory() as s:
            a = Agent(name=payload.name, role=payload.role, goal=payload.goal,
                      backstory=payload.backstory,
                      primary_model_id=payload.primary_model_id,
                      allow_delegation=payload.allow_delegation,
                      memory_enabled=payload.memory_enabled)
            s.add(a); s.flush(); _apply(a, payload); s.commit(); s.refresh(a)
            return _to_out(a)

    @router.get("/{agent_id}", response_model=AgentOut)
    def read_agent(agent_id: str):
        with session_factory() as s:
            a = s.get(Agent, agent_id)
            if not a: raise HTTPException(status_code=404)
            return _to_out(a)

    @router.put("/{agent_id}", response_model=AgentOut)
    def update_agent(agent_id: str, payload: AgentIn):
        with session_factory() as s:
            a = s.get(Agent, agent_id)
            if not a: raise HTTPException(status_code=404)
            _apply(a, payload); s.commit(); s.refresh(a)
            return _to_out(a)

    @router.delete("/{agent_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_agent(agent_id: str):
        with session_factory() as s:
            a = s.get(Agent, agent_id)
            if not a: raise HTTPException(status_code=404)
            s.delete(a); s.commit()

    return router
```

- [ ] **Step 5: Write `backend/tests/test_agent_entity.py`**

```python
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
```

- [ ] **Step 6: Update `__init__.py`, run tests, commit**

```bash
cd backend && uv run pytest tests/test_agent_entity.py -v
# Expected: PASS
git add backend/app/db/models/agent.py backend/app/db/models/__init__.py \
        backend/app/schemas/agent.py backend/app/api/routers/ \
        backend/tests/test_agent_entity.py
git commit -m "feat(backend): Agent entity with joins"
```

---

## Task 14: Task and Crew entities (models + schemas only)

**Files:** `backend/app/db/models/task.py`, `backend/app/db/models/crew.py`, `backend/app/schemas/task.py`, `backend/app/schemas/crew.py`, modify `__init__.py`.

- [ ] **Step 1: Write `backend/app/db/models/task.py`**

```python
from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base import Base
from app.db.types import pk_column


class TaskAbility(Base):
    __tablename__ = "task_abilities"
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    ability_id: Mapped[str] = mapped_column(ForeignKey("abilities.id"), primary_key=True)


class TaskTool(Base):
    __tablename__ = "task_tools"
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id", ondelete="CASCADE"), primary_key=True)
    tool_id: Mapped[str] = mapped_column(ForeignKey("tools.id"), primary_key=True)


class Task(Base):
    __tablename__ = "tasks"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(Text, default="", nullable=False)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), nullable=False)
    context_task_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    async_execution: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    schedule_kind: Mapped[str] = mapped_column(String(20), default="manual", nullable=False)
    cron_expr: Mapped[str | None] = mapped_column(String(120))
    interval_sec: Mapped[int | None] = mapped_column(Integer)
    event_name: Mapped[str | None] = mapped_column(String(120))
    oversight_mode: Mapped[str] = mapped_column(String(10), default="HOOTL", nullable=False)
    checkpoint_label: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    rationale: Mapped[str] = mapped_column(Text, default="", nullable=False)
    auto_approve_after_sec: Mapped[int | None] = mapped_column(Integer)
    required_abilities: Mapped[list[TaskAbility]] = relationship(TaskAbility, cascade="all, delete-orphan")
    tools_override: Mapped[list[TaskTool]] = relationship(TaskTool, cascade="all, delete-orphan")
```

- [ ] **Step 2: Write `backend/app/db/models/crew.py`**

```python
from sqlalchemy import JSON, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class CrewAgent(Base):
    __tablename__ = "crew_agents"
    crew_id: Mapped[str] = mapped_column(ForeignKey("crews.id", ondelete="CASCADE"), primary_key=True)
    agent_id: Mapped[str] = mapped_column(ForeignKey("agents.id"), primary_key=True)


class Crew(Base):
    __tablename__ = "crews"
    id: Mapped[str] = pk_column()
    name: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    process: Mapped[str] = mapped_column(String(20), default="sequential", nullable=False)
    manager_model_id: Mapped[str | None] = mapped_column(ForeignKey("models.id"))
    task_order: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    memory_config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
```

- [ ] **Step 3: Write `backend/app/schemas/task.py`**

```python
from pydantic import BaseModel, ConfigDict, Field


class ScheduleIn(BaseModel):
    kind: str = Field(default="manual", pattern=r"^(cron|interval|on_event|manual)$")
    cron_expr: str | None = None
    interval_sec: int | None = None
    event_name: str | None = None


class OversightIn(BaseModel):
    mode: str = Field(default="HOOTL", pattern=r"^(HITL|HOTL|HOOTL)$")
    checkpoint_label: str = ""
    rationale: str = ""
    auto_approve_after_sec: int | None = None


class TaskIn(BaseModel):
    name: str
    description: str
    expected_output: str = ""
    agent_id: str
    required_ability_ids: list[str] = Field(default_factory=list)
    tool_override_ids: list[str] = Field(default_factory=list)
    context_task_ids: list[str] = Field(default_factory=list)
    async_execution: bool = False
    schedule: ScheduleIn = Field(default_factory=ScheduleIn)
    oversight: OversightIn = Field(default_factory=OversightIn)


class TaskOut(TaskIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
```

- [ ] **Step 4: Write `backend/app/schemas/crew.py`**

```python
from pydantic import BaseModel, ConfigDict, Field


class CrewIn(BaseModel):
    name: str
    process: str = Field(default="sequential", pattern=r"^(sequential|hierarchical)$")
    manager_model_id: str | None = None
    agent_ids: list[str] = Field(default_factory=list)
    task_order: list[str] = Field(default_factory=list)
    memory_config: dict = Field(default_factory=dict)


class CrewOut(CrewIn):
    model_config = ConfigDict(from_attributes=True)
    id: str
```

- [ ] **Step 5: Update `__init__.py` and commit**

```bash
git add backend/app/db/models/task.py backend/app/db/models/crew.py \
        backend/app/db/models/__init__.py backend/app/schemas/task.py backend/app/schemas/crew.py
git commit -m "feat(backend): Task and Crew entities"
```

---

## Task 15: Runtime tables + Task/Crew routers + initial migration

**Files:** `backend/app/db/models/run.py`, `oversight_item.py`, `chat.py`; `backend/app/api/routers/tasks.py`, `crews.py`; modify `__init__.py`; generate Alembic migration.

- [ ] **Step 1: Write `backend/app/db/models/run.py`**

```python
from datetime import datetime
from sqlalchemy import JSON, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class Run(Base):
    __tablename__ = "runs"
    id: Mapped[str] = pk_column()
    crew_id: Mapped[str | None] = mapped_column(ForeignKey("crews.id"))
    task_id: Mapped[str | None] = mapped_column(ForeignKey("tasks.id"))
    started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20), default="queued", nullable=False)
    trigger: Mapped[str] = mapped_column(String(20), nullable=False)
    inputs: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    outputs: Mapped[dict | None] = mapped_column(JSON)
    error: Mapped[str | None] = mapped_column(Text)


class RunEvent(Base):
    __tablename__ = "run_events"
    id: Mapped[str] = pk_column()
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"), nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
```

- [ ] **Step 2: Write `backend/app/db/models/oversight_item.py`**

```python
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class OversightItem(Base):
    __tablename__ = "oversight_items"
    id: Mapped[str] = pk_column()
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"), nullable=False)
    task_id: Mapped[str] = mapped_column(ForeignKey("tasks.id"), nullable=False)
    mode: Mapped[str] = mapped_column(String(10), nullable=False)
    state: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    draft_output: Mapped[str] = mapped_column(Text, default="", nullable=False)
    decision: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)
```

- [ ] **Step 3: Write `backend/app/db/models/chat.py`**

```python
from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.base import Base
from app.db.types import pk_column


class ChatThread(Base):
    __tablename__ = "chat_threads"
    id: Mapped[str] = pk_column()
    target_kind: Mapped[str] = mapped_column(String(10), nullable=False)
    target_id: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)


class ChatMessage(Base):
    __tablename__ = "chat_messages"
    id: Mapped[str] = pk_column()
    thread_id: Mapped[str] = mapped_column(ForeignKey("chat_threads.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(10), nullable=False)
    agent_id: Mapped[str | None] = mapped_column(ForeignKey("agents.id"))
    content: Mapped[str] = mapped_column(Text, nullable=False)
    ts: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)
    run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.id"))
```

- [ ] **Step 4: Write `backend/app/api/routers/tasks.py`** (full join-aware router; mirrors `agents.py`)

```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from app.db.models.task import Task, TaskAbility, TaskTool
from app.schemas.task import OversightIn, ScheduleIn, TaskIn, TaskOut


def build_tasks_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/tasks", tags=["tasks"])

    def _to_out(t: Task) -> TaskOut:
        return TaskOut(
            id=t.id, name=t.name, description=t.description,
            expected_output=t.expected_output, agent_id=t.agent_id,
            required_ability_ids=[r.ability_id for r in t.required_abilities],
            tool_override_ids=[r.tool_id for r in t.tools_override],
            context_task_ids=t.context_task_ids or [],
            async_execution=t.async_execution,
            schedule=ScheduleIn(kind=t.schedule_kind, cron_expr=t.cron_expr,
                                interval_sec=t.interval_sec, event_name=t.event_name),
            oversight=OversightIn(mode=t.oversight_mode, checkpoint_label=t.checkpoint_label,
                                  rationale=t.rationale, auto_approve_after_sec=t.auto_approve_after_sec),
        )

    def _apply(t: Task, p: TaskIn) -> None:
        t.name = p.name; t.description = p.description; t.expected_output = p.expected_output
        t.agent_id = p.agent_id; t.context_task_ids = p.context_task_ids
        t.async_execution = p.async_execution
        t.schedule_kind = p.schedule.kind; t.cron_expr = p.schedule.cron_expr
        t.interval_sec = p.schedule.interval_sec; t.event_name = p.schedule.event_name
        t.oversight_mode = p.oversight.mode; t.checkpoint_label = p.oversight.checkpoint_label
        t.rationale = p.oversight.rationale
        t.auto_approve_after_sec = p.oversight.auto_approve_after_sec
        t.required_abilities = [TaskAbility(task_id=t.id, ability_id=x) for x in p.required_ability_ids]
        t.tools_override = [TaskTool(task_id=t.id, tool_id=x) for x in p.tool_override_ids]

    @router.get("", response_model=list[TaskOut])
    def list_tasks():
        with session_factory() as s:
            return [_to_out(t) for t in s.execute(select(Task)).scalars()]

    @router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
    def create_task(payload: TaskIn):
        with session_factory() as s:
            t = Task(name=payload.name, description=payload.description, agent_id=payload.agent_id)
            s.add(t); s.flush(); _apply(t, payload); s.commit(); s.refresh(t)
            return _to_out(t)

    @router.get("/{task_id}", response_model=TaskOut)
    def read_task(task_id: str):
        with session_factory() as s:
            t = s.get(Task, task_id)
            if not t: raise HTTPException(status_code=404)
            return _to_out(t)

    @router.put("/{task_id}", response_model=TaskOut)
    def update_task(task_id: str, payload: TaskIn):
        with session_factory() as s:
            t = s.get(Task, task_id)
            if not t: raise HTTPException(status_code=404)
            _apply(t, payload); s.commit(); s.refresh(t)
            return _to_out(t)

    @router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_task(task_id: str):
        with session_factory() as s:
            t = s.get(Task, task_id)
            if not t: raise HTTPException(status_code=404)
            s.delete(t); s.commit()

    return router
```

- [ ] **Step 5: Write `backend/app/api/routers/crews.py`**

```python
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from app.db.models.crew import Crew, CrewAgent
from app.schemas.crew import CrewIn, CrewOut


def build_crews_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/crews", tags=["crews"])

    def _agent_ids(s, crew_id: str) -> list[str]:
        return [r.agent_id for r in s.execute(
            select(CrewAgent).where(CrewAgent.crew_id == crew_id)
        ).scalars()]

    def _to_out(c: Crew, agent_ids: list[str]) -> CrewOut:
        return CrewOut(id=c.id, name=c.name, process=c.process,
                       manager_model_id=c.manager_model_id,
                       agent_ids=agent_ids, task_order=c.task_order,
                       memory_config=c.memory_config)

    def _set_agents(s, crew: Crew, agent_ids: list[str]):
        s.query(CrewAgent).filter(CrewAgent.crew_id == crew.id).delete()
        for aid in agent_ids:
            s.add(CrewAgent(crew_id=crew.id, agent_id=aid))

    @router.get("", response_model=list[CrewOut])
    def list_crews():
        with session_factory() as s:
            return [_to_out(c, _agent_ids(s, c.id)) for c in s.execute(select(Crew)).scalars()]

    @router.post("", response_model=CrewOut, status_code=status.HTTP_201_CREATED)
    def create_crew(payload: CrewIn):
        with session_factory() as s:
            c = Crew(name=payload.name, process=payload.process,
                     manager_model_id=payload.manager_model_id,
                     task_order=payload.task_order, memory_config=payload.memory_config)
            s.add(c); s.flush()
            _set_agents(s, c, payload.agent_ids); s.commit(); s.refresh(c)
            return _to_out(c, payload.agent_ids)

    @router.get("/{crew_id}", response_model=CrewOut)
    def read_crew(crew_id: str):
        with session_factory() as s:
            c = s.get(Crew, crew_id)
            if not c: raise HTTPException(status_code=404)
            return _to_out(c, _agent_ids(s, c.id))

    @router.put("/{crew_id}", response_model=CrewOut)
    def update_crew(crew_id: str, payload: CrewIn):
        with session_factory() as s:
            c = s.get(Crew, crew_id)
            if not c: raise HTTPException(status_code=404)
            c.name = payload.name; c.process = payload.process
            c.manager_model_id = payload.manager_model_id
            c.task_order = payload.task_order; c.memory_config = payload.memory_config
            _set_agents(s, c, payload.agent_ids); s.commit(); s.refresh(c)
            return _to_out(c, payload.agent_ids)

    @router.delete("/{crew_id}", status_code=status.HTTP_204_NO_CONTENT)
    def delete_crew(crew_id: str):
        with session_factory() as s:
            c = s.get(Crew, crew_id)
            if not c: raise HTTPException(status_code=404)
            s.delete(c); s.commit()

    return router
```

- [ ] **Step 6: Update `backend/app/db/models/__init__.py`**

```python
from app.db.models import (
    secret, model, ability, mcp_server, a2a_endpoint, tool,
    agent, task, crew, run, oversight_item, chat,
)  # noqa: F401
```

- [ ] **Step 7: Generate the first migration**

```powershell
cd backend
$env:AURONEXUS_MIGRATE_PASSWORD = "devpassword"
$env:AURONEXUS_DB_PATH = "data/dev.db"
uv run alembic revision --autogenerate -m "initial catalog"
uv run alembic upgrade head
```

Expected: A new file `backend/alembic/versions/<timestamp>_initial_catalog.py`; `upgrade head` exits 0.

- [ ] **Step 8: Commit**

```bash
git add backend/app/db/models/ backend/app/api/routers/ backend/alembic/versions/
git commit -m "feat(backend): runtime tables + Task/Crew routers + initial migration"
```

---

**End of Phase 2.** All catalog and runtime tables exist with migrations. Every entity has a router (generic for simple shapes, custom for join-heavy ones). Phase 3 wires app composition and starts the frontend.

---

# Phase 3 — App composition · auth · frontend scaffold · first catalog page

## Task 16: Auth router (master-password unlock) + app composition

**Files:**
- Create: `backend/app/api/routers/auth.py`
- Create: `backend/app/api/deps.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/test_auth_flow.py`

- [ ] **Step 1: Write `backend/app/api/deps.py`**

```python
from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Optional

from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.db.base import make_engine
from app.db.session import make_session_factory
from app.secrets_box import SecretsBox
from app.vault import Vault, VaultError


@dataclass
class AppState:
    vault: Vault
    engine: Optional[Engine] = None
    sessions: Optional[sessionmaker] = None
    secrets: Optional[SecretsBox] = None
    lock: RLock = field(default_factory=RLock)

    def unlock(self, password: str, *, creating: bool) -> None:
        with self.lock:
            if creating:
                self.vault.create(master_password=password)
            else:
                self.vault.unlock(master_password=password)
            self.engine = make_engine(self.vault)
            self.sessions = make_session_factory(self.engine)
            self.secrets = SecretsBox(self.vault.key())

    def require_unlocked(self) -> sessionmaker:
        if self.sessions is None:
            raise VaultError("Vault is locked")
        return self.sessions
```

- [ ] **Step 2: Write `backend/app/api/routers/auth.py`**

```python
from __future__ import annotations

from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.api.deps import AppState
from app.vault import VaultError


class UnlockIn(BaseModel):
    password: str


class StatusOut(BaseModel):
    initialized: bool
    unlocked: bool


def build_auth_router(state: AppState) -> APIRouter:
    router = APIRouter(prefix="/api/auth", tags=["auth"])

    @router.get("/status", response_model=StatusOut)
    def auth_status() -> StatusOut:
        return StatusOut(
            initialized=state.vault.db_path.exists(),
            unlocked=state.vault.is_unlocked(),
        )

    @router.post("/initialize")
    def initialize(payload: UnlockIn) -> dict:
        try:
            state.unlock(payload.password, creating=True)
        except VaultError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
        return {"status": "ok"}

    @router.post("/unlock")
    def unlock(payload: UnlockIn) -> dict:
        try:
            state.unlock(payload.password, creating=False)
        except VaultError as e:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
        return {"status": "ok"}

    return router
```

- [ ] **Step 3: Rewrite `backend/app/main.py`**

```python
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException, status
from fastapi.staticfiles import StaticFiles

from app.api.crud import build_crud_router
from app.api.deps import AppState
from app.api.routers.agents import build_agents_router
from app.api.routers.auth import build_auth_router
from app.api.routers.crews import build_crews_router
from app.api.routers.tasks import build_tasks_router
from app.config import get_settings
from app.db.models.a2a_endpoint import A2AEndpoint
from app.db.models.ability import Ability
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.db.models.tool import Tool
from app.schemas.a2a_endpoint import A2AEndpointIn, A2AEndpointOut
from app.schemas.ability import AbilityIn, AbilityOut
from app.schemas.mcp_server import MCPServerIn, MCPServerOut
from app.schemas.model import ModelIn, ModelOut
from app.schemas.tool import ToolIn, ToolOut
from app.vault import Vault


def create_app() -> FastAPI:
    settings = get_settings()
    state = AppState(vault=Vault(db_path=settings.db_path))
    app = FastAPI(title="Auronexus", version="0.1.0")
    app.state.app_state = state

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(build_auth_router(state))

    def _sessions():
        if state.sessions is None:
            raise HTTPException(status_code=status.HTTP_423_LOCKED, detail="Vault locked")
        return state.sessions

    for prefix, tag, model, sin, sout in (
        ("/api/models", "models", Model, ModelIn, ModelOut),
        ("/api/abilities", "abilities", Ability, AbilityIn, AbilityOut),
        ("/api/mcp_servers", "mcp_servers", MCPServer, MCPServerIn, MCPServerOut),
        ("/api/a2a_endpoints", "a2a_endpoints", A2AEndpoint, A2AEndpointIn, A2AEndpointOut),
        ("/api/tools", "tools", Tool, ToolIn, ToolOut),
    ):
        app.include_router(build_crud_router(
            prefix=prefix, tag=tag, model=model, schema_in=sin, schema_out=sout,
            session_factory=lambda: _sessions()(),
        ))

    app.include_router(build_agents_router(lambda: _sessions()()))
    app.include_router(build_tasks_router(lambda: _sessions()()))
    app.include_router(build_crews_router(lambda: _sessions()()))

    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")

    return app


app = create_app()
```

- [ ] **Step 4: Write `backend/tests/test_auth_flow.py`**

```python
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
```

- [ ] **Step 5: Run, commit**

```bash
cd backend && uv run pytest tests/test_auth_flow.py -v
# Expected: PASS
git add backend/app/api/ backend/app/main.py backend/tests/test_auth_flow.py
git commit -m "feat(backend): auth router, app composition wiring all CRUD routers"
```

---

## Task 17: Frontend scaffold (Vite + React + TS + Tailwind + Router + TanStack Query)

**Files:**
- Create: `frontend/vite.config.ts`, `frontend/tsconfig.json`, `frontend/tsconfig.node.json`
- Create: `frontend/tailwind.config.ts`, `frontend/postcss.config.js`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`, `frontend/src/App.tsx`, `frontend/src/router.tsx`
- Create: `frontend/src/index.css`

- [ ] **Step 1: Run pnpm install**

```bash
cd frontend && pnpm install
```

Expected: `node_modules/` populated. No errors.

- [ ] **Step 2: Write `frontend/vite.config.ts`**

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import path from "node:path";

export default defineConfig({
  plugins: [react()],
  resolve: { alias: { "@": path.resolve(__dirname, "src") } },
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8765",
      "/ws": { target: "ws://127.0.0.1:8765", ws: true },
    },
  },
  build: { outDir: "../backend/app/static", emptyOutDir: true },
});
```

- [ ] **Step 3: Write `frontend/tsconfig.json`**

```json
{
  "compilerOptions": {
    "target": "ES2022",
    "lib": ["ES2022", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "moduleResolution": "bundler",
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "esModuleInterop": true,
    "skipLibCheck": true,
    "resolveJsonModule": true,
    "allowImportingTsExtensions": true,
    "noEmit": true,
    "baseUrl": ".",
    "paths": { "@/*": ["src/*"] }
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

- [ ] **Step 4: Write `frontend/tsconfig.node.json`**

```json
{
  "compilerOptions": {
    "composite": true,
    "skipLibCheck": true,
    "module": "ESNext",
    "moduleResolution": "bundler",
    "allowSyntheticDefaultImports": true
  },
  "include": ["vite.config.ts"]
}
```

- [ ] **Step 5: Write `frontend/tailwind.config.ts`**

```ts
import type { Config } from "tailwindcss";

export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        canvas: "#f5f4ef",
        ink: "#1a1a18",
        muted: "#5f5e5a",
        line: "rgba(0,0,0,0.12)",
        // Phase pills (from mockup)
        p1: { bg: "#E6F1FB", fg: "#0C447C", line: "#85B7EB" },
        p2: { bg: "#E1F5EE", fg: "#085041", line: "#5DCAA5" },
        p3: { bg: "#FAEEDA", fg: "#633806", line: "#EF9F27" },
        p4: { bg: "#EEEDFE", fg: "#3C3489", line: "#AFA9EC" },
        p5: { bg: "#FAECE7", fg: "#712B13", line: "#F0997B" },
        p6: { bg: "#FDE8F5", fg: "#7A1255", line: "#E87ACC" },
        hitl: { bg: "#FCEBEB", fg: "#791F1F", line: "#F09595" },
        hotl: { bg: "#FAEEDA", fg: "#633806", line: "#EF9F27" },
        hootl: { bg: "#EAF3DE", fg: "#27500A", line: "#97C459" },
      },
      fontFamily: { sans: ["system-ui", "-apple-system", "sans-serif"] },
    },
  },
} satisfies Config;
```

- [ ] **Step 6: Write `frontend/postcss.config.js`**

```js
export default { plugins: { tailwindcss: {}, autoprefixer: {} } };
```

- [ ] **Step 7: Write `frontend/index.html`**

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width,initial-scale=1.0" />
    <title>Auronexus</title>
  </head>
  <body class="bg-canvas text-ink font-sans">
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 8: Write `frontend/src/index.css`**

```css
@tailwind base;
@tailwind components;
@tailwind utilities;
```

- [ ] **Step 9: Write `frontend/src/main.tsx`**

```tsx
import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { RouterProvider } from "react-router-dom";

import { router } from "./router";
import "./index.css";

const qc = new QueryClient({ defaultOptions: { queries: { staleTime: 30_000 } } });

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <QueryClientProvider client={qc}>
      <RouterProvider router={router} />
    </QueryClientProvider>
  </React.StrictMode>,
);
```

- [ ] **Step 10: Write `frontend/src/App.tsx`**

```tsx
import { Link, Outlet, useLocation } from "react-router-dom";
import clsx from "clsx";

const NAV = [
  { to: "/models", label: "Models" },
  { to: "/abilities", label: "Abilities" },
  { to: "/mcps", label: "MCP Servers" },
  { to: "/a2a", label: "A2A Endpoints" },
  { to: "/tools", label: "Tools" },
  { to: "/agents", label: "Agents" },
  { to: "/tasks", label: "Tasks" },
  { to: "/crews", label: "Crews" },
  { to: "/chat", label: "Chat" },
  { to: "/monitor", label: "Monitor" },
  { to: "/calendar", label: "Calendar" },
  { to: "/oversight", label: "Oversight" },
];

export default function App() {
  const loc = useLocation();
  return (
    <div className="min-h-screen flex">
      <aside className="w-56 border-r border-line bg-white p-4">
        <h1 className="text-lg font-medium mb-6">Auronexus</h1>
        <nav className="flex flex-col gap-1 text-sm">
          {NAV.map(n => (
            <Link key={n.to} to={n.to}
              className={clsx("px-2 py-1 rounded hover:bg-canvas",
                loc.pathname.startsWith(n.to) && "bg-canvas font-medium")}>
              {n.label}
            </Link>
          ))}
        </nav>
      </aside>
      <main className="flex-1 p-8 overflow-auto"><Outlet /></main>
    </div>
  );
}
```

- [ ] **Step 11: Write `frontend/src/router.tsx`** (placeholder pages for now)

```tsx
import { createBrowserRouter, Navigate } from "react-router-dom";
import App from "./App";
import Login from "./pages/Login";
import Placeholder from "./pages/Placeholder";

export const router = createBrowserRouter([
  { path: "/login", element: <Login /> },
  {
    path: "/",
    element: <App />,
    children: [
      { index: true, element: <Navigate to="/models" replace /> },
      { path: "models", element: <Placeholder name="Models" /> },
      { path: "abilities", element: <Placeholder name="Abilities" /> },
      { path: "mcps", element: <Placeholder name="MCP Servers" /> },
      { path: "a2a", element: <Placeholder name="A2A Endpoints" /> },
      { path: "tools", element: <Placeholder name="Tools" /> },
      { path: "agents", element: <Placeholder name="Agents" /> },
      { path: "tasks", element: <Placeholder name="Tasks" /> },
      { path: "crews", element: <Placeholder name="Crews" /> },
      { path: "chat", element: <Placeholder name="Chat" /> },
      { path: "monitor", element: <Placeholder name="Monitor" /> },
      { path: "calendar", element: <Placeholder name="Calendar" /> },
      { path: "oversight", element: <Placeholder name="Oversight" /> },
    ],
  },
]);
```

- [ ] **Step 12: Write `frontend/src/pages/Placeholder.tsx`** and `frontend/src/pages/Login.tsx`

`Placeholder.tsx`:

```tsx
export default function Placeholder({ name }: { name: string }) {
  return <h2 className="text-xl">{name} — coming soon</h2>;
}
```

`Login.tsx` (full implementation in Task 18):

```tsx
export default function Login() {
  return <div className="p-8">Login (implemented in Task 18)</div>;
}
```

- [ ] **Step 13: Smoke-run the frontend**

```bash
cd frontend && pnpm dev
```

Expected: Vite serves at http://localhost:5173. Visiting it renders the sidebar with the navigation list.

- [ ] **Step 14: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): Vite + React + TS + Tailwind scaffold with sidebar routing"
```

---

## Task 18: API client generation + session store + Login page

**Files:**
- Create: `frontend/src/api/types.ts` (generated)
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/store/session.ts`
- Modify: `frontend/src/pages/Login.tsx`
- Modify: `frontend/src/router.tsx` (add session guard)
- Modify: `frontend/package.json` scripts (add `gen:api`)

- [ ] **Step 1: Add the openapi-typescript generation script**

Modify `frontend/package.json` scripts:

```json
"scripts": {
  "dev": "vite",
  "build": "tsc -b && vite build",
  "preview": "vite preview",
  "gen:api": "openapi-typescript http://127.0.0.1:8765/openapi.json -o src/api/types.ts"
}
```

- [ ] **Step 2: Run the backend in one terminal, then generate**

```bash
# terminal 1
cd backend && uv run uvicorn app.main:app --port 8765
# terminal 2
cd frontend && pnpm gen:api
```

Expected: `frontend/src/api/types.ts` is generated, containing path and component types.

- [ ] **Step 3: Write `frontend/src/api/client.ts`**

```ts
import type { paths } from "./types";

type Method = "GET" | "POST" | "PUT" | "DELETE";

async function call<T = unknown>(method: Method, path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: body ? { "Content-Type": "application/json" } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${text}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  get: <T>(path: string) => call<T>("GET", path),
  post: <T>(path: string, body: unknown) => call<T>("POST", path, body),
  put: <T>(path: string, body: unknown) => call<T>("PUT", path, body),
  del: (path: string) => call<void>("DELETE", path),
};

export type { paths };
```

- [ ] **Step 4: Write `frontend/src/store/session.ts`**

```ts
import { create } from "zustand";

import { api } from "@/api/client";

type Status = { initialized: boolean; unlocked: boolean };

type SessionState = {
  status: Status | null;
  refresh: () => Promise<void>;
  initialize: (password: string) => Promise<void>;
  unlock: (password: string) => Promise<void>;
};

export const useSession = create<SessionState>((set) => ({
  status: null,
  async refresh() {
    const status = await api.get<Status>("/api/auth/status");
    set({ status });
  },
  async initialize(password: string) {
    await api.post("/api/auth/initialize", { password });
    await api.get("/api/auth/status").then((s) => set({ status: s as Status }));
  },
  async unlock(password: string) {
    await api.post("/api/auth/unlock", { password });
    await api.get("/api/auth/status").then((s) => set({ status: s as Status }));
  },
}));
```

- [ ] **Step 5: Replace `frontend/src/pages/Login.tsx`**

```tsx
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import { useSession } from "@/store/session";

export default function Login() {
  const { status, refresh, initialize, unlock } = useSession();
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  useEffect(() => { refresh(); }, [refresh]);
  useEffect(() => { if (status?.unlocked) navigate("/models"); }, [status, navigate]);

  if (!status) return <div className="p-8">Loading…</div>;

  const isFirstRun = !status.initialized;
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      if (isFirstRun) {
        if (password !== confirm) { setError("Passwords don't match"); return; }
        await initialize(password);
      } else {
        await unlock(password);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed");
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center bg-canvas">
      <form onSubmit={submit} className="bg-white border border-line rounded-xl p-8 w-96 space-y-4">
        <h1 className="text-xl font-medium">Auronexus</h1>
        <p className="text-sm text-muted">
          {isFirstRun
            ? "Create your master password. There is no recovery — store it safely."
            : "Enter your master password to unlock the vault."}
        </p>
        <input type="password" autoFocus required placeholder="Master password"
               className="w-full border border-line rounded px-3 py-2 text-sm"
               value={password} onChange={(e) => setPassword(e.target.value)} />
        {isFirstRun && (
          <input type="password" required placeholder="Confirm password"
                 className="w-full border border-line rounded px-3 py-2 text-sm"
                 value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        )}
        {error && <div className="text-sm text-hitl-fg">{error}</div>}
        <button type="submit" className="w-full bg-ink text-white py-2 rounded text-sm">
          {isFirstRun ? "Create vault" : "Unlock"}
        </button>
      </form>
    </div>
  );
}
```

- [ ] **Step 6: Add session guard to `frontend/src/router.tsx`**

Wrap the `App` element in a `<RequireSession>` that calls `useSession.refresh()` on mount and redirects to `/login` if `!unlocked`. Add `RequireSession.tsx`:

```tsx
import { useEffect } from "react";
import { Navigate, Outlet } from "react-router-dom";

import { useSession } from "@/store/session";

export default function RequireSession() {
  const { status, refresh } = useSession();
  useEffect(() => { if (!status) refresh(); }, [status, refresh]);
  if (!status) return <div className="p-8">Loading…</div>;
  if (!status.unlocked) return <Navigate to="/login" replace />;
  return <Outlet />;
}
```

Wrap the App branch:

```tsx
{
  element: <RequireSession />,
  children: [{ path: "/", element: <App />, children: [...] }],
}
```

- [ ] **Step 7: Smoke-test end-to-end**

Run backend + frontend. Visit http://localhost:5173. Expect: redirected to `/login`, can create a vault, then redirected to `/models`.

- [ ] **Step 8: Commit**

```bash
git add frontend/
git commit -m "feat(frontend): API client, session store, master-password login"
```

---

## Task 19: Generic resource hook (TanStack Query)

**Files:**
- Create: `frontend/src/api/useResource.ts`

- [ ] **Step 1: Write `frontend/src/api/useResource.ts`**

```ts
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api } from "./client";

export function useList<T>(path: string, key: string) {
  return useQuery({ queryKey: [key], queryFn: () => api.get<T[]>(path) });
}

export function useItem<T>(path: string, key: string, id: string | undefined) {
  return useQuery({
    queryKey: [key, id],
    queryFn: () => api.get<T>(`${path}/${id}`),
    enabled: !!id,
  });
}

export function useCreate<T, P>(path: string, key: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: P) => api.post<T>(path, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: [key] }),
  });
}

export function useUpdate<T, P>(path: string, key: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: P }) =>
      api.put<T>(`${path}/${id}`, payload),
    onSuccess: () => qc.invalidateQueries({ queryKey: [key] }),
  });
}

export function useDelete(path: string, key: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => api.del(`${path}/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: [key] }),
  });
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/api/useResource.ts
git commit -m "feat(frontend): generic resource hooks (list/item/create/update/delete)"
```

---

## Task 20: Models page (first end-to-end CRUD)

**Files:**
- Create: `frontend/src/pages/Models.tsx`
- Create: `frontend/src/components/ResourceTable.tsx`
- Modify: `frontend/src/router.tsx` (replace placeholder with `<Models/>`)

- [ ] **Step 1: Write `frontend/src/components/ResourceTable.tsx`**

```tsx
import clsx from "clsx";

export type Column<T> = { key: keyof T | string; header: string; render?: (row: T) => React.ReactNode };

export function ResourceTable<T extends { id: string }>({
  rows, columns, onEdit, onDelete,
}: {
  rows: T[];
  columns: Column<T>[];
  onEdit: (row: T) => void;
  onDelete: (row: T) => void;
}) {
  return (
    <table className="w-full text-sm border border-line bg-white rounded">
      <thead className="bg-canvas">
        <tr>
          {columns.map((c) => (
            <th key={String(c.key)} className="text-left px-3 py-2 font-medium">{c.header}</th>
          ))}
          <th className="px-3 py-2 w-32"></th>
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id} className={clsx("border-t border-line hover:bg-canvas/50")}>
            {columns.map((c) => (
              <td key={String(c.key)} className="px-3 py-2">
                {c.render ? c.render(row) : String((row as any)[c.key] ?? "")}
              </td>
            ))}
            <td className="px-3 py-2 text-right">
              <button onClick={() => onEdit(row)} className="text-muted hover:text-ink mr-3">Edit</button>
              <button onClick={() => onDelete(row)} className="text-hitl-fg hover:underline">Delete</button>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
```

- [ ] **Step 2: Write `frontend/src/pages/Models.tsx`**

```tsx
import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";

type Model = {
  id: string; name: string; provider: string; model_id: string;
  base_url: string | null; api_key_ref: string | null;
  supports: { text: boolean; vision: boolean; audio_in: boolean; audio_out: boolean; tools: boolean };
};

type ModelIn = Omit<Model, "id">;

const EMPTY: ModelIn = {
  name: "", provider: "openai", model_id: "", base_url: null, api_key_ref: null,
  supports: { text: true, vision: false, audio_in: false, audio_out: false, tools: true },
};

export default function Models() {
  const list = useList<Model>("/api/models", "models");
  const create = useCreate<Model, ModelIn>("/api/models", "models");
  const update = useUpdate<Model, ModelIn>("/api/models", "models");
  const del = useDelete("/api/models", "models");
  const [editing, setEditing] = useState<{ id: string | null; data: ModelIn } | null>(null);

  function startCreate() { setEditing({ id: null, data: { ...EMPTY } }); }
  function startEdit(m: Model) {
    const { id, ...rest } = m;
    setEditing({ id, data: rest });
  }
  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Models</h2>
        <button onClick={startCreate} className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add model</button>
      </div>
      <ResourceTable<Model>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "provider", header: "Provider" },
          { key: "model_id", header: "Model ID" },
          { key: "supports", header: "Supports",
            render: (m) => Object.entries(m.supports).filter(([, v]) => v).map(([k]) => k).join(", ") },
        ]}
        onEdit={startEdit}
        onDelete={(m) => { if (confirm(`Delete ${m.name}?`)) del.mutate(m.id); }}
      />
      {editing && (
        <ModelForm
          data={editing.data}
          onCancel={() => setEditing(null)}
          onChange={(d) => setEditing({ ...editing, data: d })}
          onSave={save}
        />
      )}
    </div>
  );
}

function ModelForm({
  data, onCancel, onChange, onSave,
}: { data: ModelIn; onCancel: () => void; onChange: (d: ModelIn) => void; onSave: () => void }) {
  return (
    <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
      <form
        onSubmit={(e) => { e.preventDefault(); onSave(); }}
        className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3"
      >
        <h3 className="font-medium">Model</h3>
        <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name"
               value={data.name} onChange={(e) => onChange({ ...data, name: e.target.value })} required />
        <select className="w-full border border-line rounded px-3 py-2 text-sm" value={data.provider}
                onChange={(e) => onChange({ ...data, provider: e.target.value })}>
          {["openai", "anthropic", "google", "ollama", "groq", "local", "custom"].map(p => (
            <option key={p} value={p}>{p}</option>
          ))}
        </select>
        <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Model ID (e.g. gpt-4o)"
               value={data.model_id} onChange={(e) => onChange({ ...data, model_id: e.target.value })} required />
        <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Base URL (optional)"
               value={data.base_url ?? ""} onChange={(e) => onChange({ ...data, base_url: e.target.value || null })} />
        <div className="grid grid-cols-3 gap-2 text-sm">
          {(["text","vision","audio_in","audio_out","tools"] as const).map((k) => (
            <label key={k} className="flex items-center gap-2">
              <input type="checkbox" checked={data.supports[k]}
                     onChange={(e) => onChange({ ...data, supports: { ...data.supports, [k]: e.target.checked } })} />
              {k}
            </label>
          ))}
        </div>
        <div className="flex justify-end gap-2 pt-2">
          <button type="button" onClick={onCancel} className="text-muted text-sm">Cancel</button>
          <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
        </div>
      </form>
    </div>
  );
}
```

- [ ] **Step 3: Wire `<Models />` into `router.tsx`** (replace the `Models` placeholder)

- [ ] **Step 4: Smoke-test**

Run backend + frontend, log in, click Models → "+ Add model", create GPT-4o (provider openai, model_id gpt-4o, supports text + vision + tools). Confirm it shows in the table. Edit it. Delete it. End-to-end CRUD works.

- [ ] **Step 5: Commit**

```bash
git add frontend/src/components/ResourceTable.tsx frontend/src/pages/Models.tsx frontend/src/router.tsx
git commit -m "feat(frontend): Models page with full CRUD"
```

---

**End of Phase 3.** First catalog page is live end-to-end. The pattern (resource hook + ResourceTable + modal form) repeats for the remaining catalog entities in Phase 4.

---

# Phase 4 — Remaining catalog pages

Tasks 21–24 are structural clones of `Models.tsx` from Task 20: same `useList/useCreate/useUpdate/useDelete` + `ResourceTable` + modal form pattern, but bound to a different resource. Tasks 25–26 are join-heavy and get full implementations.

## Task 21: Abilities page

**Files:** `frontend/src/pages/Abilities.tsx`, modify `router.tsx`.

- [ ] **Step 1: Write `frontend/src/pages/Abilities.tsx`**

```tsx
import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";

type Ability = {
  id: string; name: string; kind: string; description: string;
  default_model_id: string | null; required_supports: Record<string, boolean>;
};
type AbilityIn = Omit<Ability, "id">;
type Model = { id: string; name: string };

const KINDS = ["writing","thinking","vision","listening","speaking","memorising","access","custom"];
const EMPTY: AbilityIn = { name: "", kind: "writing", description: "",
                           default_model_id: null, required_supports: {} };

export default function Abilities() {
  const list = useList<Ability>("/api/abilities", "abilities");
  const models = useList<Model>("/api/models", "models");
  const create = useCreate<Ability, AbilityIn>("/api/abilities", "abilities");
  const update = useUpdate<Ability, AbilityIn>("/api/abilities", "abilities");
  const del = useDelete("/api/abilities", "abilities");
  const [editing, setEditing] = useState<{ id: string | null; data: AbilityIn } | null>(null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Abilities</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add ability</button>
      </div>
      <ResourceTable<Ability>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "kind", header: "Kind" },
          { key: "default_model_id", header: "Default model",
            render: (a) => models.data?.find(m => m.id === a.default_model_id)?.name ?? "—" },
        ]}
        onEdit={(a) => { const { id, ...rest } = a; setEditing({ id, data: rest }); }}
        onDelete={(a) => { if (confirm(`Delete ${a.name}?`)) del.mutate(a.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3">
            <h3 className="font-medium">Ability</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.kind}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, kind: e.target.value }})}>
              {KINDS.map(k => <option key={k} value={k}>{k}</option>)}
            </select>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Description"
                      value={editing.data.description}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, description: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm"
                    value={editing.data.default_model_id ?? ""}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, default_model_id: e.target.value || null }})}>
              <option value="">(no default model)</option>
              {models.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Wire into router, smoke test, commit**

```bash
git add frontend/src/pages/Abilities.tsx frontend/src/router.tsx
git commit -m "feat(frontend): Abilities CRUD page"
```

---

## Task 22: MCP Servers page with health-check probe

**Files:** `frontend/src/pages/MCPServers.tsx`, `backend/app/api/routers/mcp_probe.py`, `backend/app/runtime/mcp_loader.py` (skeleton).

- [ ] **Step 1: Write `backend/app/runtime/__init__.py`** (empty)

- [ ] **Step 2: Write `backend/app/runtime/mcp_loader.py`** (probe-only skeleton)

```python
from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator

from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters

from app.db.models.mcp_server import MCPServer


def build_server_params(server: MCPServer, plain_auth: str | None = None):
    if server.transport == "stdio":
        return StdioServerParameters(
            command=server.command or "",
            args=server.args or [],
            env=server.env or {},
        )
    headers = dict(server.headers or {})
    if plain_auth:
        headers["Authorization"] = plain_auth
    return {"url": server.url, "transport": server.transport.replace("_", "-"), "headers": headers}


@contextmanager
def probe(server: MCPServer) -> Iterator[list[str]]:
    """Connect, list tools, disconnect. Returns tool name list."""
    params = build_server_params(server)
    with MCPServerAdapter(params, connect_timeout=15) as tools:
        yield [t.name for t in tools]
```

- [ ] **Step 3: Write `backend/app/api/routers/mcp_probe.py`**

```python
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException, status
from sqlalchemy.orm import sessionmaker

from app.db.models.mcp_server import MCPServer
from app.runtime.mcp_loader import probe


def build_mcp_probe_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/mcp_servers", tags=["mcp_servers"])

    @router.post("/{server_id}/probe")
    def probe_server(server_id: str) -> dict:
        with session_factory() as s:
            server = s.get(MCPServer, server_id)
            if not server: raise HTTPException(status_code=404)
            try:
                with probe(server) as tools:
                    server.available_tools = tools
                    server.last_health_check = datetime.utcnow()
                    s.commit()
                    return {"tools": tools}
            except Exception as e:
                raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))

    return router
```

- [ ] **Step 4: Register the probe router in `backend/app/main.py`** (add `app.include_router(build_mcp_probe_router(lambda: _sessions()()))`).

- [ ] **Step 5: Write `frontend/src/pages/MCPServers.tsx`**

```tsx
import { useState } from "react";

import { api } from "@/api/client";
import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";

type MCPServer = {
  id: string; name: string; transport: "stdio" | "sse" | "streamable_http";
  command: string | null; args: string[] | null; env: Record<string, string> | null;
  url: string | null; headers: Record<string, string> | null; auth_ref: string | null;
  enabled: boolean; last_health_check: string | null; available_tools: string[];
};
type MCPServerIn = Omit<MCPServer, "id" | "last_health_check" | "available_tools">;

const EMPTY: MCPServerIn = {
  name: "", transport: "stdio", command: "", args: [], env: {},
  url: null, headers: null, auth_ref: null, enabled: true,
};

export default function MCPServers() {
  const list = useList<MCPServer>("/api/mcp_servers", "mcp_servers");
  const create = useCreate<MCPServer, MCPServerIn>("/api/mcp_servers", "mcp_servers");
  const update = useUpdate<MCPServer, MCPServerIn>("/api/mcp_servers", "mcp_servers");
  const del = useDelete("/api/mcp_servers", "mcp_servers");
  const [editing, setEditing] = useState<{ id: string | null; data: MCPServerIn } | null>(null);
  const [probing, setProbing] = useState<string | null>(null);

  async function probe(id: string) {
    setProbing(id);
    try {
      const res = await api.post<{ tools: string[] }>(`/api/mcp_servers/${id}/probe`, {});
      alert(`Tools: ${res.tools.join(", ") || "(none)"}`);
      list.refetch();
    } catch (e) { alert(`Probe failed: ${e instanceof Error ? e.message : e}`); }
    finally { setProbing(null); }
  }

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">MCP Servers</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add server</button>
      </div>
      <ResourceTable<MCPServer>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "transport", header: "Transport" },
          { key: "available_tools", header: "Tools",
            render: (s) => s.available_tools.length ? s.available_tools.join(", ") : "(probe to discover)" },
          { key: "actions", header: "",
            render: (s) => (
              <button onClick={() => probe(s.id)} disabled={probing === s.id}
                      className="text-sm text-blue-700 hover:underline">
                {probing === s.id ? "Probing…" : "Probe"}
              </button>
            )},
        ]}
        onEdit={(s) => { const { id, last_health_check, available_tools, ...rest } = s; setEditing({ id, data: rest }); }}
        onDelete={(s) => { if (confirm(`Delete ${s.name}?`)) del.mutate(s.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[560px] space-y-3">
            <h3 className="font-medium">MCP Server</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.transport}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, transport: e.target.value as MCPServerIn["transport"] }})}>
              <option value="stdio">stdio</option>
              <option value="sse">sse</option>
              <option value="streamable_http">streamable_http</option>
            </select>
            {editing.data.transport === "stdio" ? (
              <>
                <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="command (e.g. python)"
                       value={editing.data.command ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, command: e.target.value }})}/>
                <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="args (comma separated)"
                       value={(editing.data.args ?? []).join(",")}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, args: e.target.value.split(",").filter(Boolean) }})}/>
              </>
            ) : (
              <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="url"
                     value={editing.data.url ?? ""}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, url: e.target.value || null }})}/>
            )}
            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={editing.data.enabled}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, enabled: e.target.checked }})}/>
              enabled
            </label>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 6: Smoke-test by adding a stdio MCP** (e.g., the official `mcp-server-fetch` if installed), probing it, seeing tools listed. Commit.

```bash
git add backend/app/runtime/ backend/app/api/routers/mcp_probe.py backend/app/main.py frontend/src/pages/MCPServers.tsx frontend/src/router.tsx
git commit -m "feat: MCPServer CRUD page with health-check probe"
```

---

## Task 23: A2A Endpoints page

**Files:** `frontend/src/pages/A2AEndpoints.tsx`, wire into router.

- [ ] **Step 1: Write `frontend/src/pages/A2AEndpoints.tsx`** — clone of Task 22 minus probe, with fields: `name`, `direction` (client|server), `agent_card_url` (client) | `public_url` (server), `timeout_sec`, `max_turns`. Use the same `ResourceTable` pattern.

```tsx
import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";

type A2A = {
  id: string; name: string; direction: "client" | "server";
  agent_card_url: string | null; public_url: string | null;
  timeout_sec: number; max_turns: number; auth_ref: string | null;
};
type A2AIn = Omit<A2A, "id">;

const EMPTY: A2AIn = {
  name: "", direction: "client", agent_card_url: "", public_url: null,
  timeout_sec: 120, max_turns: 10, auth_ref: null,
};

export default function A2AEndpoints() {
  const list = useList<A2A>("/api/a2a_endpoints", "a2a_endpoints");
  const create = useCreate<A2A, A2AIn>("/api/a2a_endpoints", "a2a_endpoints");
  const update = useUpdate<A2A, A2AIn>("/api/a2a_endpoints", "a2a_endpoints");
  const del = useDelete("/api/a2a_endpoints", "a2a_endpoints");
  const [editing, setEditing] = useState<{ id: string | null; data: A2AIn } | null>(null);

  async function save() {
    if (!editing) return;
    const payload = { ...editing.data };
    if (payload.direction === "client") payload.public_url = null;
    if (payload.direction === "server") payload.agent_card_url = null;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload });
    else await create.mutateAsync(payload);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">A2A Endpoints</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add endpoint</button>
      </div>
      <ResourceTable<A2A>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "direction", header: "Direction" },
          { key: "url", header: "URL", render: (e) => e.agent_card_url ?? e.public_url ?? "—" },
        ]}
        onEdit={(e) => { const { id, ...rest } = e; setEditing({ id, data: rest }); }}
        onDelete={(e) => { if (confirm(`Delete ${e.name}?`)) del.mutate(e.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3">
            <h3 className="font-medium">A2A Endpoint</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.direction}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, direction: e.target.value as "client" | "server" }})}>
              <option value="client">client (outbound)</option>
              <option value="server">server (inbound, v2)</option>
            </select>
            {editing.data.direction === "client" ? (
              <input className="w-full border border-line rounded px-3 py-2 text-sm"
                     placeholder="agent-card URL (https://other/.well-known/agent-card.json)" required
                     value={editing.data.agent_card_url ?? ""}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, agent_card_url: e.target.value }})}/>
            ) : (
              <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="public URL" required
                     value={editing.data.public_url ?? ""}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, public_url: e.target.value }})}/>
            )}
            <div className="grid grid-cols-2 gap-2">
              <label className="text-sm">timeout_sec
                <input type="number" className="w-full border border-line rounded px-3 py-2 text-sm"
                       value={editing.data.timeout_sec}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, timeout_sec: Number(e.target.value) }})}/>
              </label>
              <label className="text-sm">max_turns
                <input type="number" className="w-full border border-line rounded px-3 py-2 text-sm"
                       value={editing.data.max_turns}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, max_turns: Number(e.target.value) }})}/>
              </label>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/pages/A2AEndpoints.tsx frontend/src/router.tsx
git commit -m "feat(frontend): A2AEndpoints CRUD page"
```

---

## Task 24: Tools page

**Files:** `frontend/src/pages/Tools.tsx`, wire into router.

- [ ] **Step 1: Write `frontend/src/pages/Tools.tsx`** (same pattern; fields: `name`, `kind`, optional `mcp_server_id` + `mcp_tool_name`, JSON `config`). Modal form fetches MCP servers list and shows their `available_tools` as a dropdown when `kind === "mcp_tool_ref"`.

```tsx
import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { ResourceTable } from "@/components/ResourceTable";

type Tool = {
  id: string; name: string; kind: "builtin_crewai" | "python_callable" | "mcp_tool_ref";
  mcp_server_id: string | null; mcp_tool_name: string | null; config: Record<string, unknown>;
};
type ToolIn = Omit<Tool, "id">;
type MCPServer = { id: string; name: string; available_tools: string[] };

const EMPTY: ToolIn = { name: "", kind: "builtin_crewai",
                        mcp_server_id: null, mcp_tool_name: null, config: {} };

export default function Tools() {
  const list = useList<Tool>("/api/tools", "tools");
  const mcps = useList<MCPServer>("/api/mcp_servers", "mcp_servers");
  const create = useCreate<Tool, ToolIn>("/api/tools", "tools");
  const update = useUpdate<Tool, ToolIn>("/api/tools", "tools");
  const del = useDelete("/api/tools", "tools");
  const [editing, setEditing] = useState<{ id: string | null; data: ToolIn } | null>(null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  const selectedMCP = mcps.data?.find(m => m.id === editing?.data.mcp_server_id);

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Tools</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add tool</button>
      </div>
      <ResourceTable<Tool>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "kind", header: "Kind" },
          { key: "mcp_tool_name", header: "MCP tool",
            render: (t) => t.kind === "mcp_tool_ref"
              ? `${mcps.data?.find(m => m.id === t.mcp_server_id)?.name ?? "?"} / ${t.mcp_tool_name}`
              : "—" },
        ]}
        onEdit={(t) => { const { id, ...rest } = t; setEditing({ id, data: rest }); }}
        onDelete={(t) => { if (confirm(`Delete ${t.name}?`)) del.mutate(t.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[480px] space-y-3">
            <h3 className="font-medium">Tool</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.kind}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, kind: e.target.value as Tool["kind"] }})}>
              <option value="builtin_crewai">builtin_crewai</option>
              <option value="python_callable">python_callable</option>
              <option value="mcp_tool_ref">mcp_tool_ref</option>
            </select>
            {editing.data.kind === "mcp_tool_ref" && (
              <>
                <select className="w-full border border-line rounded px-3 py-2 text-sm"
                        value={editing.data.mcp_server_id ?? ""}
                        onChange={(e) => setEditing({ ...editing, data: { ...editing.data, mcp_server_id: e.target.value || null, mcp_tool_name: null }})}>
                  <option value="">(select MCP server)</option>
                  {mcps.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
                </select>
                <select className="w-full border border-line rounded px-3 py-2 text-sm"
                        value={editing.data.mcp_tool_name ?? ""}
                        onChange={(e) => setEditing({ ...editing, data: { ...editing.data, mcp_tool_name: e.target.value || null }})}>
                  <option value="">(select tool)</option>
                  {selectedMCP?.available_tools.map(t => <option key={t} value={t}>{t}</option>)}
                </select>
              </>
            )}
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm font-mono"
                      placeholder='config JSON (e.g. {"timeout": 30})' rows={3}
                      value={JSON.stringify(editing.data.config)}
                      onChange={(e) => { try { setEditing({ ...editing, data: { ...editing.data, config: JSON.parse(e.target.value || "{}") }}); } catch { /* allow partial typing */ } }}/>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Wire, smoke-test, commit**

```bash
git add frontend/src/pages/Tools.tsx frontend/src/router.tsx
git commit -m "feat(frontend): Tools CRUD page"
```

---

## Task 25: Agents page with ability/model picker

**Files:** `frontend/src/pages/Agents.tsx`, `frontend/src/components/AbilityPicker.tsx`, `frontend/src/components/MultiSelect.tsx`.

- [ ] **Step 1: Write `frontend/src/components/MultiSelect.tsx`**

```tsx
type Option = { id: string; label: string };

export function MultiSelect({
  options, selected, onChange,
}: { options: Option[]; selected: string[]; onChange: (next: string[]) => void }) {
  function toggle(id: string) {
    onChange(selected.includes(id) ? selected.filter(x => x !== id) : [...selected, id]);
  }
  return (
    <div className="border border-line rounded p-2 max-h-40 overflow-auto">
      {options.length === 0 && <div className="text-sm text-muted px-2 py-1">(no options)</div>}
      {options.map(o => (
        <label key={o.id} className="flex items-center gap-2 px-2 py-1 hover:bg-canvas rounded text-sm cursor-pointer">
          <input type="checkbox" checked={selected.includes(o.id)} onChange={() => toggle(o.id)}/>
          {o.label}
        </label>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Write `frontend/src/components/AbilityPicker.tsx`**

```tsx
type Ability = { id: string; name: string; kind: string };
type Model = { id: string; name: string; supports: Record<string, boolean> };
export type AbilityRef = { ability_id: string; model_override_id: string | null };

export function AbilityPicker({
  abilities, models, value, onChange,
}: {
  abilities: Ability[]; models: Model[];
  value: AbilityRef[]; onChange: (next: AbilityRef[]) => void;
}) {
  function toggle(ability_id: string) {
    const exists = value.find(v => v.ability_id === ability_id);
    if (exists) onChange(value.filter(v => v.ability_id !== ability_id));
    else onChange([...value, { ability_id, model_override_id: null }]);
  }
  function setOverride(ability_id: string, model_override_id: string | null) {
    onChange(value.map(v => v.ability_id === ability_id ? { ...v, model_override_id } : v));
  }

  return (
    <div className="border border-line rounded p-2 space-y-1 max-h-60 overflow-auto">
      {abilities.map(a => {
        const ref = value.find(v => v.ability_id === a.id);
        const eligible = a.kind === "vision"
          ? models.filter(m => m.supports.vision)
          : a.kind === "listening" ? models.filter(m => m.supports.audio_in)
          : a.kind === "speaking"  ? models.filter(m => m.supports.audio_out)
          : models;
        return (
          <div key={a.id} className="flex items-center gap-2 text-sm">
            <input type="checkbox" checked={!!ref} onChange={() => toggle(a.id)} />
            <span className="w-24">{a.name}</span>
            <span className="text-muted text-xs w-20">{a.kind}</span>
            {ref && (
              <select className="flex-1 border border-line rounded px-2 py-1 text-xs"
                      value={ref.model_override_id ?? ""}
                      onChange={(e) => setOverride(a.id, e.target.value || null)}>
                <option value="">(use default)</option>
                {eligible.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            )}
          </div>
        );
      })}
    </div>
  );
}
```

- [ ] **Step 3: Write `frontend/src/pages/Agents.tsx`**

```tsx
import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { AbilityPicker, AbilityRef } from "@/components/AbilityPicker";
import { MultiSelect } from "@/components/MultiSelect";
import { ResourceTable } from "@/components/ResourceTable";

type Agent = {
  id: string; name: string; role: string; goal: string; backstory: string;
  primary_model_id: string; allow_delegation: boolean; memory_enabled: boolean;
  abilities: AbilityRef[]; tool_ids: string[]; mcp_server_ids: string[]; a2a_endpoint_ids: string[];
};
type AgentIn = Omit<Agent, "id">;

const EMPTY: AgentIn = {
  name: "", role: "", goal: "", backstory: "", primary_model_id: "",
  allow_delegation: false, memory_enabled: true,
  abilities: [], tool_ids: [], mcp_server_ids: [], a2a_endpoint_ids: [],
};

export default function Agents() {
  const list = useList<Agent>("/api/agents", "agents");
  const models = useList<{ id: string; name: string; supports: Record<string, boolean> }>("/api/models", "models");
  const abilities = useList<{ id: string; name: string; kind: string }>("/api/abilities", "abilities");
  const tools = useList<{ id: string; name: string }>("/api/tools", "tools");
  const mcps = useList<{ id: string; name: string }>("/api/mcp_servers", "mcp_servers");
  const a2as = useList<{ id: string; name: string }>("/api/a2a_endpoints", "a2a_endpoints");
  const create = useCreate<Agent, AgentIn>("/api/agents", "agents");
  const update = useUpdate<Agent, AgentIn>("/api/agents", "agents");
  const del = useDelete("/api/agents", "agents");
  const [editing, setEditing] = useState<{ id: string | null; data: AgentIn } | null>(null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Agents</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add agent</button>
      </div>
      <ResourceTable<Agent>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "role", header: "Role" },
          { key: "abilities", header: "Abilities",
            render: (a) => a.abilities.map(r => abilities.data?.find(x => x.id === r.ability_id)?.name).filter(Boolean).join(", ") },
          { key: "primary_model_id", header: "Primary model",
            render: (a) => models.data?.find(m => m.id === a.primary_model_id)?.name ?? "—" },
        ]}
        onEdit={(a) => { const { id, ...rest } = a; setEditing({ id, data: rest }); }}
        onDelete={(a) => { if (confirm(`Delete ${a.name}?`)) del.mutate(a.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center overflow-auto">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[720px] space-y-3 my-8">
            <h3 className="font-medium">Agent</h3>
            <div className="grid grid-cols-2 gap-2">
              <input className="border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                     value={editing.data.name}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
              <input className="border border-line rounded px-3 py-2 text-sm" placeholder="Role" required
                     value={editing.data.role}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, role: e.target.value }})}/>
            </div>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Goal" rows={2} required
                      value={editing.data.goal}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, goal: e.target.value }})}/>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Backstory" rows={2}
                      value={editing.data.backstory}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, backstory: e.target.value }})}/>
            <div>
              <div className="text-xs text-muted mb-1">Primary (orchestrating) model</div>
              <select className="w-full border border-line rounded px-3 py-2 text-sm" required
                      value={editing.data.primary_model_id}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, primary_model_id: e.target.value }})}>
                <option value="">(select)</option>
                {models.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            </div>
            <div>
              <div className="text-xs text-muted mb-1">Abilities (each can override its model)</div>
              <AbilityPicker
                abilities={abilities.data ?? []}
                models={models.data ?? []}
                value={editing.data.abilities}
                onChange={(next) => setEditing({ ...editing, data: { ...editing.data, abilities: next }})}
              />
            </div>
            <div className="grid grid-cols-3 gap-3">
              <div>
                <div className="text-xs text-muted mb-1">Tools</div>
                <MultiSelect options={(tools.data ?? []).map(t => ({ id: t.id, label: t.name }))}
                             selected={editing.data.tool_ids}
                             onChange={(next) => setEditing({ ...editing, data: { ...editing.data, tool_ids: next }})}/>
              </div>
              <div>
                <div className="text-xs text-muted mb-1">MCP Servers</div>
                <MultiSelect options={(mcps.data ?? []).map(m => ({ id: m.id, label: m.name }))}
                             selected={editing.data.mcp_server_ids}
                             onChange={(next) => setEditing({ ...editing, data: { ...editing.data, mcp_server_ids: next }})}/>
              </div>
              <div>
                <div className="text-xs text-muted mb-1">A2A endpoints</div>
                <MultiSelect options={(a2as.data ?? []).map(a => ({ id: a.id, label: a.name }))}
                             selected={editing.data.a2a_endpoint_ids}
                             onChange={(next) => setEditing({ ...editing, data: { ...editing.data, a2a_endpoint_ids: next }})}/>
              </div>
            </div>
            <div className="flex gap-4 text-sm">
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={editing.data.allow_delegation}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, allow_delegation: e.target.checked }})}/>
                allow_delegation
              </label>
              <label className="flex items-center gap-2">
                <input type="checkbox" checked={editing.data.memory_enabled}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, memory_enabled: e.target.checked }})}/>
                memory_enabled
              </label>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 4: Wire, smoke-test, commit**

```bash
git add frontend/src/pages/Agents.tsx frontend/src/components/AbilityPicker.tsx frontend/src/components/MultiSelect.tsx frontend/src/router.tsx
git commit -m "feat(frontend): Agents page with ability/model picker"
```

---

## Task 26: Tasks and Crews pages

**Files:** `frontend/src/pages/Tasks.tsx`, `frontend/src/pages/Crews.tsx`.

- [ ] **Step 1: Write `frontend/src/pages/Tasks.tsx`** — full form with embedded Schedule and Oversight blocks. Schema mirrors `TaskIn` from backend. Uses `MultiSelect` for `required_ability_ids` (filtered to abilities the chosen agent has) and `tool_override_ids`.

```tsx
import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { MultiSelect } from "@/components/MultiSelect";
import { ResourceTable } from "@/components/ResourceTable";

type Schedule = { kind: "manual"|"cron"|"interval"|"on_event"; cron_expr: string|null; interval_sec: number|null; event_name: string|null };
type Oversight = { mode: "HITL"|"HOTL"|"HOOTL"; checkpoint_label: string; rationale: string; auto_approve_after_sec: number|null };
type Task = {
  id: string; name: string; description: string; expected_output: string; agent_id: string;
  required_ability_ids: string[]; tool_override_ids: string[]; context_task_ids: string[];
  async_execution: boolean; schedule: Schedule; oversight: Oversight;
};
type TaskIn = Omit<Task, "id">;

const EMPTY: TaskIn = {
  name: "", description: "", expected_output: "", agent_id: "",
  required_ability_ids: [], tool_override_ids: [], context_task_ids: [],
  async_execution: false,
  schedule: { kind: "manual", cron_expr: null, interval_sec: null, event_name: null },
  oversight: { mode: "HOOTL", checkpoint_label: "", rationale: "", auto_approve_after_sec: null },
};

type Agent = { id: string; name: string; abilities: { ability_id: string }[] };
type Ability = { id: string; name: string };
type Tool = { id: string; name: string };

export default function Tasks() {
  const list = useList<Task>("/api/tasks", "tasks");
  const agents = useList<Agent>("/api/agents", "agents");
  const abilities = useList<Ability>("/api/abilities", "abilities");
  const tools = useList<Tool>("/api/tools", "tools");
  const create = useCreate<Task, TaskIn>("/api/tasks", "tasks");
  const update = useUpdate<Task, TaskIn>("/api/tasks", "tasks");
  const del = useDelete("/api/tasks", "tasks");
  const [editing, setEditing] = useState<{ id: string | null; data: TaskIn } | null>(null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  const agent = agents.data?.find(a => a.id === editing?.data.agent_id);
  const eligibleAbilities = (abilities.data ?? []).filter(
    a => agent?.abilities.some(r => r.ability_id === a.id)
  );

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Tasks</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add task</button>
      </div>
      <ResourceTable<Task>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "agent_id", header: "Agent",
            render: (t) => agents.data?.find(a => a.id === t.agent_id)?.name ?? "?" },
          { key: "schedule", header: "Schedule", render: (t) => `${t.schedule.kind}${t.schedule.cron_expr ? `: ${t.schedule.cron_expr}` : ""}` },
          { key: "oversight", header: "Oversight",
            render: (t) => <span className={`px-2 py-0.5 rounded text-xs bg-${t.oversight.mode.toLowerCase()}-bg text-${t.oversight.mode.toLowerCase()}-fg`}>{t.oversight.mode}</span> },
        ]}
        onEdit={(t) => { const { id, ...rest } = t; setEditing({ id, data: rest }); }}
        onDelete={(t) => { if (confirm(`Delete ${t.name}?`)) del.mutate(t.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center overflow-auto">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[720px] space-y-3 my-8">
            <h3 className="font-medium">Task</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Description" rows={3} required
                      value={editing.data.description}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, description: e.target.value }})}/>
            <textarea className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Expected output" rows={2}
                      value={editing.data.expected_output}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, expected_output: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" required
                    value={editing.data.agent_id}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, agent_id: e.target.value, required_ability_ids: [] }})}>
              <option value="">(select agent)</option>
              {agents.data?.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <div className="text-xs text-muted mb-1">Required abilities (subset of agent's)</div>
                <MultiSelect
                  options={eligibleAbilities.map(a => ({ id: a.id, label: a.name }))}
                  selected={editing.data.required_ability_ids}
                  onChange={(next) => setEditing({ ...editing, data: { ...editing.data, required_ability_ids: next }})}
                />
              </div>
              <div>
                <div className="text-xs text-muted mb-1">Tools override (optional)</div>
                <MultiSelect
                  options={(tools.data ?? []).map(t => ({ id: t.id, label: t.name }))}
                  selected={editing.data.tool_override_ids}
                  onChange={(next) => setEditing({ ...editing, data: { ...editing.data, tool_override_ids: next }})}
                />
              </div>
            </div>
            <fieldset className="border border-line rounded p-3 space-y-2">
              <legend className="text-xs text-muted px-1">Schedule</legend>
              <select className="w-full border border-line rounded px-2 py-1 text-sm"
                      value={editing.data.schedule.kind}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, kind: e.target.value as Schedule["kind"] }}})}>
                <option value="manual">manual</option>
                <option value="cron">cron</option>
                <option value="interval">interval</option>
                <option value="on_event">on_event</option>
              </select>
              {editing.data.schedule.kind === "cron" && (
                <input className="w-full border border-line rounded px-2 py-1 text-sm font-mono" placeholder="0 9 * * 1"
                       value={editing.data.schedule.cron_expr ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, cron_expr: e.target.value }}})}/>
              )}
              {editing.data.schedule.kind === "interval" && (
                <input type="number" className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="interval seconds"
                       value={editing.data.schedule.interval_sec ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, interval_sec: Number(e.target.value) }}})}/>
              )}
              {editing.data.schedule.kind === "on_event" && (
                <input className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="event name"
                       value={editing.data.schedule.event_name ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, schedule: { ...editing.data.schedule, event_name: e.target.value }}})}/>
              )}
            </fieldset>
            <fieldset className="border border-line rounded p-3 space-y-2">
              <legend className="text-xs text-muted px-1">Oversight</legend>
              <select className="w-full border border-line rounded px-2 py-1 text-sm"
                      value={editing.data.oversight.mode}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, mode: e.target.value as Oversight["mode"] }}})}>
                <option value="HOOTL">HOOTL (no gate)</option>
                <option value="HOTL">HOTL (post-run review)</option>
                <option value="HITL">HITL (pause for approval)</option>
              </select>
              <input className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="Checkpoint label (e.g. before publish)"
                     value={editing.data.oversight.checkpoint_label}
                     onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, checkpoint_label: e.target.value }}})}/>
              <textarea className="w-full border border-line rounded px-2 py-1 text-sm" rows={2} placeholder="Rationale"
                        value={editing.data.oversight.rationale}
                        onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, rationale: e.target.value }}})}/>
              {editing.data.oversight.mode === "HOTL" && (
                <input type="number" className="w-full border border-line rounded px-2 py-1 text-sm" placeholder="auto_approve_after_sec"
                       value={editing.data.oversight.auto_approve_after_sec ?? ""}
                       onChange={(e) => setEditing({ ...editing, data: { ...editing.data, oversight: { ...editing.data.oversight, auto_approve_after_sec: Number(e.target.value) }}})}/>
              )}
            </fieldset>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Write `frontend/src/pages/Crews.tsx`** — form with `name`, `process` (sequential|hierarchical), `manager_model_id` (only if hierarchical), `MultiSelect` of agents, drag-orderable task list (or simple comma-separated list for v1).

```tsx
import { useState } from "react";

import { useCreate, useDelete, useList, useUpdate } from "@/api/useResource";
import { MultiSelect } from "@/components/MultiSelect";
import { ResourceTable } from "@/components/ResourceTable";

type Crew = {
  id: string; name: string; process: "sequential" | "hierarchical";
  manager_model_id: string | null; agent_ids: string[]; task_order: string[]; memory_config: Record<string, unknown>;
};
type CrewIn = Omit<Crew, "id">;

const EMPTY: CrewIn = {
  name: "", process: "sequential", manager_model_id: null,
  agent_ids: [], task_order: [], memory_config: {},
};

export default function Crews() {
  const list = useList<Crew>("/api/crews", "crews");
  const agents = useList<{ id: string; name: string }>("/api/agents", "agents");
  const tasks = useList<{ id: string; name: string }>("/api/tasks", "tasks");
  const models = useList<{ id: string; name: string }>("/api/models", "models");
  const create = useCreate<Crew, CrewIn>("/api/crews", "crews");
  const update = useUpdate<Crew, CrewIn>("/api/crews", "crews");
  const del = useDelete("/api/crews", "crews");
  const [editing, setEditing] = useState<{ id: string | null; data: CrewIn } | null>(null);

  async function save() {
    if (!editing) return;
    if (editing.id) await update.mutateAsync({ id: editing.id, payload: editing.data });
    else await create.mutateAsync(editing.data);
    setEditing(null);
  }

  function moveTask(idx: number, dir: -1 | 1) {
    if (!editing) return;
    const next = [...editing.data.task_order];
    const j = idx + dir;
    if (j < 0 || j >= next.length) return;
    [next[idx], next[j]] = [next[j], next[idx]];
    setEditing({ ...editing, data: { ...editing.data, task_order: next } });
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center">
        <h2 className="text-xl font-medium">Crews</h2>
        <button onClick={() => setEditing({ id: null, data: { ...EMPTY } })}
                className="bg-ink text-white text-sm px-3 py-1 rounded">+ Add crew</button>
      </div>
      <ResourceTable<Crew>
        rows={list.data ?? []}
        columns={[
          { key: "name", header: "Name" },
          { key: "process", header: "Process" },
          { key: "agent_ids", header: "Agents", render: (c) => `${c.agent_ids.length} agent(s)` },
          { key: "task_order", header: "Tasks", render: (c) => `${c.task_order.length} task(s)` },
        ]}
        onEdit={(c) => { const { id, ...rest } = c; setEditing({ id, data: rest }); }}
        onDelete={(c) => { if (confirm(`Delete ${c.name}?`)) del.mutate(c.id); }}
      />
      {editing && (
        <div className="fixed inset-0 bg-black/30 flex items-center justify-center overflow-auto">
          <form onSubmit={(e) => { e.preventDefault(); save(); }}
                className="bg-white p-6 rounded-xl border border-line w-[600px] space-y-3 my-8">
            <h3 className="font-medium">Crew</h3>
            <input className="w-full border border-line rounded px-3 py-2 text-sm" placeholder="Name" required
                   value={editing.data.name}
                   onChange={(e) => setEditing({ ...editing, data: { ...editing.data, name: e.target.value }})}/>
            <select className="w-full border border-line rounded px-3 py-2 text-sm" value={editing.data.process}
                    onChange={(e) => setEditing({ ...editing, data: { ...editing.data, process: e.target.value as "sequential" | "hierarchical" }})}>
              <option value="sequential">sequential</option>
              <option value="hierarchical">hierarchical</option>
            </select>
            {editing.data.process === "hierarchical" && (
              <select className="w-full border border-line rounded px-3 py-2 text-sm" required
                      value={editing.data.manager_model_id ?? ""}
                      onChange={(e) => setEditing({ ...editing, data: { ...editing.data, manager_model_id: e.target.value || null }})}>
                <option value="">(select manager model)</option>
                {models.data?.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}
              </select>
            )}
            <div>
              <div className="text-xs text-muted mb-1">Agents</div>
              <MultiSelect options={(agents.data ?? []).map(a => ({ id: a.id, label: a.name }))}
                           selected={editing.data.agent_ids}
                           onChange={(next) => setEditing({ ...editing, data: { ...editing.data, agent_ids: next }})}/>
            </div>
            <div>
              <div className="text-xs text-muted mb-1">Tasks (in order)</div>
              <div className="border border-line rounded p-2 space-y-1 max-h-40 overflow-auto">
                {editing.data.task_order.map((tid, i) => {
                  const t = tasks.data?.find(x => x.id === tid);
                  return (
                    <div key={tid} className="flex items-center gap-2 text-sm">
                      <span className="flex-1">{t?.name ?? tid}</span>
                      <button type="button" onClick={() => moveTask(i, -1)} className="text-muted">↑</button>
                      <button type="button" onClick={() => moveTask(i, +1)} className="text-muted">↓</button>
                      <button type="button" onClick={() => setEditing({ ...editing, data: { ...editing.data, task_order: editing.data.task_order.filter(x => x !== tid) }})}
                              className="text-hitl-fg">×</button>
                    </div>
                  );
                })}
              </div>
              <select className="w-full border border-line rounded px-2 py-1 text-sm mt-1"
                      value=""
                      onChange={(e) => { if (e.target.value) setEditing({ ...editing, data: { ...editing.data, task_order: [...editing.data.task_order, e.target.value] }}); }}>
                <option value="">+ Add task…</option>
                {tasks.data?.filter(t => !editing.data.task_order.includes(t.id))
                  .map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditing(null)} className="text-muted text-sm">Cancel</button>
              <button type="submit" className="bg-ink text-white text-sm px-3 py-1 rounded">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 3: Wire both into router, smoke-test, commit**

```bash
git add frontend/src/pages/Tasks.tsx frontend/src/pages/Crews.tsx frontend/src/router.tsx
git commit -m "feat(frontend): Tasks and Crews pages with schedule/oversight/order editing"
```

---

**End of Phase 4.** All catalog pages CRUD live end-to-end against the encrypted vault. The next phase makes the runtime actually execute these definitions.

---

# Phase 5 — Runtime (CrewAI builders + executor)

## Task 27: LLM factory

**Files:** `backend/app/runtime/llm_factory.py`, `backend/tests/test_llm_factory.py`.

- [ ] **Step 1: Write the failing test `backend/tests/test_llm_factory.py`**

```python
from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


def test_openai_model_emits_kwargs():
    row = Model(name="GPT-4o", provider="openai", model_id="gpt-4o",
                base_url=None, api_key_ref=None, supports={}, pricing_hint=None)
    kwargs = build_llm_kwargs(row, api_key="sk-test")
    assert kwargs["model"] == "gpt-4o"
    assert kwargs["api_key"] == "sk-test"


def test_ollama_model_includes_base_url():
    row = Model(name="Llama3 local", provider="ollama", model_id="llama3:8b",
                base_url="http://localhost:11434", api_key_ref=None,
                supports={}, pricing_hint=None)
    kwargs = build_llm_kwargs(row, api_key=None)
    assert kwargs["model"] == "ollama/llama3:8b"
    assert kwargs["base_url"] == "http://localhost:11434"
```

- [ ] **Step 2: Write `backend/app/runtime/llm_factory.py`**

```python
from __future__ import annotations

from app.db.models.model import Model


_PROVIDER_PREFIX = {
    "openai": "",            # litellm understands "gpt-4o" directly
    "anthropic": "anthropic/",
    "google": "gemini/",
    "ollama": "ollama/",
    "groq": "groq/",
    "local": "",
    "custom": "",
}


def build_llm_kwargs(row: Model, api_key: str | None) -> dict:
    """Build kwargs for crewai's LLM (which delegates to litellm)."""
    prefix = _PROVIDER_PREFIX.get(row.provider, "")
    model_str = f"{prefix}{row.model_id}"
    kwargs: dict = {"model": model_str}
    if api_key:
        kwargs["api_key"] = api_key
    if row.base_url:
        kwargs["base_url"] = row.base_url
    return kwargs


def build_llm(row: Model, api_key: str | None):
    """Return an actual crewai.LLM instance."""
    from crewai import LLM
    return LLM(**build_llm_kwargs(row, api_key))
```

- [ ] **Step 3: Run, commit**

```bash
cd backend && uv run pytest tests/test_llm_factory.py -v
# Expected: PASS
git add backend/app/runtime/llm_factory.py backend/tests/test_llm_factory.py
git commit -m "feat(runtime): LLM factory mapping Model rows to litellm kwargs"
```

---

## Task 28: Ability tools

**Files:** `backend/app/runtime/ability_tools/__init__.py`, `vision.py`, `audio.py`, `tts.py`, `access.py`.

- [ ] **Step 1: Write `backend/app/runtime/ability_tools/__init__.py`**

```python
from __future__ import annotations

from crewai.tools import BaseTool

from app.db.models.ability import Ability
from app.db.models.model import Model
from app.runtime.ability_tools.access import AccessFetchTool
from app.runtime.ability_tools.audio import AudioTranscribeTool
from app.runtime.ability_tools.tts import TTSGenerateTool
from app.runtime.ability_tools.vision import VisionAnalyzeTool


def ability_tool_for(ability: Ability, model: Model, api_key: str | None) -> BaseTool | None:
    kind = ability.kind
    if kind == "vision":     return VisionAnalyzeTool(model=model, api_key=api_key)
    if kind == "listening":  return AudioTranscribeTool(model=model, api_key=api_key)
    if kind == "speaking":   return TTSGenerateTool(model=model, api_key=api_key)
    if kind == "access":     return AccessFetchTool()
    # thinking/writing become the agent's primary llm; memorising uses CrewAI memory.
    return None
```

- [ ] **Step 2: Write `backend/app/runtime/ability_tools/vision.py`**

```python
from __future__ import annotations

import base64
from pathlib import Path

import litellm
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


class _Args(BaseModel):
    image_path: str = Field(description="Local path or URL to the image")
    prompt: str = Field(description="What to analyze in the image")


class VisionAnalyzeTool(BaseTool):
    name: str = "vision_analyze"
    description: str = "Analyze an image with a vision-capable model. Args: image_path, prompt."
    args_schema: type[BaseModel] = _Args

    def __init__(self, model: Model, api_key: str | None):
        super().__init__()
        self._kwargs = build_llm_kwargs(model, api_key)

    def _run(self, image_path: str, prompt: str) -> str:
        if image_path.startswith(("http://", "https://")):
            image_url = image_path
        else:
            data = Path(image_path).read_bytes()
            image_url = f"data:image/png;base64,{base64.b64encode(data).decode()}"
        response = litellm.completion(
            **self._kwargs,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": image_url}},
            ]}],
        )
        return response.choices[0].message.content or ""
```

- [ ] **Step 3: Write `backend/app/runtime/ability_tools/audio.py`**

```python
from __future__ import annotations

from pathlib import Path

import litellm
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


class _Args(BaseModel):
    audio_path: str = Field(description="Local path to the audio file")


class AudioTranscribeTool(BaseTool):
    name: str = "audio_transcribe"
    description: str = "Transcribe an audio file to text."
    args_schema: type[BaseModel] = _Args

    def __init__(self, model: Model, api_key: str | None):
        super().__init__()
        self._kwargs = build_llm_kwargs(model, api_key)

    def _run(self, audio_path: str) -> str:
        with Path(audio_path).open("rb") as fh:
            result = litellm.transcription(file=fh, **self._kwargs)
        return result["text"] if isinstance(result, dict) else result.text
```

- [ ] **Step 4: Write `backend/app/runtime/ability_tools/tts.py`**

```python
from __future__ import annotations

import uuid
from pathlib import Path

import litellm
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

from app.db.models.model import Model
from app.runtime.llm_factory import build_llm_kwargs


class _Args(BaseModel):
    text: str = Field(description="Text to speak")
    voice: str = Field(default="alloy", description="Voice id")


class TTSGenerateTool(BaseTool):
    name: str = "tts_generate"
    description: str = "Generate spoken audio from text. Returns path to .mp3 file."
    args_schema: type[BaseModel] = _Args

    def __init__(self, model: Model, api_key: str | None):
        super().__init__()
        self._kwargs = build_llm_kwargs(model, api_key)

    def _run(self, text: str, voice: str = "alloy") -> str:
        out = Path("data/tts") / f"{uuid.uuid4().hex}.mp3"
        out.parent.mkdir(parents=True, exist_ok=True)
        response = litellm.speech(input=text, voice=voice, **self._kwargs)
        response.stream_to_file(str(out))
        return str(out)
```

- [ ] **Step 5: Write `backend/app/runtime/ability_tools/access.py`**

```python
from __future__ import annotations

import httpx
from crewai.tools import BaseTool
from pydantic import BaseModel, Field


class _Args(BaseModel):
    url: str = Field(description="URL to fetch")


class AccessFetchTool(BaseTool):
    name: str = "access_fetch"
    description: str = "GET an HTTP URL and return its body text (first 50 KB)."
    args_schema: type[BaseModel] = _Args

    def _run(self, url: str) -> str:
        with httpx.Client(timeout=30, follow_redirects=True) as client:
            r = client.get(url)
            r.raise_for_status()
            return r.text[:50_000]
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/runtime/ability_tools/
git commit -m "feat(runtime): ability tools (vision, audio, tts, access)"
```

---

## Task 29: Agent builder (DB row → crewai.Agent)

**Files:** `backend/app/runtime/agent_builder.py`, `backend/tests/test_agent_builder.py`.

- [ ] **Step 1: Write `backend/app/runtime/agent_builder.py`**

```python
from __future__ import annotations

from crewai import Agent as CrewAgent

from app.db.models.agent import Agent
from app.db.models.ability import Ability
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.db.models.a2a_endpoint import A2AEndpoint
from app.runtime.ability_tools import ability_tool_for
from app.runtime.llm_factory import build_llm
from app.runtime.mcp_loader import build_server_params
from app.secrets_box import SecretsBox


def _resolve_secret(secrets: SecretsBox, secrets_table, ref: str | None) -> str | None:
    if not ref: return None
    row = secrets_table.get(ref)
    return secrets.decrypt(row.encrypted_value) if row else None


def build_crewai_agent(
    *,
    agent_row: Agent,
    models: dict[str, Model],
    abilities: dict[str, Ability],
    mcps: dict[str, MCPServer],
    a2as: dict[str, A2AEndpoint],
    secrets_table: dict,
    secrets_box: SecretsBox,
) -> tuple[CrewAgent, list]:
    """Build a CrewAI Agent and the list of MCP adapters that must be open during the run."""

    # 1. Pick the orchestrating model (Thinking, falling back to Writing)
    thinking = next((r for r in agent_row.abilities
                     if abilities[r.ability_id].kind in ("thinking", "writing")), None)
    if thinking is None:
        raise ValueError(f"Agent {agent_row.name} must have a 'thinking' or 'writing' ability")
    main_model_id = thinking.model_override_id or abilities[thinking.ability_id].default_model_id or agent_row.primary_model_id
    main_model = models[main_model_id]
    main_llm = build_llm(main_model, _resolve_secret(secrets_box, secrets_table, main_model.api_key_ref))

    # 2. Build ability tools (vision/audio/tts/access). Thinking/writing/memorising are handled elsewhere.
    tools = []
    for ref in agent_row.abilities:
        a = abilities[ref.ability_id]
        if a.kind in ("thinking", "writing", "memorising"):
            continue
        m_id = ref.model_override_id or a.default_model_id or agent_row.primary_model_id
        m = models[m_id]
        api_key = _resolve_secret(secrets_box, secrets_table, m.api_key_ref)
        tool = ability_tool_for(a, m, api_key)
        if tool: tools.append(tool)

    # 3. MCP adapters
    from crewai_tools import MCPServerAdapter
    mcp_adapter = None
    mcp_tools: list = []
    server_params = [build_server_params(mcps[r.mcp_server_id]) for r in agent_row.mcps]
    if server_params:
        mcp_adapter = MCPServerAdapter(server_params, connect_timeout=30)
        mcp_adapter.start()
        mcp_tools = list(mcp_adapter.tools)

    # 4. A2A client configs
    from crewai.a2a import A2AClientConfig
    a2a_configs = []
    for r in agent_row.a2as:
        ep = a2as[r.a2a_endpoint_id]
        if ep.direction == "client":
            a2a_configs.append(A2AClientConfig(
                endpoint=ep.agent_card_url,
                timeout=ep.timeout_sec,
                max_turns=ep.max_turns,
            ))

    crew_agent = CrewAgent(
        role=agent_row.role,
        goal=agent_row.goal,
        backstory=agent_row.backstory,
        llm=main_llm,
        tools=[*tools, *mcp_tools],
        a2a=a2a_configs or None,
        memory=agent_row.memory_enabled,
        allow_delegation=agent_row.allow_delegation,
        verbose=True,
    )
    return crew_agent, [mcp_adapter] if mcp_adapter else []
```

- [ ] **Step 2: Write `backend/tests/test_agent_builder.py`** (integration test, no live API call — mock litellm).

```python
from unittest.mock import patch

from app.db.models.agent import Agent, AgentAbility
from app.db.models.ability import Ability
from app.db.models.model import Model
from app.runtime.agent_builder import build_crewai_agent
from app.secrets_box import SecretsBox


def test_builds_agent_with_thinking_ability():
    model = Model(id="m1", name="Claude", provider="anthropic", model_id="claude-sonnet-4-6",
                  base_url=None, api_key_ref=None, supports={}, pricing_hint=None)
    ability = Ability(id="a1", name="Thinking", kind="thinking", description="",
                      default_model_id="m1", required_supports={})
    agent_row = Agent(id="ag1", name="X", role="r", goal="g", backstory="",
                      primary_model_id="m1", allow_delegation=False, memory_enabled=False)
    agent_row.abilities = [AgentAbility(agent_id="ag1", ability_id="a1", model_override_id=None)]
    agent_row.tools = []; agent_row.mcps = []; agent_row.a2as = []

    box = SecretsBox(b"\x00" * 32)
    with patch("app.runtime.llm_factory.LLM", autospec=True) as mock_llm:
        crew_agent, adapters = build_crewai_agent(
            agent_row=agent_row, models={"m1": model}, abilities={"a1": ability},
            mcps={}, a2as={}, secrets_table={}, secrets_box=box,
        )
    assert crew_agent.role == "r"
    assert adapters == []
```

- [ ] **Step 3: Run, commit**

```bash
cd backend && uv run pytest tests/test_agent_builder.py -v
# Expected: PASS
git add backend/app/runtime/agent_builder.py backend/tests/test_agent_builder.py
git commit -m "feat(runtime): agent builder (DB row → crewai.Agent)"
```

---

## Task 30: Event bridge + in-process WebSocket bus

**Files:** `backend/app/ws_bus.py`, `backend/app/runtime/event_bridge.py`, `backend/app/api/routers/ws.py`, modify `backend/app/main.py`.

- [ ] **Step 1: Write `backend/app/ws_bus.py`**

```python
from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any


class EventBus:
    """Tiny in-process pub/sub. Subscribers receive everything published to a run_id channel."""

    def __init__(self) -> None:
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=1000)
        self._subs[run_id].add(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue) -> None:
        self._subs[run_id].discard(q)
        if not self._subs[run_id]:
            self._subs.pop(run_id, None)

    async def publish(self, run_id: str, payload: dict[str, Any]) -> None:
        for q in list(self._subs.get(run_id, ())):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass  # drop on slow consumer
```

- [ ] **Step 2: Write `backend/app/runtime/event_bridge.py`**

```python
from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from sqlalchemy.orm import sessionmaker

from app.db.models.run import RunEvent
from app.ws_bus import EventBus


class EventRecorder:
    """Persists events to DB and forwards them to the live WS bus."""

    def __init__(self, run_id: str, bus: EventBus, session_factory: sessionmaker, loop: asyncio.AbstractEventLoop):
        self._run_id = run_id
        self._bus = bus
        self._sessions = session_factory
        self._loop = loop

    def emit(self, kind: str, payload: dict[str, Any]) -> None:
        with self._sessions() as s:
            s.add(RunEvent(run_id=self._run_id, kind=kind, payload=payload, ts=datetime.utcnow()))
            s.commit()
        msg = {"run_id": self._run_id, "kind": kind, "payload": payload}
        asyncio.run_coroutine_threadsafe(self._bus.publish(self._run_id, msg), self._loop)


def attach_crewai_listeners(recorder: EventRecorder) -> None:
    """Subscribe to CrewAI's event system and forward to recorder.

    CrewAI exposes events via crewai.event_listeners.event_listener; we attach
    handlers for the agent/task/tool lifecycle. Note: exact event class names
    are pinned to the CrewAI version in pyproject.toml; bumping the dep should
    re-verify this binding.
    """
    # NOTE: crewai 1.14.4 moved events to crewai.events.* (was crewai.utilities.events in 0.95)
    from crewai.events.event_bus import crewai_event_bus
    from crewai.events.types.agent_events import (
        AgentExecutionStartedEvent, AgentExecutionCompletedEvent,
    )
    from crewai.events.types.tool_usage_events import (
        ToolUsageStartedEvent, ToolUsageFinishedEvent,
    )
    from crewai.events.types.task_events import TaskStartedEvent, TaskCompletedEvent

    @crewai_event_bus.on(AgentExecutionStartedEvent)
    def _on_agent_start(_src, event):  # noqa: ANN001
        recorder.emit("agent.started", {"agent": event.agent.role if event.agent else None})

    @crewai_event_bus.on(AgentExecutionCompletedEvent)
    def _on_agent_done(_src, event):
        recorder.emit("agent.completed", {"agent": event.agent.role if event.agent else None})

    @crewai_event_bus.on(ToolUsageStartedEvent)
    def _on_tool_start(_src, event):
        recorder.emit("agent.tool_call", {"tool": event.tool_name, "args": getattr(event, "tool_args", {})})

    @crewai_event_bus.on(ToolUsageFinishedEvent)
    def _on_tool_done(_src, event):
        recorder.emit("agent.tool_result",
                      {"tool": event.tool_name, "output_excerpt": str(getattr(event, "output", ""))[:500]})

    @crewai_event_bus.on(TaskStartedEvent)
    def _on_task_start(_src, event):
        recorder.emit("task.started", {"task_id": getattr(event.task, "id", None)})

    @crewai_event_bus.on(TaskCompletedEvent)
    def _on_task_done(_src, event):
        recorder.emit("task.done",
                      {"task_id": getattr(event.task, "id", None),
                       "output": str(getattr(event, "output", ""))[:2000]})
```

- [ ] **Step 3: Write `backend/app/api/routers/ws.py`**

```python
from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.ws_bus import EventBus


def build_ws_router(bus: EventBus) -> APIRouter:
    router = APIRouter()

    @router.websocket("/ws/events")
    async def events(ws: WebSocket, run_id: str) -> None:
        await ws.accept()
        q = bus.subscribe(run_id)
        try:
            while True:
                msg = await q.get()
                await ws.send_json(msg)
        except WebSocketDisconnect:
            pass
        finally:
            bus.unsubscribe(run_id, q)

    return router
```

- [ ] **Step 4: Wire `EventBus` into `AppState`** in `backend/app/api/deps.py`:

```python
# add to AppState class
bus: "EventBus" = field(default_factory=lambda: __import__("app.ws_bus", fromlist=["EventBus"]).EventBus())
```

And register the WS router in `main.py`:

```python
from app.api.routers.ws import build_ws_router
app.include_router(build_ws_router(state.bus))
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/ws_bus.py backend/app/runtime/event_bridge.py backend/app/api/routers/ws.py backend/app/api/deps.py backend/app/main.py
git commit -m "feat(runtime): event bus + CrewAI event bridge + /ws/events"
```

---

## Task 31: Runner + kickoff endpoints

**Files:** `backend/app/runtime/runner.py`, `backend/app/api/routers/runs.py`, modify `main.py`.

- [ ] **Step 1: Write `backend/app/runtime/runner.py`**

```python
from __future__ import annotations

import asyncio
import traceback
from datetime import datetime

from crewai import Crew as CrewAICrew, Task as CrewAITask
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.a2a_endpoint import A2AEndpoint
from app.db.models.ability import Ability
from app.db.models.agent import Agent
from app.db.models.crew import Crew, CrewAgent
from app.db.models.mcp_server import MCPServer
from app.db.models.model import Model
from app.db.models.run import Run
from app.db.models.secret import Secret
from app.db.models.task import Task
from app.runtime.agent_builder import build_crewai_agent
from app.runtime.event_bridge import EventRecorder, attach_crewai_listeners
from app.runtime.oversight import oversight_callback_for
from app.secrets_box import SecretsBox
from app.ws_bus import EventBus


async def kickoff_crew(
    *, crew_id: str, inputs: dict, trigger: str,
    sessions: sessionmaker, bus: EventBus, secrets_box: SecretsBox,
) -> str:
    """Build the crew, start a Run, run it on a worker thread, return the run id."""
    loop = asyncio.get_running_loop()
    with sessions() as s:
        crew_row = s.get(Crew, crew_id)
        if not crew_row:
            raise ValueError(f"Crew {crew_id} not found")
        run = Run(crew_id=crew_id, trigger=trigger, status="running", inputs=inputs,
                  started_at=datetime.utcnow())
        s.add(run); s.commit(); s.refresh(run)
        run_id = run.id

    recorder = EventRecorder(run_id=run_id, bus=bus, session_factory=sessions, loop=loop)
    attach_crewai_listeners(recorder)

    def _execute():
        adapters_to_close: list = []
        try:
            with sessions() as s:
                crew_row = s.get(Crew, crew_id)
                agent_ids = [r.agent_id for r in s.execute(
                    select(CrewAgent).where(CrewAgent.crew_id == crew_id)
                ).scalars()]
                task_rows = [s.get(Task, tid) for tid in crew_row.task_order]
                agent_rows = [s.get(Agent, aid) for aid in agent_ids]
                models = {m.id: m for m in s.execute(select(Model)).scalars()}
                abilities = {a.id: a for a in s.execute(select(Ability)).scalars()}
                mcps = {m.id: m for m in s.execute(select(MCPServer)).scalars()}
                a2as = {e.id: e for e in s.execute(select(A2AEndpoint)).scalars()}
                secrets_table = {sec.id: sec for sec in s.execute(select(Secret)).scalars()}

            crew_agents = []
            agent_by_id: dict[str, object] = {}
            for ag in agent_rows:
                crew_agent, adapters = build_crewai_agent(
                    agent_row=ag, models=models, abilities=abilities,
                    mcps=mcps, a2as=a2as, secrets_table=secrets_table, secrets_box=secrets_box,
                )
                crew_agents.append(crew_agent)
                agent_by_id[ag.id] = crew_agent
                adapters_to_close.extend(adapters)

            crew_tasks = []
            for t in task_rows:
                cb = oversight_callback_for(t, run_id, recorder, sessions)
                kw: dict = {
                    "description": t.description, "expected_output": t.expected_output,
                    "agent": agent_by_id[t.agent_id], "callback": cb,
                }
                if t.oversight_mode == "HITL":
                    kw["human_input"] = True
                crew_tasks.append(CrewAITask(**kw))

            crew = CrewAICrew(agents=crew_agents, tasks=crew_tasks,
                              process=crew_row.process, verbose=True)
            output = crew.kickoff(inputs=inputs)
            with sessions() as s:
                r = s.get(Run, run_id); r.status = "done"
                r.outputs = {"output": str(output)}
                r.finished_at = datetime.utcnow(); s.commit()
            recorder.emit("run.completed", {})
        except Exception as e:
            tb = traceback.format_exc()
            with sessions() as s:
                r = s.get(Run, run_id); r.status = "failed"
                r.error = tb; r.finished_at = datetime.utcnow(); s.commit()
            recorder.emit("run.failed", {"error": str(e)})
        finally:
            for adapter in adapters_to_close:
                try: adapter.stop()
                except Exception: pass

    loop.run_in_executor(None, _execute)
    return run_id
```

- [ ] **Step 2: Write `backend/app/api/routers/runs.py`**

```python
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.api.deps import AppState
from app.runtime.runner import kickoff_crew


class KickoffIn(BaseModel):
    inputs: dict = {}


def build_runs_router(state: AppState) -> APIRouter:
    router = APIRouter(prefix="/api", tags=["runs"])

    @router.post("/crews/{crew_id}/kickoff")
    async def kickoff(crew_id: str, payload: KickoffIn) -> dict:
        if not state.sessions or not state.secrets:
            raise HTTPException(status_code=423, detail="Vault locked")
        run_id = await kickoff_crew(
            crew_id=crew_id, inputs=payload.inputs, trigger="manual",
            sessions=state.sessions, bus=state.bus, secrets_box=state.secrets,
        )
        return {"run_id": run_id}

    return router
```

- [ ] **Step 3: Wire into `main.py` and commit**

```bash
git add backend/app/runtime/runner.py backend/app/api/routers/runs.py backend/app/main.py
git commit -m "feat(runtime): runner + crew kickoff endpoint"
```

---

## Task 32: Oversight callback (HITL pause + HOTL queue)

**Files:** `backend/app/runtime/oversight.py`, `backend/app/api/routers/oversight.py`.

- [ ] **Step 1: Write `backend/app/runtime/oversight.py`**

```python
from __future__ import annotations

import asyncio
import threading
import time
from typing import Callable

from sqlalchemy.orm import sessionmaker

from app.db.models.oversight_item import OversightItem
from app.db.models.task import Task
from app.runtime.event_bridge import EventRecorder

# in-memory map of pending HITL items → Event objects that block the worker thread
_pending: dict[str, "_Pending"] = {}
_lock = threading.Lock()


class _Pending:
    def __init__(self) -> None:
        self.event = threading.Event()
        self.decision: str | None = None    # approved | rejected
        self.revised_output: str | None = None


def oversight_callback_for(task_row: Task, run_id: str, recorder: EventRecorder, sessions: sessionmaker) -> Callable:
    mode = task_row.oversight_mode
    task_id = task_row.id

    def _callback(output) -> str:
        text = str(output)
        if mode == "HOOTL":
            return text
        with sessions() as s:
            item = OversightItem(run_id=run_id, task_id=task_id, mode=mode,
                                 state="pending", draft_output=text)
            s.add(item); s.commit(); s.refresh(item)
            item_id = item.id
        recorder.emit("oversight.pending", {"oversight_item_id": item_id,
                                            "mode": mode, "task_id": task_id})

        if mode == "HITL":
            pending = _Pending()
            with _lock:
                _pending[item_id] = pending
            pending.event.wait()
            with _lock:
                _pending.pop(item_id, None)
            if pending.decision == "rejected":
                recorder.emit("oversight.rejected", {"oversight_item_id": item_id})
                raise RuntimeError("Operator rejected task output")
            recorder.emit("oversight.approved", {"oversight_item_id": item_id})
            return pending.revised_output or text

        # HOTL: post-run review, optional auto-approve timer
        if task_row.auto_approve_after_sec:
            def _expire():
                time.sleep(task_row.auto_approve_after_sec)
                with sessions() as s:
                    it = s.get(OversightItem, item_id)
                    if it and it.state == "pending":
                        it.state = "timed_out"; s.commit()
                        recorder.emit("oversight.timed_out", {"oversight_item_id": item_id})
            threading.Thread(target=_expire, daemon=True).start()
        return text

    return _callback


def resolve_pending(item_id: str, *, decision: str, revised_output: str | None) -> bool:
    with _lock:
        p = _pending.get(item_id)
    if not p: return False
    p.decision = decision
    p.revised_output = revised_output
    p.event.set()
    return True
```

- [ ] **Step 2: Write `backend/app/api/routers/oversight.py`**

```python
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.oversight_item import OversightItem
from app.runtime.oversight import resolve_pending


class DecideIn(BaseModel):
    decision: str  # "approved" | "rejected"
    revised_output: str | None = None


def build_oversight_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/oversight", tags=["oversight"])

    @router.get("")
    def list_items(state: str | None = None) -> list[dict]:
        with session_factory() as s:
            q = select(OversightItem)
            if state: q = q.where(OversightItem.state == state)
            return [
                {"id": i.id, "run_id": i.run_id, "task_id": i.task_id, "mode": i.mode,
                 "state": i.state, "draft_output": i.draft_output,
                 "decision": i.decision, "decided_at": i.decided_at}
                for i in s.execute(q).scalars()
            ]

    @router.post("/{item_id}/approve")
    def approve(item_id: str, payload: DecideIn) -> dict:
        with session_factory() as s:
            item = s.get(OversightItem, item_id)
            if not item: raise HTTPException(status_code=404)
            item.state = "approved"; item.decision = payload.revised_output or item.draft_output
            item.decided_at = datetime.utcnow(); s.commit()
        if item.mode == "HITL":
            resolve_pending(item_id, decision="approved", revised_output=payload.revised_output)
        return {"ok": True}

    @router.post("/{item_id}/reject")
    def reject(item_id: str, payload: DecideIn) -> dict:
        with session_factory() as s:
            item = s.get(OversightItem, item_id)
            if not item: raise HTTPException(status_code=404)
            item.state = "rejected"; item.decision = payload.revised_output or ""
            item.decided_at = datetime.utcnow(); s.commit()
        if item.mode == "HITL":
            resolve_pending(item_id, decision="rejected", revised_output=None)
        return {"ok": True}

    return router
```

- [ ] **Step 3: Wire into `main.py`, commit**

```bash
git add backend/app/runtime/oversight.py backend/app/api/routers/oversight.py backend/app/main.py
git commit -m "feat(runtime): oversight callback (HITL block + HOTL queue + auto-approve)"
```

---

## Task 33: HITL stdin redirection

CrewAI's `Task(human_input=True)` reads from `stdin`. We must redirect that to our oversight queue instead.

**Files:** `backend/app/runtime/hitl_stdin.py`, modify `runner.py` to install it.

- [ ] **Step 1: Write `backend/app/runtime/hitl_stdin.py`**

```python
from __future__ import annotations

import builtins
import threading
from contextlib import contextmanager

_orig_input = builtins.input
_local = threading.local()


@contextmanager
def redirect_human_input(provider):
    """Replace builtins.input with `provider()` for the calling thread only."""
    setattr(_local, "provider", provider)
    builtins.input = _thread_aware_input
    try:
        yield
    finally:
        setattr(_local, "provider", None)
        # Only restore the original if no other thread is using the override.
        # Safe in our single-runner setup; tracked as a risk in the spec.
        builtins.input = _orig_input


def _thread_aware_input(prompt: str = "") -> str:
    provider = getattr(_local, "provider", None)
    if provider is None:
        return _orig_input(prompt)
    return provider(prompt)
```

- [ ] **Step 2: Modify `runner.py` `_execute()`** to wrap the `crew.kickoff(...)` call with `redirect_human_input(lambda prompt: _hitl_prompt(...))`. The provider function creates a pending `OversightItem` (mode HITL, with the prompt as `draft_output`), publishes `oversight.pending`, and blocks on a `threading.Event` until `resolve_pending` is called via the approve endpoint. (`oversight.py` already implements the block; the provider just feeds the prompt in.)

Concretely add inside `runner.py`:

```python
from app.runtime.hitl_stdin import redirect_human_input
from app.runtime.oversight import _pending, _Pending, _lock as _oversight_lock

def _hitl_prompt(prompt: str) -> str:
    # No task context here — pair this with the oversight item created
    # by the per-task callback for richer UI in v2. For v1, the prompt
    # itself is what the human acts on.
    from app.db.models.oversight_item import OversightItem
    with sessions() as s:
        item = OversightItem(run_id=run_id, task_id="", mode="HITL",
                             state="pending", draft_output=prompt)
        s.add(item); s.commit(); s.refresh(item)
        item_id = item.id
    recorder.emit("oversight.pending", {"oversight_item_id": item_id, "mode": "HITL", "prompt": prompt})
    pending = _Pending()
    with _oversight_lock:
        _pending[item_id] = pending
    pending.event.wait()
    with _oversight_lock:
        _pending.pop(item_id, None)
    return pending.revised_output or ""

# ... wrap crew.kickoff:
with redirect_human_input(_hitl_prompt):
    output = crew.kickoff(inputs=inputs)
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/runtime/hitl_stdin.py backend/app/runtime/runner.py
git commit -m "feat(runtime): redirect crewai human_input prompts to oversight queue"
```

---

**End of Phase 5.** A crew can now be kicked off via HTTP, runs in-process, streams events to a WebSocket, and respects oversight gates. Phase 6 adds the scheduler, the chat layer, the monitor UI, and the oversight inbox UI.

---

# Phase 6 — Scheduler · Monitor · Oversight Inbox · Chat · Calendar

## Task 34: Scheduler integration

**Files:** `backend/app/scheduler.py`, modify `backend/app/main.py`.

- [ ] **Step 1: Write `backend/app/scheduler.py`**

```python
from __future__ import annotations

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.interval import IntervalTrigger
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.api.deps import AppState
from app.db.models.crew import Crew, CrewAgent
from app.db.models.task import Task
from app.runtime.runner import kickoff_crew


class AuronexusScheduler:
    def __init__(self, state: AppState):
        self.state = state
        self.scheduler = AsyncIOScheduler()

    def start(self) -> None:
        self.scheduler.start()
        self.refresh()

    def stop(self) -> None:
        self.scheduler.shutdown(wait=False)

    def refresh(self) -> None:
        """Re-register jobs from current Task rows. Idempotent."""
        if self.state.sessions is None:
            return
        for job in list(self.scheduler.get_jobs()):
            self.scheduler.remove_job(job.id)
        with self.state.sessions() as s:
            tasks = list(s.execute(select(Task)).scalars())
        for t in tasks:
            trigger = _trigger_for(t)
            if trigger is None: continue
            self.scheduler.add_job(
                self._fire_task, trigger=trigger, id=t.id, name=t.name,
                kwargs={"task_id": t.id}, replace_existing=True,
            )

    async def _fire_task(self, task_id: str) -> None:
        if self.state.sessions is None or self.state.secrets is None:
            return
        # Find a crew that contains this task; if none, run as a one-off mini-crew.
        with self.state.sessions() as s:
            t = s.get(Task, task_id)
            if not t: return
            crew = next(
                (c for c in s.execute(select(Crew)).scalars() if task_id in c.task_order),
                None,
            )
            if crew is None:
                # Single-task crew: instantiate an ad-hoc Crew row in memory only
                from app.db.models.crew import Crew as CrewRow
                crew = CrewRow(id="__adhoc__"+task_id, name=f"adhoc:{t.name}",
                               process="sequential", task_order=[task_id],
                               agent_ids=[t.agent_id], memory_config={})
                s.add(crew)
                s.add(CrewAgent(crew_id=crew.id, agent_id=t.agent_id))
                s.commit()
        await kickoff_crew(
            crew_id=crew.id, inputs={}, trigger="scheduled",
            sessions=self.state.sessions, bus=self.state.bus, secrets_box=self.state.secrets,
        )


def _trigger_for(task: Task):
    if task.schedule_kind == "cron" and task.cron_expr:
        return CronTrigger.from_crontab(task.cron_expr)
    if task.schedule_kind == "interval" and task.interval_sec:
        return IntervalTrigger(seconds=task.interval_sec)
    return None
```

- [ ] **Step 2: Wire into `main.py` lifespan and refresh on Task CRUD**

```python
from contextlib import asynccontextmanager
from app.scheduler import AuronexusScheduler

@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = AuronexusScheduler(state)
    scheduler.start()
    app.state.scheduler = scheduler
    try:
        yield
    finally:
        scheduler.stop()

app = FastAPI(..., lifespan=lifespan)
```

Refresh hook: extend `build_tasks_router` to call `app.state.scheduler.refresh()` after POST/PUT/DELETE. The simplest version is to add a callback parameter:

```python
def build_tasks_router(session_factory, on_change=None):
    ...
    # call on_change() inside each mutating handler
```

And in `main.py`:

```python
app.include_router(build_tasks_router(
    lambda: _sessions()(),
    on_change=lambda: app.state.scheduler.refresh(),
))
```

- [ ] **Step 3: Smoke-test with an interval task (e.g., every 30 s), confirm a Run is created each fire**

- [ ] **Step 4: Commit**

```bash
git add backend/app/scheduler.py backend/app/main.py backend/app/api/routers/tasks.py
git commit -m "feat(scheduler): APScheduler firing scheduled tasks via kickoff_crew"
```

---

## Task 35: Monitor frontend (live event feed)

**Files:** `frontend/src/ws/useEventStream.ts`, `frontend/src/pages/Monitor.tsx`, modify router.

- [ ] **Step 1: Write `frontend/src/ws/useEventStream.ts`**

```ts
import { useEffect, useState } from "react";

export type RunEvent = { run_id: string; kind: string; payload: Record<string, unknown> };

export function useEventStream(runId: string | null): RunEvent[] {
  const [events, setEvents] = useState<RunEvent[]>([]);
  useEffect(() => {
    if (!runId) return;
    setEvents([]);
    const proto = location.protocol === "https:" ? "wss" : "ws";
    const ws = new WebSocket(`${proto}://${location.host}/ws/events?run_id=${runId}`);
    ws.onmessage = (e) => setEvents((prev) => [...prev, JSON.parse(e.data)]);
    return () => ws.close();
  }, [runId]);
  return events;
}
```

- [ ] **Step 2: Write `frontend/src/pages/Monitor.tsx`**

```tsx
import { useState } from "react";

import { api } from "@/api/client";
import { useList } from "@/api/useResource";
import { useEventStream } from "@/ws/useEventStream";

type Crew = { id: string; name: string };
type Run = { id: string; crew_id: string | null; status: string; started_at: string; finished_at: string | null };

export default function Monitor() {
  const crews = useList<Crew>("/api/crews", "crews");
  const runs = useList<Run>("/api/runs", "runs");
  const [selectedCrew, setSelectedCrew] = useState<string>("");
  const [activeRun, setActiveRun] = useState<string | null>(null);
  const events = useEventStream(activeRun);

  async function kickoff() {
    if (!selectedCrew) return;
    const res = await api.post<{ run_id: string }>(`/api/crews/${selectedCrew}/kickoff`, { inputs: {} });
    setActiveRun(res.run_id);
    runs.refetch();
  }

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-medium">Monitor</h2>
      <div className="flex gap-2">
        <select className="border border-line rounded px-3 py-2 text-sm"
                value={selectedCrew} onChange={(e) => setSelectedCrew(e.target.value)}>
          <option value="">(select crew)</option>
          {crews.data?.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        <button onClick={kickoff} disabled={!selectedCrew}
                className="bg-ink text-white text-sm px-3 py-1 rounded">Kick off</button>
      </div>
      <div className="grid grid-cols-3 gap-4">
        <div className="col-span-1 border border-line bg-white rounded p-3 max-h-[70vh] overflow-auto">
          <h3 className="text-sm font-medium mb-2">Runs</h3>
          {(runs.data ?? []).slice().reverse().map(r => (
            <button key={r.id} onClick={() => setActiveRun(r.id)}
                    className={`block w-full text-left text-xs py-1 px-2 rounded hover:bg-canvas ${activeRun === r.id ? "bg-canvas" : ""}`}>
              <div className="font-mono truncate">{r.id.slice(0, 8)}</div>
              <div className="text-muted">{r.status} · {new Date(r.started_at).toLocaleTimeString()}</div>
            </button>
          ))}
        </div>
        <div className="col-span-2 border border-line bg-white rounded p-3 max-h-[70vh] overflow-auto font-mono text-xs">
          {events.length === 0
            ? <div className="text-muted">{activeRun ? "Waiting for events…" : "Select a run."}</div>
            : events.map((e, i) => (
                <div key={i} className="py-1 border-b border-line">
                  <span className="text-blue-700">{e.kind}</span>{" "}
                  <span>{JSON.stringify(e.payload).slice(0, 200)}</span>
                </div>
              ))
          }
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Add `/api/runs` listing endpoint to `runs.py`**

```python
from sqlalchemy import select
from app.db.models.run import Run

@router.get("/runs")
def list_runs() -> list[dict]:
    if state.sessions is None: raise HTTPException(status_code=423)
    with state.sessions() as s:
        return [
            {"id": r.id, "crew_id": r.crew_id, "task_id": r.task_id,
             "status": r.status, "started_at": r.started_at.isoformat(),
             "finished_at": r.finished_at.isoformat() if r.finished_at else None}
            for r in s.execute(select(Run).order_by(Run.started_at.desc()).limit(100)).scalars()
        ]
```

- [ ] **Step 4: Wire, smoke-test, commit**

```bash
git add frontend/src/ws/ frontend/src/pages/Monitor.tsx frontend/src/router.tsx backend/app/api/routers/runs.py
git commit -m "feat: monitor page with live WebSocket event stream"
```

---

## Task 36: Oversight inbox frontend

**Files:** `frontend/src/pages/Oversight.tsx`.

- [ ] **Step 1: Write `frontend/src/pages/Oversight.tsx`**

```tsx
import { useState } from "react";

import { api } from "@/api/client";
import { useList } from "@/api/useResource";

type Item = { id: string; run_id: string; task_id: string; mode: string;
              state: string; draft_output: string };

export default function Oversight() {
  const pending = useList<Item>("/api/oversight?state=pending", "oversight_pending");
  const [reviewed, setReviewed] = useState<string | null>(null);
  const [revised, setRevised] = useState<string>("");

  async function decide(item: Item, decision: "approve" | "reject") {
    await api.post(`/api/oversight/${item.id}/${decision}`,
                   { decision, revised_output: revised || null });
    setRevised(""); setReviewed(null);
    pending.refetch();
  }

  return (
    <div className="space-y-4">
      <h2 className="text-xl font-medium">Oversight inbox</h2>
      <div className="space-y-3">
        {(pending.data ?? []).map(item => (
          <div key={item.id} className="border border-line bg-white rounded p-4">
            <div className="flex justify-between items-start mb-2">
              <div>
                <span className={`text-xs px-2 py-0.5 rounded mr-2
                  ${item.mode === "HITL" ? "bg-hitl-bg text-hitl-fg" : "bg-hotl-bg text-hotl-fg"}`}>
                  {item.mode}
                </span>
                <span className="text-xs text-muted font-mono">run {item.run_id.slice(0,8)}</span>
              </div>
              <button onClick={() => { setReviewed(item.id === reviewed ? null : item.id); setRevised(item.draft_output); }}
                      className="text-sm text-blue-700 hover:underline">
                {reviewed === item.id ? "Close" : "Review"}
              </button>
            </div>
            <pre className="text-xs whitespace-pre-wrap mb-2">{item.draft_output.slice(0, 500)}</pre>
            {reviewed === item.id && (
              <>
                <textarea rows={6} className="w-full border border-line rounded p-2 text-xs font-mono mb-2"
                          value={revised} onChange={(e) => setRevised(e.target.value)} />
                <div className="flex gap-2">
                  <button onClick={() => decide(item, "approve")}
                          className="bg-hootl-bg text-hootl-fg text-sm px-3 py-1 rounded">Approve</button>
                  <button onClick={() => decide(item, "reject")}
                          className="bg-hitl-bg text-hitl-fg text-sm px-3 py-1 rounded">Reject</button>
                </div>
              </>
            )}
          </div>
        ))}
        {pending.data && pending.data.length === 0 && <p className="text-muted">No pending items.</p>}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Wire, smoke-test (create a HITL task, run a crew, verify the inbox shows it, approve it, confirm the run completes), commit**

```bash
git add frontend/src/pages/Oversight.tsx frontend/src/router.tsx
git commit -m "feat(frontend): oversight inbox with approve/reject/revise"
```

---

## Task 37: Master chat backend

**Files:** `backend/app/api/routers/chat.py`, modify `main.py`.

- [ ] **Step 1: Write `backend/app/api/routers/chat.py`**

```python
from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.api.deps import AppState
from app.db.models.agent import Agent
from app.db.models.chat import ChatMessage, ChatThread
from app.db.models.crew import Crew, CrewAgent
from app.db.models.task import Task
from app.runtime.runner import kickoff_crew


class ThreadIn(BaseModel):
    target_kind: str  # "crew" | "agent"
    target_id: str
    title: str = ""


class MessageIn(BaseModel):
    content: str


def build_chat_router(state: AppState) -> APIRouter:
    router = APIRouter(prefix="/api/chat", tags=["chat"])

    @router.get("/threads")
    def list_threads() -> list[dict]:
        if not state.sessions: raise HTTPException(status_code=423)
        with state.sessions() as s:
            return [
                {"id": t.id, "target_kind": t.target_kind, "target_id": t.target_id,
                 "title": t.title, "created_at": t.created_at.isoformat()}
                for t in s.execute(select(ChatThread).order_by(ChatThread.created_at.desc())).scalars()
            ]

    @router.post("/threads")
    def create_thread(payload: ThreadIn) -> dict:
        if not state.sessions: raise HTTPException(status_code=423)
        with state.sessions() as s:
            t = ChatThread(target_kind=payload.target_kind, target_id=payload.target_id, title=payload.title)
            s.add(t); s.commit(); s.refresh(t)
            return {"id": t.id}

    @router.get("/threads/{thread_id}/messages")
    def list_messages(thread_id: str) -> list[dict]:
        if not state.sessions: raise HTTPException(status_code=423)
        with state.sessions() as s:
            return [
                {"id": m.id, "role": m.role, "agent_id": m.agent_id, "content": m.content,
                 "ts": m.ts.isoformat(), "run_id": m.run_id}
                for m in s.execute(select(ChatMessage).where(ChatMessage.thread_id == thread_id).order_by(ChatMessage.ts)).scalars()
            ]

    @router.post("/threads/{thread_id}/send")
    async def send(thread_id: str, payload: MessageIn) -> dict:
        if not state.sessions or not state.secrets: raise HTTPException(status_code=423)
        with state.sessions() as s:
            thread = s.get(ChatThread, thread_id)
            if not thread: raise HTTPException(status_code=404)
            s.add(ChatMessage(thread_id=thread_id, role="user", content=payload.content,
                              ts=datetime.utcnow()))
            s.commit()
            history = [
                {"role": m.role, "content": m.content}
                for m in s.execute(select(ChatMessage).where(ChatMessage.thread_id == thread_id).order_by(ChatMessage.ts)).scalars()
            ][-20:]

            if thread.target_kind == "crew":
                crew_id = thread.target_id
            else:
                # Build (or find) an adhoc single-agent crew for this agent
                agent_id = thread.target_id
                agent = s.get(Agent, agent_id)
                if not agent: raise HTTPException(status_code=404, detail="agent not found")
                # Create an adhoc Task for this turn
                turn_task = Task(name=f"chat:{thread_id[:6]}",
                                 description=payload.content, expected_output="",
                                 agent_id=agent_id)
                s.add(turn_task); s.flush()
                crew = Crew(name=f"chat:{thread_id}", process="sequential",
                            task_order=[turn_task.id], memory_config={})
                s.add(crew); s.flush()
                s.add(CrewAgent(crew_id=crew.id, agent_id=agent_id))
                s.commit()
                crew_id = crew.id

        run_id = await kickoff_crew(
            crew_id=crew_id, inputs={"history": history, "message": payload.content},
            trigger="chat", sessions=state.sessions, bus=state.bus, secrets_box=state.secrets,
        )
        return {"run_id": run_id}

    @router.post("/threads/{thread_id}/record_reply")
    def record_reply(thread_id: str, run_id: str, content: str, agent_id: str | None = None) -> dict:
        """Called by the runner (or the UI after a run completes) to persist the agent's reply."""
        if not state.sessions: raise HTTPException(status_code=423)
        with state.sessions() as s:
            s.add(ChatMessage(thread_id=thread_id, role="agent", agent_id=agent_id,
                              content=content, ts=datetime.utcnow(), run_id=run_id))
            s.commit()
        return {"ok": True}

    return router
```

- [ ] **Step 2: Modify `runner.py`** so that when a Run completes with `trigger == "chat"`, it auto-records the agent's reply on the originating thread.

Simplest version: pass `thread_id` through `inputs={"thread_id": ..., "history": ..., "message": ...}` and at the end of `_execute()` (just before emitting `run.completed`), if `inputs.get("thread_id")`, write a `ChatMessage` row with the final output. Add the necessary import and a few lines inside the existing `_execute` function.

- [ ] **Step 3: Wire into `main.py` and commit**

```bash
git add backend/app/api/routers/chat.py backend/app/main.py backend/app/runtime/runner.py
git commit -m "feat(chat): thread + message endpoints; runner persists chat replies"
```

---

## Task 38: Master chat frontend

**Files:** `frontend/src/pages/Chat.tsx`.

- [ ] **Step 1: Write `frontend/src/pages/Chat.tsx`**

```tsx
import { useEffect, useRef, useState } from "react";

import { api } from "@/api/client";
import { useList } from "@/api/useResource";
import { useEventStream } from "@/ws/useEventStream";

type Thread = { id: string; target_kind: "crew" | "agent"; target_id: string; title: string };
type Message = { id: string; role: "user" | "agent"; agent_id: string | null; content: string; ts: string; run_id: string | null };
type Agent = { id: string; name: string };
type Crew = { id: string; name: string };

export default function Chat() {
  const threads = useList<Thread>("/api/chat/threads", "threads");
  const agents = useList<Agent>("/api/agents", "agents");
  const crews = useList<Crew>("/api/crews", "crews");
  const [active, setActive] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [draft, setDraft] = useState("");
  const [activeRun, setActiveRun] = useState<string | null>(null);
  const events = useEventStream(activeRun);
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!active) return;
    api.get<Message[]>(`/api/chat/threads/${active}/messages`).then(setMessages);
  }, [active]);

  useEffect(() => { bottom.current?.scrollIntoView({ behavior: "smooth" }); }, [messages, events]);

  async function newThread(target_kind: "crew" | "agent", target_id: string) {
    const r = await api.post<{ id: string }>("/api/chat/threads", { target_kind, target_id, title: "" });
    threads.refetch(); setActive(r.id); setMessages([]);
  }

  async function send() {
    if (!active || !draft.trim()) return;
    const text = draft; setDraft("");
    setMessages(prev => [...prev, { id: "tmp", role: "user", agent_id: null, content: text, ts: "", run_id: null }]);
    const res = await api.post<{ run_id: string }>(`/api/chat/threads/${active}/send`, { content: text });
    setActiveRun(res.run_id);
    // Poll for the new agent message every 2 s while events arrive
    const t = setInterval(() => {
      api.get<Message[]>(`/api/chat/threads/${active}/messages`).then(setMessages);
    }, 2000);
    setTimeout(() => clearInterval(t), 120_000);
  }

  return (
    <div className="grid grid-cols-4 gap-3 h-[80vh]">
      <aside className="col-span-1 border border-line bg-white rounded p-3 overflow-auto">
        <h3 className="text-sm font-medium mb-2">Threads</h3>
        <details>
          <summary className="text-xs cursor-pointer">+ New with agent</summary>
          {agents.data?.map(a => (
            <button key={a.id} onClick={() => newThread("agent", a.id)}
                    className="block w-full text-left text-xs px-2 py-1 hover:bg-canvas">{a.name}</button>
          ))}
        </details>
        <details>
          <summary className="text-xs cursor-pointer mt-2">+ New with crew</summary>
          {crews.data?.map(c => (
            <button key={c.id} onClick={() => newThread("crew", c.id)}
                    className="block w-full text-left text-xs px-2 py-1 hover:bg-canvas">{c.name}</button>
          ))}
        </details>
        <hr className="my-2 border-line"/>
        {threads.data?.map(t => (
          <button key={t.id} onClick={() => setActive(t.id)}
                  className={`block w-full text-left text-xs px-2 py-1 rounded hover:bg-canvas ${active === t.id ? "bg-canvas" : ""}`}>
            {t.target_kind}: {t.target_id.slice(0,8)}
          </button>
        ))}
      </aside>
      <main className="col-span-3 border border-line bg-white rounded p-4 flex flex-col">
        <div className="flex-1 overflow-auto space-y-2 text-sm">
          {messages.map(m => (
            <div key={m.id} className={m.role === "user" ? "text-right" : ""}>
              <span className={`inline-block px-3 py-2 rounded-lg max-w-[80%]
                ${m.role === "user" ? "bg-ink text-white" : "bg-canvas"}`}>{m.content}</span>
            </div>
          ))}
          {activeRun && events.length > 0 && (
            <details className="text-xs text-muted">
              <summary>live trace ({events.length})</summary>
              {events.map((e, i) => <div key={i}>{e.kind}: {JSON.stringify(e.payload).slice(0, 120)}</div>)}
            </details>
          )}
          <div ref={bottom}/>
        </div>
        <form onSubmit={(e) => { e.preventDefault(); send(); }} className="mt-3 flex gap-2">
          <input className="flex-1 border border-line rounded px-3 py-2 text-sm"
                 placeholder={active ? "Message…" : "Pick or create a thread"}
                 disabled={!active} value={draft} onChange={(e) => setDraft(e.target.value)}/>
          <button type="submit" disabled={!active}
                  className="bg-ink text-white text-sm px-3 py-2 rounded">Send</button>
        </form>
      </main>
    </div>
  );
}
```

- [ ] **Step 2: Wire, smoke-test, commit**

```bash
git add frontend/src/pages/Chat.tsx frontend/src/router.tsx
git commit -m "feat(frontend): master chat (agent + crew threads)"
```

---

## Task 39: Calendar view

**Files:** `frontend/src/pages/Calendar.tsx`, `backend/app/api/routers/calendar.py`.

- [ ] **Step 1: Write `backend/app/api/routers/calendar.py`**

```python
from __future__ import annotations

from datetime import datetime, timedelta

from croniter import croniter
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

from app.db.models.task import Task


def build_calendar_router(session_factory: sessionmaker) -> APIRouter:
    router = APIRouter(prefix="/api/calendar", tags=["calendar"])

    @router.get("/upcoming")
    def upcoming(days: int = 7) -> list[dict]:
        with session_factory() as s:
            now = datetime.utcnow()
            horizon = now + timedelta(days=days)
            events: list[dict] = []
            for t in s.execute(select(Task)).scalars():
                if t.schedule_kind == "cron" and t.cron_expr:
                    it = croniter(t.cron_expr, now)
                    fire = it.get_next(datetime)
                    while fire <= horizon:
                        events.append({"task_id": t.id, "task_name": t.name, "fires_at": fire.isoformat()})
                        fire = it.get_next(datetime)
                elif t.schedule_kind == "interval" and t.interval_sec:
                    fire = now
                    while fire <= horizon:
                        fire += timedelta(seconds=t.interval_sec)
                        if fire > horizon: break
                        events.append({"task_id": t.id, "task_name": t.name, "fires_at": fire.isoformat()})
            return sorted(events, key=lambda e: e["fires_at"])

    return router
```

- [ ] **Step 2: Write `frontend/src/pages/Calendar.tsx`**

```tsx
import { useList } from "@/api/useResource";

type Event = { task_id: string; task_name: string; fires_at: string };

export default function Calendar() {
  const events = useList<Event>("/api/calendar/upcoming?days=7", "calendar");
  const byDay = new Map<string, Event[]>();
  (events.data ?? []).forEach(e => {
    const day = e.fires_at.slice(0, 10);
    if (!byDay.has(day)) byDay.set(day, []);
    byDay.get(day)!.push(e);
  });
  return (
    <div className="space-y-4">
      <h2 className="text-xl font-medium">Calendar — next 7 days</h2>
      {[...byDay.entries()].map(([day, list]) => (
        <div key={day} className="border border-line bg-white rounded p-3">
          <h3 className="text-sm font-medium mb-2">{day}</h3>
          {list.map((e, i) => (
            <div key={i} className="text-xs flex justify-between py-1 border-b border-line">
              <span>{e.task_name}</span>
              <span className="text-muted font-mono">{e.fires_at.slice(11, 19)} UTC</span>
            </div>
          ))}
        </div>
      ))}
      {(events.data ?? []).length === 0 && <p className="text-muted">No scheduled fires in the next 7 days.</p>}
    </div>
  );
}
```

- [ ] **Step 3: Wire, commit**

```bash
git add backend/app/api/routers/calendar.py backend/app/main.py frontend/src/pages/Calendar.tsx frontend/src/router.tsx
git commit -m "feat: calendar view of upcoming scheduled task fires"
```

---

**End of Phase 6.** The platform is feature-complete for v1. Phase 7 packages it.

---

# Phase 7 — Seed importer · install/run · README · acceptance

## Task 40: Seed importer (parse `autari_agents_v2.html` → 21 agents)

**Files:** `scripts/seed_catalog.py`, `backend/app/api/routers/seed.py`.

- [ ] **Step 1: Write `scripts/seed_catalog.py`**

```python
"""Parse the static autari_agents_v2.html catalog and POST seed data to a running backend."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import httpx
from bs4 import BeautifulSoup


def parse_html(path: Path) -> list[dict]:
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "html.parser")
    out: list[dict] = []
    current_phase = ""
    for el in soup.body.find_all(["div"], recursive=True):
        if "phase-label" in el.get("class", []):
            current_phase = el.get_text(strip=True)
            continue
        if "card" not in el.get("class", []):
            continue
        header = el.find("div", class_="card-header")
        body = el.find("div", class_="body")
        if not header or not body:
            continue
        name = header.find("span", class_="agent-name").get_text(strip=True)
        oversight_pill = header.find("span", class_=re.compile(r"^ov "))
        oversight = oversight_pill.get_text(strip=True) if oversight_pill else "HOOTL"
        goal_pill = header.find("span", class_=re.compile(r"^goal-pill"))
        goal_id = goal_pill.get_text(strip=True) if goal_pill else ""

        props = body.find_all("div", class_="prop-val")
        model = body.find("span", class_="model-pill")
        trigger = props[0].get_text(strip=True) if len(props) > 0 else "Manual"
        checkpoint = props[1].get_text(strip=True) if len(props) > 1 else ""

        abilities = [tag.get_text(strip=True)
                     for tag in body.select(".section-lbl + .tags .tag.orig, .section-lbl + .tags .tag.added")]
        tools = [tag.get_text(strip=True) for tag in body.select(".tag.tool")]
        rationale_el = body.find("p", class_="rationale")
        rationale = rationale_el.get_text(strip=True) if rationale_el else ""

        out.append({
            "phase": current_phase, "goal_id": goal_id, "name": name,
            "oversight": oversight, "model": model.get_text(strip=True) if model else "",
            "trigger": trigger, "checkpoint": checkpoint,
            "abilities": abilities, "tools": tools, "rationale": rationale,
        })
    return out


_ABILITY_NAME_TO_KIND = {
    "writing": "writing", "thinking": "thinking",
    "watching (vision)": "vision", "vision": "vision",
    "listening (audio)": "listening", "speaking (tts)": "speaking",
    "memorising": "memorising", "access": "access",
}


def push(base_url: str, agents_data: list[dict]) -> None:
    with httpx.Client(base_url=base_url, timeout=60) as c:
        # Seed a default placeholder model so agents can be created (user replaces it later)
        models = c.get("/api/models").json()
        if not models:
            m = c.post("/api/models", json={
                "name": "Placeholder", "provider": "openai", "model_id": "gpt-4o",
                "supports": {"text": True, "vision": True, "tools": True},
            }).json()
            default_model_id = m["id"]
        else:
            default_model_id = models[0]["id"]

        # Seed abilities (deduped)
        existing_abs = {a["name"].lower(): a for a in c.get("/api/abilities").json()}
        ability_id: dict[str, str] = {}
        for kind_name, kind in _ABILITY_NAME_TO_KIND.items():
            label = kind_name.split(" (")[0].title()
            if kind_name in existing_abs:
                ability_id[kind] = existing_abs[kind_name]["id"]; continue
            res = c.post("/api/abilities", json={
                "name": label, "kind": kind, "description": "", "default_model_id": default_model_id,
                "required_supports": {"vision": True} if kind == "vision" else
                                     {"audio_in": True} if kind == "listening" else
                                     {"audio_out": True} if kind == "speaking" else {},
            }).json()
            ability_id[kind] = res["id"]

        for a in agents_data:
            ab_refs = []
            for ability in a["abilities"]:
                key = ability.lower()
                kind = _ABILITY_NAME_TO_KIND.get(key) or key
                if kind in ability_id:
                    ab_refs.append({"ability_id": ability_id[kind], "model_override_id": None})
            c.post("/api/agents", json={
                "name": a["name"], "role": a["name"], "goal": a["rationale"] or a["name"],
                "backstory": f"{a['phase']} — {a['goal_id']}",
                "primary_model_id": default_model_id,
                "abilities": ab_refs, "tool_ids": [], "mcp_server_ids": [], "a2a_endpoint_ids": [],
                "memory_enabled": True, "allow_delegation": False,
            })


if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8765"
    html_path = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / "Downloads" / "autari_agents_v2.html"
    agents = parse_html(html_path)
    print(json.dumps(agents, indent=2))
    push(base, agents)
    print(f"Seeded {len(agents)} agents.")
```

- [ ] **Step 2: Smoke-test**

```powershell
# backend must be running and unlocked
cd C:\Work\Auronexus
uv run --project backend python scripts/seed_catalog.py http://127.0.0.1:8765 "C:\Users\nooro\Downloads\autari_agents_v2.html"
```

Expected: 21 agents appear on the Agents page.

- [ ] **Step 3: Commit**

```bash
git add scripts/seed_catalog.py
git commit -m "feat(scripts): seed importer parses autari_agents_v2.html into the catalog"
```

---

## Task 41: Install + run scripts

**Files:** `scripts/install.ps1`, `scripts/run.ps1`.

- [ ] **Step 1: Write `scripts/install.ps1`**

```powershell
#requires -version 5.1
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

Write-Host "Checking uv…"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Invoke-WebRequest -Uri https://astral.sh/uv/install.ps1 -UseBasicParsing | Invoke-Expression
}

Write-Host "Checking pnpm…"
if (-not (Get-Command pnpm -ErrorAction SilentlyContinue)) {
    Invoke-WebRequest -Uri https://get.pnpm.io/install.ps1 -UseBasicParsing | Invoke-Expression
}

Write-Host "Installing backend deps…"
Push-Location "$repoRoot\backend"
uv sync
Pop-Location

Write-Host "Installing frontend deps…"
Push-Location "$repoRoot\frontend"
pnpm install
pnpm build
Pop-Location

Write-Host "Done. Run .\scripts\run.ps1 to start Auronexus."
```

- [ ] **Step 2: Write `scripts/run.ps1`**

```powershell
#requires -version 5.1
$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot

Push-Location "$repoRoot\backend"
Write-Host "Starting Auronexus on http://127.0.0.1:8765 …"
Start-Process "http://127.0.0.1:8765"
uv run uvicorn app.main:app --port 8765 --host 127.0.0.1
Pop-Location
```

- [ ] **Step 3: Commit**

```bash
git add scripts/install.ps1 scripts/run.ps1
git commit -m "feat(scripts): Windows install + run PowerShell scripts"
```

---

## Task 42: Verification-before-completion smoke run

This is a manual checklist, executed on a clean install. Each item maps to one acceptance criterion from the spec §19.

- [ ] **Step 1: From a fresh checkout, run**

```powershell
git clone <repo-url> Auronexus
cd Auronexus
.\scripts\install.ps1
.\scripts\run.ps1
```

Expected: Browser opens to `http://127.0.0.1:8765` and shows the login page.

- [ ] **Step 2: Create master password.** Expect to land on `/models` after submitting.

- [ ] **Step 3: Run seed importer in a second terminal**

```powershell
uv run --project backend python scripts/seed_catalog.py
```

Expect: Agents page shows 21 agents.

- [ ] **Step 4: Edit SEO Agent's Vision ability** to a different model. Save. Reopen. Confirm change persists.

- [ ] **Step 5: Add a cron-scheduled task** to the SEO Agent (e.g., `*/2 * * * *`). Open Monitor. Within 2 minutes, expect a new Run to appear and stream events.

- [ ] **Step 6: Create a HITL task** on the Profile Optimizer Agent. Trigger a manual kickoff via Monitor. Confirm the run pauses and an item appears in the Oversight inbox. Approve it; the run completes.

- [ ] **Step 7: Create a HOTL task with `auto_approve_after_sec=10`**. Run it. After 10 s, confirm `oversight.timed_out` event and the run finishes.

- [ ] **Step 8: Open Chat → New thread with SEO Agent** → send "hello". Wait for streamed reply. Click the run link, verify Monitor shows that run.

- [ ] **Step 9: Stop the server (Ctrl+C). Confirm `data/auronexus.db` exists and is non-empty. Restart. Login. State persists.**

If any step fails, file an issue against the failing component and fix before declaring v1 done.

- [ ] **Step 10: Commit the checklist as `docs/v1-smoke-test.md`**

```markdown
# Auronexus v1 smoke test

Run these on a clean install. Each item maps to a spec §19 acceptance criterion.

1. clone + install + run produces a working app at http://127.0.0.1:8765
2. First-run creates encrypted DB
3. Seed importer populates 21 agents
4. Edit SEO Agent vision ability model — persists
5. Cron task fires; Monitor streams events
6. HITL pauses; Inbox approval resumes the run
7. HOTL auto-approves after timer
8. Master chat with SEO Agent produces a streamed reply tied to a Run
9. State persists across restart
```

```bash
git add docs/v1-smoke-test.md
git commit -m "docs: v1 smoke-test checklist"
```

---

## Task 43: README + final commit

**Files:** `README.md`.

- [ ] **Step 1: Replace `README.md`**

```markdown
# Auronexus

A single-user, local visual orchestration system over CrewAI. Define abilities, agents, tasks, schedules, oversight, MCP tool servers, and A2A endpoints. Run crews, watch them live, and chat with them — all in one app.

**Status:** v1 (MVP)

## Quick start (Windows)

```powershell
git clone <repo-url> Auronexus
cd Auronexus
.\scripts\install.ps1
.\scripts\run.ps1
```

Open <http://127.0.0.1:8765>. Set a master password. There is no recovery — store it safely.

## What's in v1

- Catalog: Models, Abilities, MCP Servers, A2A Endpoints, Tools, Agents, Tasks, Crews
- Per-ability model binding (Vision uses your vision model, TTS uses your TTS model, etc.)
- In-process CrewAI runner with live event streaming
- Schedules: cron, interval, manual
- Oversight per task: HITL (pause), HOTL (post-run review with auto-approve timer), HOOTL (none)
- Master chat: per-agent and per-crew threads
- Live monitor + calendar of upcoming fires
- SQLCipher-encrypted catalog under a master password
- Seed importer for the 21 agents from `autari_agents_v2.html`

## Spec / Plan

- Spec: `docs/superpowers/specs/2026-05-12-auronexus-design.md`
- Plan: `docs/superpowers/plans/2026-05-12-auronexus-v1-implementation.md`
- Smoke test: `docs/v1-smoke-test.md`

## Architecture (one paragraph)

One Python process (FastAPI + Uvicorn) hosts the catalog API, scheduler, WebSocket bus, vault, and the in-process CrewAI runtime. The Vite + React + TypeScript SPA is built into `backend/app/static/` and served by the same process. SQLCipher-encrypted SQLite stores everything under a master password. Each ability is realized as a tool the agent calls; each tool binds to its own model.
```

- [ ] **Step 2: Commit**

```bash
git add README.md
git commit -m "docs: v1 README"
```

---

**End of Phase 7. End of plan.** The acceptance criteria from spec §19 are now reachable; execute Task 42 on a clean Windows machine to verify v1 is shippable.

---

## Spec coverage self-check

| Spec section | Covered by |
|---|---|
| §3 Data model — every entity | Tasks 8–15 |
| §4 Architecture — FastAPI + WS + scheduler + runtime + frontend | Tasks 2, 16, 30, 34, 17 |
| §5 Per-ability model routing | Tasks 27–29 |
| §6 MCP integration (registry, probe, agent attachment) | Tasks 10, 22, 28–29 |
| §7 A2A outbound (client) | Tasks 11, 23, 29 |
| §8 Oversight HITL/HOTL/HOOTL | Tasks 32–33, 36 |
| §9 Scheduler cron/interval/manual + Calendar | Tasks 34, 39 |
| §10 Master chat (Agent + Crew threads) | Tasks 37–38 |
| §11 Monitor live event stream + replay (RunEvent rows) | Tasks 30, 35 |
| §12 SQLCipher vault + Argon2 + per-secret AES-GCM | Tasks 3–5 |
| §13 Project structure | Reflected throughout |
| §15 Install/run flow | Task 41 |
| §16 MVP scope | Phases 1–7 collectively |
| §19 Acceptance criteria | Task 42 (smoke test) |

No gaps identified.









