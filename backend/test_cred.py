from app.config import get_settings
s = get_settings()
print(f"JWT_SECRET_KEY: {s.JWT_SECRET_KEY[:10]}...")

from app.core.credentials import get_credential_manager
cm = get_credential_manager()
print(f"Fernet key derived")

# Encrypt and decrypt test
encrypted = cm.encrypt_password("test123")
decrypted = cm.decrypt_password(encrypted)
print(f"Encrypt/decrypt test: {decrypted}")
