from __future__ import annotations

from dataclasses import dataclass, field
from threading import RLock
from typing import Optional

from sqlalchemy.engine import Engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base, make_engine
from app.db import models  # noqa: F401 — ensures all entities register on Base.metadata
from app.db.session import make_session_factory
from app.secrets_box import SecretsBox
from app.vault import Vault, VaultError
from app.ws_bus import EventBus


@dataclass
class AppState:
    vault: Vault
    engine: Optional[Engine] = None
    sessions: Optional[sessionmaker] = None
    secrets: Optional[SecretsBox] = None
    bus: EventBus = field(default_factory=EventBus)
    lock: RLock = field(default_factory=RLock)

    def unlock(self, password: str, *, creating: bool) -> None:
        with self.lock:
            if creating:
                self.vault.create(master_password=password)
            else:
                self.vault.unlock(master_password=password)
            self.engine = make_engine(self.vault)
            # Apply schema. Idempotent — only creates missing tables. For v1 this
            # replaces the manual `alembic upgrade head` step that was assumed in
            # the plan. Future schema changes still go through Alembic.
            Base.metadata.create_all(self.engine)
            self.sessions = make_session_factory(self.engine)
            self.secrets = SecretsBox(self.vault.key())

    def require_unlocked(self) -> sessionmaker:
        if self.sessions is None:
            raise VaultError("Vault is locked")
        return self.sessions
