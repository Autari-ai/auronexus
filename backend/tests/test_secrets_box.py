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
