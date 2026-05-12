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

    # DECISION: Use plain "sqlite://" (pysqlite dialect) with creator=_connect
    # rather than "sqlite+pysqlcipher://". The pysqlcipher dialect registers its
    # own on_connect hook that runs PRAGMA key="" (empty string) before our
    # creator function can apply the real key, causing an OperationalError.
    # With pysqlite + creator, SQLAlchemy hands connection creation entirely to
    # our _connect callable, which has already applied all cipher PRAGMAs before
    # the connection is returned to the pool. The dialect is then unaware of
    # SQLCipher — it just sees a regular SQLite DBAPI connection — which is fine
    # because our creator handles encryption transparently.
    # TRADE-OFF: We lose any future pysqlcipher-dialect-specific features, but
    # gain full control over cipher configuration and avoid the double-PRAGMA bug.
    engine = create_engine(
        "sqlite://",
        creator=_connect,
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _set_foreign_keys(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")

    return engine
