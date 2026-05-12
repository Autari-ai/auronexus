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
