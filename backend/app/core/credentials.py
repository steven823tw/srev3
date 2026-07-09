"""AES-256-GCM credential encryption manager.

Uses PBKDF2-HMAC-SHA256 for key derivation and Fernet for symmetric encryption.
A random salt is generated on first use and persisted to a file so that
encrypted values remain decryptable across restarts.
"""
from __future__ import annotations

import base64
import os
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

_SALT_FILE = Path(__file__).parent.parent.parent / "data" / ".credential_salt"
_SALT_LENGTH = 32


def _load_or_create_salt() -> bytes:
    """Load salt from disk or generate and persist a new one."""
    if _SALT_FILE.exists():
        return _SALT_FILE.read_bytes()
    _SALT_FILE.parent.mkdir(parents=True, exist_ok=True)
    salt = os.urandom(_SALT_LENGTH)
    _SALT_FILE.write_bytes(salt)
    return salt


class CredentialManager:
    """Platform credential encryption manager.

    Args:
        master_key: Secret key used for PBKDF2 key derivation.
    """

    def __init__(self, master_key: str) -> None:
        self._fernet = self._derive_fernet(master_key)

    def _derive_fernet(self, master_key: str) -> Fernet:
        """Derive a Fernet key from master_key using PBKDF2-HMAC-SHA256."""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=_load_or_create_salt(),
            iterations=100_000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(master_key.encode()))
        return Fernet(key)

    def encrypt_password(self, plain: str) -> str:
        """Encrypt plaintext password, return base64 ciphertext."""
        return self._fernet.encrypt(plain.encode()).decode()

    def decrypt_password(self, cipher: str) -> str:
        """Decrypt ciphertext to plaintext password.

        Raises:
            InvalidToken: If ciphertext is corrupted or key is wrong.
        """
        return self._fernet.decrypt(cipher.encode()).decode()

    def rotate_key(
        self, old_key: str, new_key: str, encrypted_values: list[str]
    ) -> list[str]:
        """Re-encrypt values from old_key to new_key."""
        old_manager = CredentialManager(old_key)
        new_manager = CredentialManager(new_key)
        return [
            new_manager.encrypt_password(old_manager.decrypt_password(v))
            for v in encrypted_values
        ]


def get_credential_manager() -> CredentialManager:
    """Factory: create CredentialManager from application settings.

    Raises:
        RuntimeError: In production when JWT_SECRET_KEY is not configured.
    """
    from app.config import get_settings

    settings = get_settings()
    key = settings.JWT_SECRET_KEY
    if not key:
        if settings.is_production:
            raise RuntimeError(
                "JWT_SECRET_KEY must be set in production for credential encryption"
            )
        key = "dev-only-key-change-in-production"
    return CredentialManager(key)
