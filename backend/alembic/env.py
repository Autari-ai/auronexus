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
