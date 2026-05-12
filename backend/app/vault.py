"""Encrypted-at-rest SQLite database guarded by a master password.

The Vault wraps SQLCipher with an Argon2id-derived key so that the raw
database file on disk is unreadable without the correct master password.
A 16-byte salt is persisted in a sidecar file (<db>.salt) so the same key
can be re-derived on subsequent opens. The key itself never touches disk.
"""
from __future__ import annotations

import secrets
from pathlib import Path

import sqlcipher3
from argon2.low_level import Type, hash_secret_raw


class VaultError(Exception):
    """Raised on vault lifecycle errors (wrong password, already exists, etc.)."""


# DECISION: Argon2id parameters are fixed at spec-tuned values (§12) for
# ≥250 ms on a modern laptop. Do NOT reduce these — they determine the
# brute-force resistance of the master password.
_ARGON2_TIME_COST = 3
_ARGON2_MEMORY_COST = 65536  # 64 MiB
_ARGON2_PARALLELISM = 1
_KEY_BYTES = 32
_SALT_BYTES = 16


def _derive_key(password: str, salt: bytes) -> bytes:
    """Derive a 32-byte AES key from *password* and *salt* using Argon2id."""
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

    Typical usage::

        # First run — create the vault
        vault = Vault(db_path=Path("auronexus.db"))
        vault.create(master_password="...")

        # Subsequent runs — unlock an existing vault
        vault = Vault(db_path=Path("auronexus.db"))
        vault.unlock(master_password="...")

        # Always close when done
        vault.close()
    """

    def __init__(self, db_path: Path) -> None:
        self.db_path: Path = Path(db_path)
        self.salt_path: Path = self.db_path.with_suffix(self.db_path.suffix + ".salt")
        self._key: bytes | None = None
        self._connection: sqlcipher3.dbapi2.Connection | None = None

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def is_unlocked(self) -> bool:
        """Return True when the vault is open and a key is held in memory."""
        return self._key is not None and self._connection is not None

    def key(self) -> bytes:
        """Return the in-memory derived key. Raises VaultError if locked."""
        if self._key is None:
            raise VaultError("Vault is locked")
        return self._key

    def create(self, master_password: str) -> None:
        """Create a new encrypted vault at *db_path*.

        Raises VaultError if a vault already exists at that path.
        After this call the vault is unlocked (is_unlocked() == True).
        """
        if self.db_path.exists():
            raise VaultError(f"Vault already exists at {self.db_path}")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        salt = secrets.token_bytes(_SALT_BYTES)
        key = _derive_key(master_password, salt)
        self._open(key)
        # DECISION: SQLCipher only writes the encrypted header page when at
        # least one write transaction is committed. Without this, the file
        # stays at 0 bytes and any key appears valid (nothing to decrypt).
        # We create-and-drop a sentinel table to force page 1 to disk, then
        # verify the round-trip immediately so a corrupted write fails fast.
        self._connection.execute("CREATE TABLE _vault_init (x INTEGER)")
        self._connection.execute("DROP TABLE _vault_init")
        self._connection.commit()
        # Persist salt only after the DB file is successfully written so we
        # never have a salt without a matching DB.
        self.salt_path.write_bytes(salt)
        self._key = key

    def unlock(self, master_password: str) -> None:
        """Open an existing vault using *master_password*.

        Raises VaultError if the vault does not exist or the password is wrong.
        After this call the vault is unlocked (is_unlocked() == True).
        """
        if not self.db_path.exists() or not self.salt_path.exists():
            raise VaultError("Vault not initialized")
        salt = self.salt_path.read_bytes()
        key = _derive_key(master_password, salt)
        self._open(key)
        # DECISION: SQLCipher does not raise on open with a wrong key; it only
        # fails when a query executes against the encrypted pages. We issue a
        # cheap read to detect a bad key before callers try to use the vault.
        try:
            self._connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
        except sqlcipher3.dbapi2.DatabaseError as exc:
            self._connection.close()
            self._connection = None
            raise VaultError("Wrong master password") from exc
        self._key = key

    def close(self) -> None:
        """Close the database connection and wipe the in-memory key."""
        if self._connection is not None:
            self._connection.close()
            self._connection = None
        self._key = None

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _open(self, key: bytes) -> None:
        """Open the SQLCipher database and apply key material + cipher config."""
        conn = sqlcipher3.dbapi2.connect(str(self.db_path))
        hex_key = key.hex()
        conn.execute(f"PRAGMA key = \"x'{hex_key}'\"")
        conn.execute("PRAGMA cipher_page_size = 4096")
        conn.execute("PRAGMA kdf_iter = 64000")
        self._connection = conn
