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
            self.sessions = make_session_factory(self.engine)
            self.secrets = SecretsBox(self.vault.key())

    def require_unlocked(self) -> sessionmaker:
        if self.sessions is None:
            raise VaultError("Vault is locked")
        return self.sessions
