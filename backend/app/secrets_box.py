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
